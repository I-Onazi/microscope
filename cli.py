"""
cli.py - Command-Line Interface for the Microscope Specimen Size Calculator
============================================================================
Phase B: Now includes database integration.
  - Every calculation is automatically saved to SQLite.
  - Users can view all records, filter by username, or delete records.

Run:  python cli.py
"""

from calculator import (
    MICROSCOPE_TYPES,
    UNIT_CONVERSIONS,
    validate_username,
    validate_measured_size,
    validate_microscope_choice,
    validate_unit_choice,
    calculate_real_size,
    convert_units,
    calculation_breakdown,
)
from database import init_db, save_record, get_all_records, get_records_by_username, delete_record, delete_all_records


# ---------------------------------------------------------------------------
# Helper - Print a numbered menu from a list/dict
# ---------------------------------------------------------------------------

def print_menu(title: str, items: list[str]) -> None:
    """Display a numbered menu with a title."""
    print(f"\n  {title}")
    print("  " + "-" * 40)
    for i, item in enumerate(items, start=1):
        print(f"    [{i}] {item}")
    print()


# ---------------------------------------------------------------------------
# Input Collection (with retry loops)
# ---------------------------------------------------------------------------

def get_username() -> str:
    """Prompt until a valid (non-empty) username is entered."""
    while True:
        raw = input("  Enter your username: ")
        try:
            return validate_username(raw)
        except ValueError as e:
            print(f"  [!] {e}\n")


def get_measured_size() -> float:
    """Prompt until a valid positive number is entered."""
    while True:
        raw = input("  Enter the measured specimen size (mm): ")
        try:
            return validate_measured_size(raw)
        except ValueError as e:
            print(f"  [!] {e}\n")


def get_microscope() -> tuple[str, int]:
    """Show microscope menu and prompt until a valid choice is made."""
    names = list(MICROSCOPE_TYPES.keys())
    print_menu("Select Microscope Type", names)
    while True:
        raw = input("  Your choice: ")
        try:
            return validate_microscope_choice(raw)
        except ValueError as e:
            print(f"  [!] {e}\n")


def get_unit() -> tuple[str, dict]:
    """Show unit menu and prompt until a valid choice is made."""
    labels = [v["label"] for v in UNIT_CONVERSIONS.values()]
    print_menu("Select Output Unit", labels)
    while True:
        raw = input("  Your choice: ")
        try:
            return validate_unit_choice(raw)
        except ValueError as e:
            print(f"  [!] {e}\n")


# ---------------------------------------------------------------------------
# Feature: New Calculation (with auto-save)
# ---------------------------------------------------------------------------

def do_calculation() -> None:
    """Collect inputs, calculate, display breakdown, and save to DB."""
    print("\n" + "-" * 55)
    print("  NEW CALCULATION")
    print("-" * 55)

    username = get_username()
    measured_mm = get_measured_size()
    microscope_name, magnification = get_microscope()
    unit_key, _ = get_unit()

    # Calculate
    real_mm = calculate_real_size(measured_mm, magnification)
    converted = convert_units(real_mm, unit_key)

    # Display breakdown
    report = calculation_breakdown(
        username=username,
        measured_mm=measured_mm,
        microscope_name=microscope_name,
        magnification=magnification,
        unit_key=unit_key,
    )
    print("\n" + report)

    # Save to database
    row_id = save_record(
        username=username,
        measured_mm=measured_mm,
        microscope=microscope_name,
        magnification=magnification,
        real_size_mm=real_mm,
        output_unit=unit_key,
        converted=converted,
    )
    print(f"\n  [OK] Record saved to database (ID: {row_id})")


# ---------------------------------------------------------------------------
# Feature: View History
# ---------------------------------------------------------------------------

def format_records_table(records: list[dict]) -> str:
    """Format a list of record dicts into a readable text table."""
    if not records:
        return "  No records found."

    # Column headers
    header = (
        f"  {'ID':>4}  {'Username':<14}  {'Measured(mm)':>12}  "
        f"{'Microscope':<34}  {'Result':>14}  {'Timestamp':<19}"
    )
    separator = "  " + "-" * len(header.strip())

    lines = [separator, header, separator]
    for r in records:
        result_str = f"{r['converted']:.6g} {r['output_unit']}"
        lines.append(
            f"  {r['id']:>4}  {r['username']:<14}  {r['measured_mm']:>12.4f}  "
            f"{r['microscope']:<34}  {result_str:>14}  {r['timestamp']:<19}"
        )
    lines.append(separator)
    lines.append(f"  Total records: {len(records)}")
    return "\n".join(lines)


def do_view_all() -> None:
    """Display all saved records."""
    print("\n" + "-" * 55)
    print("  ALL CALCULATION RECORDS")
    print("-" * 55)
    records = get_all_records()
    print(format_records_table(records))


def do_filter_by_username() -> None:
    """Filter and display records for a specific username."""
    print("\n" + "-" * 55)
    print("  FILTER RECORDS BY USERNAME")
    print("-" * 55)
    username = input("  Enter username to filter: ").strip()
    if not username:
        print("  [!] Username cannot be empty.")
        return
    records = get_records_by_username(username)
    print(format_records_table(records))


# ---------------------------------------------------------------------------
# Feature: Delete Records
# ---------------------------------------------------------------------------

def do_delete_record() -> None:
    """Delete a single record by ID."""
    print("\n" + "-" * 55)
    print("  DELETE A RECORD")
    print("-" * 55)
    raw = input("  Enter the record ID to delete: ").strip()
    try:
        record_id = int(raw)
    except ValueError:
        print("  [!] Invalid ID.")
        return

    # Confirm before deleting
    confirm = input(f"  Are you sure you want to delete record #{record_id}? (y/n): ").strip().lower()
    if confirm != "y":
        print("  Cancelled.")
        return

    if delete_record(record_id):
        print(f"  [OK] Record #{record_id} deleted.")
    else:
        print(f"  [!] No record found with ID {record_id}.")


def do_delete_all() -> None:
    """Delete all records after confirmation."""
    print("\n" + "-" * 55)
    print("  DELETE ALL RECORDS")
    print("-" * 55)
    confirm = input("  Are you sure you want to delete ALL records? (y/n): ").strip().lower()
    if confirm != "y":
        print("  Cancelled.")
        return
    count = delete_all_records()
    print(f"  [OK] {count} record(s) deleted.")


# ---------------------------------------------------------------------------
# Main Menu Loop
# ---------------------------------------------------------------------------

MAIN_MENU_ITEMS = [
    "New Calculation",
    "View All Records",
    "Filter Records by Username",
    "Delete a Record",
    "Delete All Records",
    "Exit",
]


def main() -> None:
    # Ensure the database and table exist
    init_db()

    print("\n" + "=" * 55)
    print("   MICROSCOPE SPECIMEN SIZE CALCULATOR  (Phase B)")
    print("=" * 55)

    while True:
        print_menu("MAIN MENU", MAIN_MENU_ITEMS)
        choice = input("  Your choice: ").strip()

        if choice == "1":
            do_calculation()
        elif choice == "2":
            do_view_all()
        elif choice == "3":
            do_filter_by_username()
        elif choice == "4":
            do_delete_record()
        elif choice == "5":
            do_delete_all()
        elif choice == "6":
            print("\n  Goodbye!\n")
            break
        else:
            print("  [!] Please enter a number between 1 and 6.")


if __name__ == "__main__":
    main()
