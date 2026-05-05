"""
app.py - Flask Web Application Backend
========================================
Phase D: Web interface for the Microscope Specimen Size Calculator.

Routes:
  GET  /                  -> Serve the main single-page application
  POST /api/calculate     -> Accept form + image, return calculation JSON
  GET  /api/records       -> List records (optional ?username= filter)
  DELETE /api/records/<id> -> Delete a single record
  DELETE /api/records      -> Delete all records

Reuses calculator.py and database.py without modification.

Run:  python app.py
"""

import os
import uuid
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from calculator import (
    MICROSCOPE_TYPES,
    UNIT_CONVERSIONS,
    validate_username,
    validate_measured_size,
    calculate_real_size,
    convert_units,
)
from database import (
    init_db,
    save_record,
    get_all_records,
    get_records_by_username,
    delete_record,
    delete_all_records,
)

# ---------------------------------------------------------------------------
# App Configuration
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp"}

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max upload

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Page Route
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the main SPA page with data for dropdowns."""
    return render_template(
        "index.html",
        microscope_types=MICROSCOPE_TYPES,
        unit_conversions=UNIT_CONVERSIONS,
    )


# ---------------------------------------------------------------------------
# API: Calculate
# ---------------------------------------------------------------------------

@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    """
    Accept multipart form data:
      - username (text)
      - measured_size (text, number in mm)
      - microscope (text, must match a key in MICROSCOPE_TYPES)
      - unit (text, must match a key in UNIT_CONVERSIONS)
      - image (file)
    Return JSON with the calculation result.
    """
    errors = []

    # --- Username ---
    username_raw = request.form.get("username", "").strip()
    try:
        username = validate_username(username_raw)
    except ValueError as e:
        errors.append(str(e))
        username = None

    # --- Measured size ---
    measured_raw = request.form.get("measured_size", "").strip()
    try:
        measured_mm = validate_measured_size(measured_raw)
    except ValueError as e:
        errors.append(str(e))
        measured_mm = None

    # --- Image ---
    image_file = request.files.get("image")
    if not image_file or image_file.filename == "":
        errors.append("Specimen image is required.")
        image_url = None
    elif not allowed_file(image_file.filename):
        errors.append(f"Invalid image format. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")
        image_url = None
    else:
        # Save with a unique name to avoid collisions
        ext = image_file.filename.rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
        image_file.save(save_path)
        image_url = f"/static/uploads/{unique_name}"

    # --- Microscope ---
    microscope_name = request.form.get("microscope", "")
    if microscope_name not in MICROSCOPE_TYPES:
        errors.append("Invalid microscope type selected.")
        magnification = None
    else:
        magnification = MICROSCOPE_TYPES[microscope_name]

    # --- Unit ---
    unit_key = request.form.get("unit", "")
    if unit_key not in UNIT_CONVERSIONS:
        errors.append("Invalid output unit selected.")

    # --- Return errors if any ---
    if errors:
        return jsonify({"success": False, "errors": errors}), 400

    # --- Calculate ---
    real_mm = calculate_real_size(measured_mm, magnification)
    converted = convert_units(real_mm, unit_key)
    unit_label = UNIT_CONVERSIONS[unit_key]["label"]
    factor = UNIT_CONVERSIONS[unit_key]["factor"]

    # --- Save to database ---
    row_id = save_record(
        username=username,
        measured_mm=measured_mm,
        microscope=microscope_name,
        magnification=magnification,
        real_size_mm=real_mm,
        output_unit=unit_key,
        converted=converted,
    )

    # --- Build response ---
    return jsonify({
        "success": True,
        "record_id": row_id,
        "data": {
            "username": username,
            "microscope": microscope_name,
            "magnification": magnification,
            "measured_mm": measured_mm,
            "real_size_mm": real_mm,
            "converted": converted,
            "unit_key": unit_key,
            "unit_label": unit_label,
            "conversion_factor": factor,
            "image_url": image_url,
        },
    })


# ---------------------------------------------------------------------------
# API: Records
# ---------------------------------------------------------------------------

@app.route("/api/records", methods=["GET"])
def api_get_records():
    """Return all records, optionally filtered by ?username=."""
    username = request.args.get("username", "").strip()
    if username:
        records = get_records_by_username(username)
    else:
        records = get_all_records()
    return jsonify({"success": True, "records": records})


@app.route("/api/records/<int:record_id>", methods=["DELETE"])
def api_delete_record(record_id):
    """Delete a single record by ID."""
    if delete_record(record_id):
        return jsonify({"success": True, "message": f"Record #{record_id} deleted."})
    return jsonify({"success": False, "message": f"Record #{record_id} not found."}), 404


@app.route("/api/records", methods=["DELETE"])
def api_delete_all():
    """Delete all records."""
    count = delete_all_records()
    return jsonify({"success": True, "message": f"{count} record(s) deleted."})


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    print("\n  Starting Microscope Specimen Size Calculator (Web App)")
    print("  http://127.0.0.1:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
