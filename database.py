"""
database.py - SQLite Database Layer
=====================================
Handles all database operations for the Microscope Specimen Size Calculator.
Stores calculation records and provides CRUD + filtering capabilities.

Schema:
    calculations
    ├── id            INTEGER  PRIMARY KEY AUTOINCREMENT
    ├── username      TEXT     NOT NULL
    ├── measured_mm   REAL     NOT NULL
    ├── microscope    TEXT     NOT NULL
    ├── magnification INTEGER  NOT NULL
    ├── real_size_mm  REAL     NOT NULL
    ├── output_unit   TEXT     NOT NULL
    ├── converted     REAL     NOT NULL
    └── timestamp     TEXT     NOT NULL  (ISO 8601)

This module is UI-agnostic so it can be reused by the CLI, GUI, and web app.
"""

import sqlite3
import os
from datetime import datetime

# Default database file lives alongside the scripts
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "specimens.db")


# ---------------------------------------------------------------------------
# Connection Helper
# ---------------------------------------------------------------------------

def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a connection with row_factory set for dict-like access."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row          # allows row["column_name"]
    conn.execute("PRAGMA journal_mode=WAL")  # better concurrent access
    return conn


# ---------------------------------------------------------------------------
# Table Initialisation
# ---------------------------------------------------------------------------

def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Create the calculations table if it does not already exist."""
    conn = get_connection(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS calculations (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL,
            measured_mm   REAL    NOT NULL,
            microscope    TEXT    NOT NULL,
            magnification INTEGER NOT NULL,
            real_size_mm  REAL    NOT NULL,
            output_unit   TEXT    NOT NULL,
            converted     REAL    NOT NULL,
            timestamp     TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CREATE - Insert a new calculation record
# ---------------------------------------------------------------------------

def save_record(
    username: str,
    measured_mm: float,
    microscope: str,
    magnification: int,
    real_size_mm: float,
    output_unit: str,
    converted: float,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """
    Insert a calculation record and return the new row ID.
    Timestamp is generated automatically (UTC ISO 8601).
    """
    conn = get_connection(db_path)
    cursor = conn.execute(
        """
        INSERT INTO calculations
            (username, measured_mm, microscope, magnification,
             real_size_mm, output_unit, converted, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            measured_mm,
            microscope,
            magnification,
            real_size_mm,
            output_unit,
            converted,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


# ---------------------------------------------------------------------------
# READ - Retrieve records
# ---------------------------------------------------------------------------

def get_all_records(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    """Return every record ordered by most recent first."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM calculations ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_records_by_username(
    username: str, db_path: str = DEFAULT_DB_PATH
) -> list[dict]:
    """Return records filtered by username (case-insensitive)."""
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM calculations WHERE LOWER(username) = LOWER(?) ORDER BY id DESC",
        (username,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_record_by_id(
    record_id: int, db_path: str = DEFAULT_DB_PATH
) -> dict | None:
    """Return a single record by ID, or None if not found."""
    conn = get_connection(db_path)
    row = conn.execute(
        "SELECT * FROM calculations WHERE id = ?", (record_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# DELETE - Remove records
# ---------------------------------------------------------------------------

def delete_record(record_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    """Delete a record by ID. Returns True if a row was actually deleted."""
    conn = get_connection(db_path)
    cursor = conn.execute(
        "DELETE FROM calculations WHERE id = ?", (record_id,)
    )
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def delete_all_records(db_path: str = DEFAULT_DB_PATH) -> int:
    """Delete ALL records. Returns the number of rows deleted."""
    conn = get_connection(db_path)
    cursor = conn.execute("DELETE FROM calculations")
    conn.commit()
    count = cursor.rowcount
    conn.close()
    return count


# ---------------------------------------------------------------------------
# STATS (bonus utility for later phases)
# ---------------------------------------------------------------------------

def record_count(db_path: str = DEFAULT_DB_PATH) -> int:
    """Return total number of stored records."""
    conn = get_connection(db_path)
    count = conn.execute("SELECT COUNT(*) FROM calculations").fetchone()[0]
    conn.close()
    return count
