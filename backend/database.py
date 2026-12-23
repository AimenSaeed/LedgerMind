"""SQLite database setup and helpers for LedgerMind backend."""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "ledgermind.db"


def get_db_path() -> Path:
    env_path = os.getenv("LEDGERMIND_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables if they do not exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                extraction_method TEXT NOT NULL,
                invoice_number TEXT,
                invoice_date TEXT,
                supplier_name TEXT,
                currency TEXT,
                total_amount REAL,
                tax_amount REAL,
                payment_information TEXT NOT NULL,
                confidence TEXT NOT NULL,
                needs_review INTEGER NOT NULL DEFAULT 1,
                warnings TEXT NOT NULL,
                category TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT UNIQUE NOT NULL,
                transaction_date TEXT NOT NULL,
                description TEXT NOT NULL,
                amount REAL NOT NULL,
                type TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS reconciliation_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER,
                invoice_number TEXT,
                source_filename TEXT,
                transaction_id TEXT,
                status TEXT NOT NULL,
                message TEXT NOT NULL,
                needs_manual_review INTEGER NOT NULL DEFAULT 0,
                amount_difference REAL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (invoice_id) REFERENCES invoices(id)
            );
            """
        )


def serialize_invoice(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "source_filename": row["source_filename"],
        "file_type": row["file_type"],
        "extraction_method": row["extraction_method"],
        "invoice_number": row["invoice_number"],
        "invoice_date": row["invoice_date"],
        "supplier_name": row["supplier_name"],
        "currency": row["currency"],
        "total_amount": row["total_amount"],
        "tax_amount": row["tax_amount"],
        "payment_information": json.loads(row["payment_information"]),
        "confidence": json.loads(row["confidence"]),
        "needs_review": bool(row["needs_review"]),
        "warnings": json.loads(row["warnings"]),
        "category": row["category"],
        "created_at": row["created_at"],
    }


def serialize_transaction(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "transaction_id": row["transaction_id"],
        "transaction_date": row["transaction_date"],
        "description": row["description"],
        "amount": float(row["amount"]),
        "type": row["type"],
        "category": row["category"],
        "created_at": row["created_at"],
    }


def serialize_reconciliation(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "invoice_id": row["invoice_id"],
        "invoice_number": row["invoice_number"],
        "source_filename": row["source_filename"],
        "transaction_id": row["transaction_id"],
        "status": row["status"],
        "message": row["message"],
        "needs_manual_review": bool(row["needs_manual_review"]),
        "amount_difference": row["amount_difference"],
        "created_at": row["created_at"],
    }
