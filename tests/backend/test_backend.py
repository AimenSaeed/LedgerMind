"""Unit tests for LedgerMind backend modules (categorizer, matcher, database)."""

from __future__ import annotations

import csv
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.categorizer import categorize_transaction
from backend.database import get_connection, init_db
from backend.matcher import reconcile_records

BANK_CSV = ROOT / "data" / "sample_bank_statements" / "bank_statement_dec_2026.csv"
LABELS_CSV = ROOT / "data" / "expected_outputs" / "bank_transactions_labels.csv"
GROUND_TRUTH_JSON = ROOT / "data" / "expected_outputs" / "invoices_ground_truth.json"


def _load_transactions() -> list[dict]:
    txns = []
    with BANK_CSV.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["amount"] = float(row["amount"])
            row["category"] = categorize_transaction(row["description"], row["type"])
            txns.append(row)
    return txns


def test_categorizer_sample_accuracy() -> None:
    txns = _load_transactions()
    with LABELS_CSV.open(encoding="utf-8") as f:
        expected = {r["transaction_id"]: r["expected_category"] for r in csv.DictReader(f)}

    correct = sum(1 for t in txns if t["category"] == expected[t["transaction_id"]])
    assert correct == len(txns), f"Expected {len(txns)}/{len(txns)} correct, got {correct}/{len(txns)}"


def test_categorizer_clouddesk_not_substring_desk() -> None:
    assert categorize_transaction("CARD CLOUDDESK SOFTWARE INC", "debit") == "Other expenses"


def test_categorizer_credit_is_income() -> None:
    assert categorize_transaction("CLIENT PAYMENT ALPHA", "credit") == "Income"


def test_matcher_detects_all_statuses() -> None:
    txns = _load_transactions()
    gt = json.loads(GROUND_TRUTH_JSON.read_text(encoding="utf-8"))
    invoices = [{"id": i, "source_filename": item["source_filename"], **item["expected_fields"]} for i, item in enumerate(gt, 1)]

    results = reconcile_records(invoices, txns)
    statuses = {r["status"] for r in results}
    assert "matched" in statuses
    assert "amount_mismatch" in statuses
    assert "duplicate_record" in statuses
    assert "missing_transaction" in statuses
    assert "unmatched_invoice" in statuses

    for r in results:
        assert "fraud" not in r["message"].lower()


def test_database_init_creates_tables() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "test.db"
        prev = os.environ.get("LEDGERMIND_DB_PATH")
        os.environ["LEDGERMIND_DB_PATH"] = str(db_file)
        try:
            init_db()
            with get_connection() as conn:
                tables = {
                    row[0]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
            assert {"invoices", "transactions", "reconciliation_results"}.issubset(tables)
        finally:
            if prev is None:
                os.environ.pop("LEDGERMIND_DB_PATH", None)
            else:
                os.environ["LEDGERMIND_DB_PATH"] = prev
