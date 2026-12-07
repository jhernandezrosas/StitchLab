import math
import numpy as np
import cv2

PIXELS_PER_MM = 10


def pixels_to_mm(x, y):
    x_mm = x / PIXELS_PER_MM
    y_mm = y / PIXELS_PER_MM

    return x_mm, y_mm

def calculate_distance(point1, point2):
    x1, y1 = point1
    x2, y2 = point2

    distance = math.sqrt(
        (x2 - x1) ** 2 +
        (y2 - y1) ** 2
    )

    return distance
def subdivide_segment(start, end, max_stitch_length=2.5):
    if max_stitch_length <= 0:
        raise ValueError("Stitch length must be positive.")

    distance = calculate_distance(start, end)

    if distance == 0:
        return []

    number_of_stitches = math.ceil(
        distance / max_stitch_length
    )

    stitches = []

    for i in range(1, number_of_stitches + 1):
        ratio = i / number_of_stitches

        x = start[0] + (end[0] - start[0]) * ratio
        y = start[1] + (end[1] - start[1]) * ratio

        stitches.append((x, y))

    return stitches
def simplify_contour(contour, tolerance_mm=0.2):
    tolerance_pixels = tolerance_mm * PIXELS_PER_MM

    simplified_contour = cv2.approxPolyDP(
        contour,
        tolerance_pixels,
        True
    )

    if len(simplified_contour) < 3:
        return contour

    return simplified_contour


def generate_running_stitches(
    contour,
    max_stitch_length=2.5,
    tolerance_mm=0.2
):
    simplified_contour = simplify_contour(
        contour,
        tolerance_mm
    )

    points = simplified_contour.reshape(-1, 2)

    if len(points) < 2:
        return []

    mm_points = [
        pixels_to_mm(float(x), float(y))
        for x, y in points
    ]

    mm_points.append(mm_points[0])

    stitches = [mm_points[0]]

    for i in range(len(mm_points) - 1):
        start = mm_points[i]
        end = mm_points[i + 1]

        segment_stitches = subdivide_segment(
            start,
            end,
            max_stitch_length
        )

        stitches.extend(segment_stitches)

    return stitches

def find_row_segments(row):
    filled_pixels = np.flatnonzero(row > 0)

    if len(filled_pixels) == 0:
        return []

    segments = []

    start = int(filled_pixels[0])
    previous = start

    for pixel in filled_pixels[1:]:
        pixel = int(pixel)

        if pixel != previous + 1:
            segments.append((start, previous))
            start = pixel

        previous = pixel

    segments.append((start, previous))

    return segments


def generate_fill_stitches(
    mask,
    row_spacing_mm=0.4,
    max_stitch_length=2.5
):
    if not math.isfinite(row_spacing_mm) or row_spacing_mm <= 0:
        raise ValueError("Row spacing must be positive.")

    if not math.isfinite(max_stitch_length) or max_stitch_length <= 0:
        raise ValueError("Stitch length must be positive.")

    row_spacing_pixels = max(
        1,
        round(row_spacing_mm * PIXELS_PER_MM)
    )

    height, width = mask.shape

    stitch_paths = []

    reverse_direction = False

    for y in range(0, height, row_spacing_pixels):

        row = mask[y]

        segments = find_row_segments(row)

        if not segments:
            continue

        if reverse_direction:
            segments.reverse()

        for start_x, end_x in segments:

            if reverse_direction:
                start_x, end_x = end_x, start_x

            if start_x == end_x:
                continue

            start = pixels_to_mm(start_x, y)
            end = pixels_to_mm(end_x, y)

            stitches = [start]

            stitches.extend(
                subdivide_segment(
                    start,
                    end,
                    max_stitch_length
                )
            )

            if len(stitches) >= 2:
                stitch_paths.append(stitches)

        reverse_direction = not reverse_direction

    return stitch_paths


