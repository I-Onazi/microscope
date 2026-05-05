"""
calculator.py - Core Calculation Engine
========================================
Contains the microscope magnification mappings, unit conversion logic,
and the real-size calculation formula.

Formula:  Real Size (mm) = Measured Size (mm) / Magnification Factor

This module is intentionally UI-agnostic so it can be reused by the CLI,
GUI (Phase C), and web app (Phase D) without modification.
"""

# ---------------------------------------------------------------------------
# Microscope Types -> Magnification Factors
# ---------------------------------------------------------------------------
# Each key is a human-readable microscope name; each value is a typical
# total magnification factor for that instrument category.

MICROSCOPE_TYPES: dict[str, int] = {
    "Light Microscope (x40)":                    40,
    "Light Microscope (x100)":                  100,
    "Light Microscope (x400)":                  400,
    "Light Microscope (x1000)":                1_000,
    "Stereo Microscope (x45)":                   45,
    "Fluorescence Microscope (x1000)":         1_000,
    "Scanning Electron Microscope (x100000)": 100_000,
    "Transmission Electron Microscope (x500000)": 500_000,
}

# ---------------------------------------------------------------------------
# Output Units & Conversion Factors (from mm)
# ---------------------------------------------------------------------------
# All calculations happen in millimetres first, then we convert.

UNIT_CONVERSIONS: dict[str, dict] = {
    "nm":  {"factor": 1_000_000, "label": "nanometres (nm)"},
    "um":  {"factor": 1_000,     "label": "micrometres (um)"},
    "mm":  {"factor": 1,         "label": "millimetres (mm)"},
    "cm":  {"factor": 0.1,       "label": "centimetres (cm)"},
    "m":   {"factor": 0.001,     "label": "metres (m)"},
}


# ---------------------------------------------------------------------------
# Validation Helpers
# ---------------------------------------------------------------------------

def validate_username(username: str) -> str:
    """Return a stripped, non-empty username or raise ValueError."""
    username = username.strip()
    if not username:
        raise ValueError("Username cannot be empty.")
    return username


def validate_measured_size(value: str) -> float:
    """Parse and validate the measured size (must be a positive number)."""
    try:
        size = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"'{value}' is not a valid number.")
    if size <= 0:
        raise ValueError("Measured size must be a positive number.")
    return size


def validate_microscope_choice(choice: str) -> tuple[str, int]:
    """
    Validate a numeric choice (1-based index) against the microscope list.
    Returns (microscope_name, magnification_factor).
    """
    names = list(MICROSCOPE_TYPES.keys())
    try:
        index = int(choice) - 1
    except (ValueError, TypeError):
        raise ValueError("Please enter a valid number from the list.")
    if index < 0 or index >= len(names):
        raise ValueError(f"Choice must be between 1 and {len(names)}.")
    name = names[index]
    return name, MICROSCOPE_TYPES[name]


def validate_unit_choice(choice: str) -> tuple[str, dict]:
    """
    Validate a numeric choice (1-based index) against the unit list.
    Returns (unit_key, unit_info_dict).
    """
    keys = list(UNIT_CONVERSIONS.keys())
    try:
        index = int(choice) - 1
    except (ValueError, TypeError):
        raise ValueError("Please enter a valid number from the list.")
    if index < 0 or index >= len(keys):
        raise ValueError(f"Choice must be between 1 and {len(keys)}.")
    key = keys[index]
    return key, UNIT_CONVERSIONS[key]


# ---------------------------------------------------------------------------
# Core Calculation
# ---------------------------------------------------------------------------

def calculate_real_size(measured_mm: float, magnification: int) -> float:
    """
    Calculate the real specimen size in millimetres.

    Formula:  Real Size (mm) = Measured Size (mm) / Magnification Factor
    """
    return measured_mm / magnification


def convert_units(value_mm: float, unit_key: str) -> float:
    """Convert a value in millimetres to the target unit."""
    if unit_key not in UNIT_CONVERSIONS:
        raise ValueError(f"Unknown unit '{unit_key}'.")
    return value_mm * UNIT_CONVERSIONS[unit_key]["factor"]


# ---------------------------------------------------------------------------
# Formatted Breakdown
# ---------------------------------------------------------------------------

def calculation_breakdown(
    username: str,
    measured_mm: float,
    microscope_name: str,
    magnification: int,
    unit_key: str,
) -> str:
    """
    Return a multi-line string showing the step-by-step calculation,
    suitable for printing to any output (CLI, GUI label, web page).
    """
    real_mm = calculate_real_size(measured_mm, magnification)
    converted = convert_units(real_mm, unit_key)
    unit_info = UNIT_CONVERSIONS[unit_key]

    lines = [
        "=" * 55,
        "  MICROSCOPE SPECIMEN SIZE - CALCULATION REPORT",
        "=" * 55,
        f"  User           : {username}",
        f"  Microscope     : {microscope_name}",
        f"  Magnification  : x{magnification:,}",
        "-" * 55,
        "  Step 1 - Record measured size",
        f"    Measured size = {measured_mm} mm",
        "",
        "  Step 2 - Apply formula",
        f"    Real Size = Measured Size / Magnification",
        f"    Real Size = {measured_mm} mm / {magnification:,}",
        f"    Real Size = {real_mm:.6g} mm",
        "",
        f"  Step 3 - Convert to {unit_info['label']}",
        f"    {real_mm:.6g} mm x {unit_info['factor']:,} = {converted:.6g} {unit_key}",
        "-" * 55,
        f"  >> FINAL RESULT : {converted:.6g} {unit_key}",
        "=" * 55,
    ]
    return "\n".join(lines)
