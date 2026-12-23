"""Rule & tolerance-based invoice-to-bank matching and discrepancy detection.

All flagged items use neutral "Needs manual review" wording — never "fraud".
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

AMOUNT_TOLERANCE = 0.01
DATE_TOLERANCE_DAYS = 5


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip()[:10])
    except ValueError:
        return None


def _tokens(text: str | None) -> set[str]:
    if not text:
        return set()
    stop = {"ltd", "inc", "co", "pos", "ibft", "card", "debit", "cash", "wdr", "the", "and"}
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in stop}


def _name_similarity(supplier: str | None, description: str | None) -> float:
    a = _tokens(supplier)
    b = _tokens(description)
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def _days_apart(inv_date: str | None, tx_date: str | None) -> int | None:
    d1 = _parse_date(inv_date)
    d2 = _parse_date(tx_date)
    if not d1 or not d2:
        return None
    return abs((d1 - d2).days)


def reconcile_records(
    invoices: list[dict[str, Any]],
    transactions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compare invoices and debit bank transactions and return reconciliation results."""
    results: list[dict[str, Any]] = []
    debit_txns = [t for t in transactions if t.get("type") == "debit"]
    tx_by_id = {t["transaction_id"]: t for t in debit_txns}
    used_tx_ids: set[str] = set()

    # 1. Detect duplicate invoices (same invoice_number + total_amount)
    seen_invoice_keys: dict[tuple[str, float | None], int] = {}

    for inv in invoices:
        inv_id = inv.get("id")
        inv_num = inv.get("invoice_number")
        filename = inv.get("source_filename")
        inv_amount = inv.get("total_amount")
        inv_date = inv.get("invoice_date")
        supplier = inv.get("supplier_name")
        payment_info = inv.get("payment_information") or {}
        payment_ref = payment_info.get("reference")
        payment_status = (payment_info.get("status") or "").lower()

        if inv_num:
            dup_key = (inv_num.strip().upper(), round(float(inv_amount), 2) if inv_amount is not None else None)
            if dup_key in seen_invoice_keys:
                results.append(
                    {
                        "invoice_id": inv_id,
                        "invoice_number": inv_num,
                        "source_filename": filename,
                        "transaction_id": payment_ref,
                        "status": "duplicate_record",
                        "message": f"Possible duplicate invoice ({inv_num}) — needs manual review.",
                        "needs_manual_review": True,
                        "amount_difference": 0.0,
                    }
                )
                continue
            seen_invoice_keys[dup_key] = inv_id

        # 2. Match by payment reference first (strongest signal)
        candidate: dict[str, Any] | None = None
        if payment_ref and payment_ref in tx_by_id:
            candidate = tx_by_id[payment_ref]

        # 3. Otherwise search by supplier similarity + date tolerance
        if candidate is None:
            best_score = 0.0
            for tx in debit_txns:
                if tx["transaction_id"] in used_tx_ids:
                    continue
                sim = _name_similarity(supplier, tx.get("description"))
                gap = _days_apart(inv_date, tx.get("transaction_date"))
                within_date = gap is None or gap <= DATE_TOLERANCE_DAYS
                amt_match = (
                    inv_amount is not None
                    and abs(float(inv_amount) - float(tx["amount"])) <= AMOUNT_TOLERANCE
                )
                score = (2.0 if sim >= 0.5 else sim) + (1.0 if within_date else 0.0) + (1.5 if amt_match else 0.0)
                if (sim >= 0.5 and within_date) and score > best_score:
                    best_score = score
                    candidate = tx

        if candidate is None:
            if payment_status == "pending":
                results.append(
                    {
                        "invoice_id": inv_id,
                        "invoice_number": inv_num,
                        "source_filename": filename,
                        "transaction_id": None,
                        "status": "missing_transaction",
                        "message": "Expected transaction record appears missing (pending payment) — needs manual review.",
                        "needs_manual_review": True,
                        "amount_difference": None,
                    }
                )
            else:
                results.append(
                    {
                        "invoice_id": inv_id,
                        "invoice_number": inv_num,
                        "source_filename": filename,
                        "transaction_id": None,
                        "status": "unmatched_invoice",
                        "message": "No matching bank record found — needs manual review.",
                        "needs_manual_review": True,
                        "amount_difference": None,
                    }
                )
            continue

        used_tx_ids.add(candidate["transaction_id"])
        tx_amount = float(candidate["amount"])

        if inv_amount is None:
            results.append(
                {
                    "invoice_id": inv_id,
                    "invoice_number": inv_num,
                    "source_filename": filename,
                    "transaction_id": candidate["transaction_id"],
                    "status": "unmatched_invoice",
                    "message": "Invoice total amount is missing — needs manual review.",
                    "needs_manual_review": True,
                    "amount_difference": None,
                }
            )
            continue

        diff = round(float(inv_amount) - tx_amount, 2)
        if abs(diff) <= AMOUNT_TOLERANCE:
            results.append(
                {
                    "invoice_id": inv_id,
                    "invoice_number": inv_num,
                    "source_filename": filename,
                    "transaction_id": candidate["transaction_id"],
                    "status": "matched",
                    "message": "Invoice matches bank transaction within tolerance.",
                    "needs_manual_review": False,
                    "amount_difference": 0.0,
                }
            )
        else:
            results.append(
                {
                    "invoice_id": inv_id,
                    "invoice_number": inv_num,
                    "source_filename": filename,
                    "transaction_id": candidate["transaction_id"],
                    "status": "amount_mismatch",
                    "message": (
                        f"Possible match found with {candidate['transaction_id']}, "
                        f"but amounts differ by {diff:+.2f} — needs manual review."
                    ),
                    "needs_manual_review": True,
                    "amount_difference": diff,
                }
            )

    # 4. Detect duplicate bank transactions (same date + description + amount)
    seen_tx_keys: dict[tuple[str, str, float], str] = {}
    for tx in debit_txns:
        tx_key = (
            str(tx.get("transaction_date", "")).strip(),
            " ".join(sorted(_tokens(tx.get("description")))),
            round(float(tx.get("amount", 0.0)), 2),
        )
        if tx_key in seen_tx_keys:
            results.append(
                {
                    "invoice_id": None,
                    "invoice_number": None,
                    "source_filename": None,
                    "transaction_id": tx["transaction_id"],
                    "status": "duplicate_record",
                    "message": (
                        f"Possible duplicate bank transaction ({tx['transaction_id']} matches "
                        f"{seen_tx_keys[tx_key]}) — needs manual review."
                    ),
                    "needs_manual_review": True,
                    "amount_difference": 0.0,
                }
            )
        else:
            seen_tx_keys[tx_key] = tx["transaction_id"]

    return results
