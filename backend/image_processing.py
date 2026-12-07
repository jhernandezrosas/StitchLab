
import base64
import cv2
import numpy as np
from io import BytesIO
from PIL import Image



def decode_image(image_data):
    header, encoded_data = image_data.split(",", 1)
    image_bytes = base64.b64decode(encoded_data, validate=True)

    image = Image.open(BytesIO(image_bytes))

    if image.format not in ("PNG", "JPEG"):
        raise ValueError("Unsupported image format.")

    image.load()

    return image


def resize_image(image, width_mm, height_mm):
    pixels_per_mm = 10

    width_px = round(width_mm * pixels_per_mm)
    height_px = round(height_mm * pixels_per_mm)

    resized_image = image.convert("RGBA").resize(
        (width_px, height_px),
        Image.Resampling.LANCZOS
    )

    return resized_image


def reduce_colors(image, num_colors=8):
    image_array = np.array(image.convert("RGBA"))

    rgb_array = image_array[:, :, :3]
    alpha_channel = image_array[:, :, 3]

    visible_mask = alpha_channel >= 128

    visible_pixels = rgb_array[visible_mask]

    if len(visible_pixels) == 0:
        return Image.fromarray(image_array)

    pixel_image = Image.fromarray(
        visible_pixels.reshape(-1, 1, 3)
    )

    quantized_image = pixel_image.quantize(
        colors=num_colors,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE
    )

    quantized_pixels = np.array(
        quantized_image.convert("RGB")
    ).reshape(-1, 3)

    image_array[visible_mask, :3] = quantized_pixels

    return Image.fromarray(image_array)


def merge_similar_colors(image, threshold=50):
    image_array = np.array(image.convert("RGBA"))

    rgb_array = image_array[:, :, :3]
    alpha_channel = image_array[:, :, 3]

    visible_mask = alpha_channel >= 128
    visible_pixels = rgb_array[visible_mask]

    if len(visible_pixels) == 0:
        return Image.fromarray(image_array)

    colors, counts = np.unique(
        visible_pixels,
        axis=0,
        return_counts=True
    )

    sorted_indices = np.argsort(-counts)

    dominant_colors = []
    color_mapping = {}

    for index in sorted_indices:

        color = colors[index]

        if not dominant_colors:
            dominant_colors.append(color)
            color_mapping[tuple(color)] = color
            continue

        distances = [
            np.linalg.norm(
                color.astype(np.float32) -
                dominant.astype(np.float32)
            )
            for dominant in dominant_colors
        ]

        closest_index = int(np.argmin(distances))

        if distances[closest_index] <= threshold:

            color_mapping[tuple(color)] = (
                dominant_colors[closest_index]
            )

        else:

            dominant_colors.append(color)
            color_mapping[tuple(color)] = color

    original_rgb = rgb_array.copy()

    for original_color, merged_color in color_mapping.items():

        color_mask = (
            np.all(original_rgb == original_color, axis=2)
            & visible_mask
        )

        rgb_array[color_mask] = merged_color

    print("----- COLOR MERGING -----")
    print("Colors before merging:", len(colors))
    print("Colors after merging:", len(dominant_colors))
    print("Color distance threshold:", threshold)
    print("-------------------------")

    return Image.fromarray(image_array)


def detect_contours(image, min_area=50):
    image_array = np.array(image.convert("RGBA"))

    rgb_array = image_array[:, :, :3]
    alpha_channel = image_array[:, :, 3]

    visible_pixels = alpha_channel >= 128

    unique_colors = np.unique(
        rgb_array[visible_pixels],
        axis=0
    )

    detected_contours = []

    for color in unique_colors:
        mask = (
            np.all(rgb_array == color, axis=2)
            & visible_pixels
        ).astype(np.uint8) * 255

        original_contours, _ = cv2.findContours(
            mask,
            cv2.RETR_TREE,
            cv2.CHAIN_APPROX_SIMPLE
        )

        num_labels, labels, stats, centroids = (
            cv2.connectedComponentsWithStats(
                mask,
                connectivity=8
            )
        )

        filtered_mask = np.zeros_like(mask)

        for label in range(1, num_labels):
            area = stats[label, cv2.CC_STAT_AREA]

            if area >= min_area:
                filtered_mask[labels == label] = 255

        contours, hierarchy = cv2.findContours(
            filtered_mask,
            cv2.RETR_TREE,
            cv2.CHAIN_APPROX_SIMPLE
        )

        print(
            "RGB color:", color.tolist(),
            "| Original contours:", len(original_contours),
            "| Filtered contours:", len(contours)
        )

        if len(contours) > 0:
            detected_contours.append({
                "color": color.tolist(),
                "contours": contours,
                "hierarchy": hierarchy,
                "mask": filtered_mask
            })

    return detected_contours



def remove_background(image, tolerance=30):
    image_array = np.array(image.convert("RGBA"))

    rgb_array = image_array[:, :, :3].astype(np.float32)
    alpha_channel = image_array[:, :, 3]

    height, width = alpha_channel.shape

    corners = np.array([
        rgb_array[0, 0],
        rgb_array[0, width - 1],
        rgb_array[height - 1, 0],
        rgb_array[height - 1, width - 1]
    ])

    background_color = np.median(corners, axis=0)

    color_distance = np.linalg.norm(
        rgb_array - background_color,
        axis=2
    )

    background_mask = (
        (color_distance <= tolerance) &
        (alpha_channel >= 128)
    ).astype(np.uint8)

    num_labels, labels = cv2.connectedComponents(
        background_mask,
        connectivity=4
    )

    border_labels = np.unique(np.concatenate([
        labels[0, :],
        labels[-1, :],
        labels[:, 0],
        labels[:, -1]
    ]))

    border_labels = border_labels[border_labels != 0]

    connected_background = np.isin(labels, border_labels)

    image_array[connected_background, 3] = 0

    print("Estimated background color:", background_color.tolist())
    print("Background pixels removed:", np.count_nonzero(connected_background))

    return Image.fromarray(image_array)


def encode_image(image):
    buffer = BytesIO()

    image.save(buffer, format="PNG")

    encoded_image = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    return "data:image/png;base64," + encoded_image