def generate_design_stitches(
    contour_data,
    max_stitch_length=2.5,
    row_spacing_mm=0.4
):
    design_stitches = []

    total_running_stitches = 0
    total_fill_stitches = 0

    for region in contour_data:

        color = region["color"]
        mask = region["mask"]

        running_paths = []

        for contour in region["contours"]:

            stitches = generate_running_stitches(
                contour,
                max_stitch_length
            )

            if len(stitches) >= 2:
                running_paths.append(stitches)

        fill_paths = generate_fill_stitches(
            mask,
            row_spacing_mm,
            max_stitch_length
        )

        running_count = sum(
            len(path) - 1
            for path in running_paths
        )

        fill_count = sum(
            len(path) - 1
            for path in fill_paths
        )

        color_stitch_count = running_count + fill_count

        total_running_stitches += running_count
        total_fill_stitches += fill_count

        if running_paths or fill_paths:

            design_stitches.append({
                "color": color,
                "runningPaths": running_paths,
                "fillPaths": fill_paths,
                "paths": fill_paths + running_paths,
                "runningStitchCount": running_count,
                "fillStitchCount": fill_count,
                "stitchCount": color_stitch_count
            })

    return {
        "colorGroups": design_stitches,
        "totalRunningStitches": total_running_stitches,
        "totalFillStitches": total_fill_stitches,
        "totalStitches": (
            total_running_stitches +
            total_fill_stitches
        ),
        "rowSpacingMM": row_spacing_mm,
        "maxStitchLengthMM": max_stitch_length
    }


def generate_embroidery_commands(stitch_data):

    commands = []

    current_position = (0.0, 0.0)

    jump_count = 0
    stitch_count = 0
    color_change_count = 0

    for group_index, group in enumerate(
        stitch_data["colorGroups"]
    ):

        if group_index > 0:

            commands.append({
                "command": "COLOR_CHANGE",
                "color": group["color"]
            })

            color_change_count += 1

        for path in group["paths"]:

            if len(path) < 2:
                continue

            start = path[0]

            if current_position != start:

                commands.append({
                    "command": "JUMP",
                    "x": start[0],
                    "y": start[1]
                })

                jump_count += 1

                current_position = start

            for point in path[1:]:

                commands.append({
                    "command": "STITCH",
                    "x": point[0],
                    "y": point[1]
                })

                stitch_count += 1

                current_position = point

    commands.append({
        "command": "END"
    })

    return {
        "commands": commands,
        "stitchCount": stitch_count,
        "jumpCount": jump_count,
        "colorChangeCount": color_change_count,
        "totalCommands": len(commands)
    }

if __name__ == "__main__":

    test_mask = np.full(
        (101, 101),
        255,
        dtype=np.uint8
    )

    fill_paths = generate_fill_stitches(test_mask)

    total_fill_stitches = sum(
        len(path) - 1
        for path in fill_paths
    )

    max_length = max(
        calculate_distance(path[i], path[i + 1])
        for path in fill_paths
        for i in range(len(path) - 1)
    )

    print("\n----- HOLE PRESERVATION TEST -----")

    hole_mask = np.full(
        (101, 101),
        255,
        dtype=np.uint8
    )

    hole_mask[30:70, 30:70] = 0

    hole_paths = generate_fill_stitches(hole_mask)

    total_hole_stitches = sum(
        len(path) - 1
        for path in hole_paths
    )

    invalid_segments = 0

    for path in hole_paths:
        for i in range(len(path) - 1):

            start = path[i]
            end = path[i + 1]

            x1 = round(start[0] * PIXELS_PER_MM)
            x2 = round(end[0] * PIXELS_PER_MM)
            y = round(start[1] * PIXELS_PER_MM)

            left = min(x1, x2)
            right = max(x1, x2)

            if np.any(hole_mask[y, left:right + 1] == 0):
                invalid_segments += 1

    print("Mask dimensions:", hole_mask.shape)
    print("Fill stitch paths:", len(hole_paths))
    print("Total fill stitches:", total_hole_stitches)
    print("Invalid stitch segments:", invalid_segments)
    print("Hole preserved:", invalid_segments == 0)


    print("Mask dimensions:", test_mask.shape)
    print("Fill stitch paths:", len(fill_paths))
    print("Total fill stitches:", total_fill_stitches)
    print("Maximum stitch length:", max_length, "mm")

    print("First row:", fill_paths[0])
    print("Second row:", fill_paths[1])

