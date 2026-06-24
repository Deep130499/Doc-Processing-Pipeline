"""
db/database.py

SQLite connection, schema initialisation, and CRUD helpers.
Uses the built-in sqlite3 — no ORM required.
"""

import os
import sqlite3
from pathlib import Path
from typing import Optional

# Default DB path; override via DB_PATH env var
DB_PATH = os.getenv("DB_PATH", "invoices.db")
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Return a sqlite3 connection with row_factory set to Row."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """Create tables if they don't exist."""
    schema = SCHEMA_PATH.read_text()
    with get_connection(db_path) as conn:
        conn.executescript(schema)


# ---------------------------------------------------------------------------
# WRITE
# ---------------------------------------------------------------------------

def save_invoice(data: dict, db_path: str = DB_PATH) -> int:
    """
    Insert a validated invoice dict into the DB.

    Args:
        data: output of validate_invoice()
        db_path: path to the SQLite file

    Returns:
        The new row's primary key (invoice FK).
    """
    validation = data.get("validation", {})

    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO invoices
                (invoice_id, vendor, vendor_matched, date, total, currency,
                 source_file, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("invoice_id"),
                data.get("vendor"),
                validation.get("vendor_matched"),
                data.get("date"),
                data.get("total"),
                data.get("currency"),
                data.get("source_file"),
                validation.get("status"),
            ),
        )
        invoice_pk = cur.lastrowid

        for item in data.get("line_items", []):
            conn.execute(
                """
                INSERT INTO line_items
                    (invoice_fk, description, quantity, unit_price, total)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    invoice_pk,
                    item.get("description"),
                    item.get("quantity"),
                    item.get("unit_price"),
                    item.get("total"),
                ),
            )

    return invoice_pk


# ---------------------------------------------------------------------------
# READ
# ---------------------------------------------------------------------------

def get_all_invoices(db_path: str = DB_PATH) -> list[dict]:
    """Return all invoices (without line items)."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM invoices ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_invoice_by_pk(pk: int, db_path: str = DB_PATH) -> Optional[dict]:
    """Return a single invoice with its line items, or None."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM invoices WHERE id = ?", (pk,)
        ).fetchone()
        if not row:
            return None
        invoice = dict(row)
        items = conn.execute(
            "SELECT * FROM line_items WHERE invoice_fk = ?", (pk,)
        ).fetchall()
        invoice["line_items"] = [dict(i) for i in items]
    return invoice


def search_invoices_by_vendor(vendor: str, db_path: str = DB_PATH) -> list[dict]:
    """Return invoices whose vendor or vendor_matched contains the query (case-insensitive)."""
    pattern = f"%{vendor}%"
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM invoices
            WHERE vendor LIKE ? OR vendor_matched LIKE ?
            ORDER BY created_at DESC
            """,
            (pattern, pattern),
        ).fetchall()
    return [dict(r) for r in rows]
