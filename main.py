from flask import Flask, send_from_directory, request, jsonify
import math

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
    if(
        not math.isfinite(width_mm) or
        not math.isfinite(height_mm) or
        not 1 <= width_mm <= 300 or
        not 1 <= height_mm <= 300
    ):
        return jsonify({
            "success": False,
            "message": "Dimensions must be between 1 and 300mm."
        }), 400

    print("Image received successfully!")
    print("Width:", width_mm, "mm")
    print("Height:", height_mm, "mm")
    print("Image data length:", len(image_data))

    return jsonify({
        "success": True,
        "message": "Image received successfully.",
        "width": width_mm,
        "height": height_mm
    })

if __name__ == "__main__":
    app.run(debug=True)