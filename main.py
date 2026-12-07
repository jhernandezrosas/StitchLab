
from flask import Flask, send_from_directory, request, jsonify
from backend.image_processing import (
    decode_image,
    resize_image,
    reduce_colors,
    detect_contours,
    remove_background,
    encode_image)
from PIL import Image
import math
import numpy as np

app = Flask(
    __name__,
    static_folder="frontend",
    static_url_path=""
)


@app.route("/")
def home():
    return send_from_directory(
        app.static_folder, "index.html"
    )


@app.route("/editor.html")
def editor():
    return send_from_directory(
        app.static_folder, "editor.html"
    )


@app.route("/api/process-image", methods=["POST"])
def process_image():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "No valid data received."
        }), 400

    image_data = data.get("image")
    width_mm = data.get("width")
    height_mm = data.get("height")

    remove_bg = data.get("removeBackground", False)

    if not isinstance(remove_bg, bool):
        return jsonify({
            "success": False,
            "message": "Invalid background removal setting."
        }), 400

    if not isinstance(image_data, str) or not image_data:
        return jsonify({
            "success": False,
            "message": "No image provided."
        }), 400

    try:
        width_mm = float(width_mm)
        height_mm = float(height_mm)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "Invalid design dimensions."
        }), 400

    if (
        not math.isfinite(width_mm) or
        not math.isfinite(height_mm) or
        not 1 <= width_mm <= 300 or
        not 1 <= height_mm <= 300
    ):
        return jsonify({
            "success": False,
            "message": "Dimensions must be between 1 and 300mm."
        }), 400

    try:
        image = decode_image(image_data)

    except (ValueError, OSError, Image.DecompressionBombError):
        return jsonify({
            "success": False,
            "message": "Unable to decode the uploaded image."
        }), 400

    print("Original image size:", image.size)
    print("Image format:", image.format)
    print("Image mode:", image.mode)

    resized_image = resize_image(image, width_mm, height_mm)

    print("Resized image size:", resized_image.size)

    if remove_bg:
        processed_image = remove_background(resized_image)
        print("Background removal: Enabled")
    else:
        processed_image = resized_image
        print("Background removal: Disabled")

    reduced_image = reduce_colors(processed_image, 8)

    reduced_array = np.array(reduced_image.convert("RGBA"))

    visible_mask = reduced_array[:, :, 3] >= 128

    colors = np.unique(
        reduced_array[:, :, :3][visible_mask],
        axis=0
    )

    print("Reduced visible color count:", len(colors))

    contour_data = detect_contours(reduced_image)

    total_contours = sum(
        len(region["contours"])
        for region in contour_data
    )

    print("Detected color regions:", len(contour_data))
    print("Total detected contours:", total_contours)

    for region in contour_data:
        print(
            "RGB color:", region["color"],
            "| Contours:", len(region["contours"])
        )

    print("Image received successfully!")
    print("Width:", width_mm, "mm")
    print("Height:", height_mm, "mm")
    print("Image data length:", len(image_data))

    encoded_image = encode_image(reduced_image)

    return jsonify({
        "success": True,
        "message": "Image processed successfully.",
        "width": width_mm,
        "height": height_mm,
        "colorCount": len(colors),
        "contourCount": total_contours,
        "processedImage": encoded_image
    })


if __name__ == "__main__":
    app.run(debug=True)
