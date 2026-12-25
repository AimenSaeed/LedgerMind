"""FastAPI application for LedgerMind (Backend & AI/ML module)."""

from __future__ import annotations

import csv
import io
import json
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from backend.categorizer import categorize_transaction
from backend.database import (
    get_connection,
    init_db,
    serialize_invoice,
    serialize_reconciliation,
    serialize_transaction,
)
from backend.matcher import reconcile_records
from backend.ocr_adapter import extract_invoice_safe
from backend.schemas import (
    DashboardSummary,
    InvoiceRecord,
    InvoiceUpdate,
    ReconciliationResult,
    TransactionRecord,
)

ALLOWED_INVOICE_EXTS = {".pdf", ".png", ".jpg", ".jpeg"}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="LedgerMind API",
    description="AI-Powered Financial Management and Invoice Analysis System (FastAPI prototype)",
    version="0.1.0",
    lifespan=lifespan,
)

# Enable CORS so Mujeeb's frontend can connect from any local dev server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "ledgermind-backend", "framework": "fastapi"}


@app.post("/api/invoices/upload", response_model=InvoiceRecord)
async def upload_invoice(file: UploadFile = File(...)) -> dict[str, Any]:
    filename = file.filename or "invoice.pdf"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_INVOICE_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: PDF, PNG, JPG, JPEG.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        extracted = extract_invoice_safe(tmp_path, filename)
    finally:
        tmp_path.unlink(missing_ok=True)

    category = categorize_transaction(extracted.get("supplier_name") or "", tx_type="debit")

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO invoices (
                source_filename, file_type, extraction_method,
                invoice_number, invoice_date, supplier_name, currency,
                total_amount, tax_amount, payment_information,
                confidence, needs_review, warnings, category
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                extracted["source_filename"],
                extracted["file_type"],
                extracted["extraction_method"],
                extracted.get("invoice_number"),
                extracted.get("invoice_date"),
                extracted.get("supplier_name"),
                extracted.get("currency", "PKR"),
                extracted.get("total_amount"),
                extracted.get("tax_amount"),
                json.dumps(extracted.get("payment_information", {})),
                json.dumps(extracted.get("confidence", {})),
                int(bool(extracted.get("needs_review", True))),
                json.dumps(extracted.get("warnings", [])),
                category,
            ),
        )
        row = conn.execute("SELECT * FROM invoices WHERE id = ?", (cur.lastrowid,)).fetchone()
    return serialize_invoice(row)


@app.get("/api/invoices", response_model=list[InvoiceRecord])
def list_invoices() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM invoices ORDER BY id DESC").fetchall()
    return [serialize_invoice(r) for r in rows]


@app.put("/api/invoices/{invoice_id}", response_model=InvoiceRecord)
def update_invoice(invoice_id: int, payload: InvoiceUpdate) -> dict[str, Any]:
    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Invoice {invoice_id} not found.")

        data = serialize_invoice(existing)
        updates = payload.model_dump(exclude_unset=True)

        if "payment_information" in updates and updates["payment_information"] is not None:
            merged_payment = {**data["payment_information"], **updates["payment_information"]}
            updates["payment_information"] = json.dumps(merged_payment)
        else:
            updates.pop("payment_information", None)

        if "needs_review" in updates and updates["needs_review"] is not None:
            updates["needs_review"] = int(bool(updates["needs_review"]))
        elif "needs_review" in updates:
            updates.pop("needs_review")

        if updates:
            set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
            values = list(updates.values()) + [invoice_id]
            conn.execute(f"UPDATE invoices SET {set_clause} WHERE id = ?", values)

        row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    return serialize_invoice(row)


@app.delete("/api/invoices/{invoice_id}", response_model=dict[str, Any])
def delete_invoice(invoice_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail=f"Invoice {invoice_id} not found.")
        conn.execute("DELETE FROM reconciliation_results WHERE invoice_id = ?", (invoice_id,))
        conn.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
    return {"deleted": True, "id": invoice_id}


@app.post("/api/transactions/upload", response_model=dict[str, Any])
async def upload_transactions(file: UploadFile = File(...)) -> dict[str, Any]:
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV bank statement files are supported.")

    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Could not decode CSV as UTF-8: {exc}")

    reader = csv.DictReader(io.StringIO(text))
    required_cols = {"transaction_id", "transaction_date", "description", "amount", "type"}
    if not reader.fieldnames or not required_cols.issubset(set(reader.fieldnames)):
        missing = sorted(required_cols - set(reader.fieldnames or []))
        raise HTTPException(
            status_code=400,
            detail=f"CSV is missing required columns: {missing}",
        )

    inserted = 0
    skipped = 0
    with get_connection() as conn:
        for row in reader:
            tx_id = (row.get("transaction_id") or "").strip()
            if not tx_id:
                skipped += 1
                continue
            tx_date = (row.get("transaction_date") or "").strip()
            description = (row.get("description") or "").strip()
            tx_type = (row.get("type") or "debit").strip().lower()
            if tx_type not in {"debit", "credit"}:
                tx_type = "debit"
            try:
                amount = float((row.get("amount") or "0").replace(",", "").strip())
            except ValueError:
                skipped += 1
                continue

            category = categorize_transaction(description, tx_type=tx_type)
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO transactions
                    (transaction_id, transaction_date, description, amount, type, category)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (tx_id, tx_date, description, amount, tx_type, category),
            )
            if cur.rowcount > 0:
                inserted += 1
            else:
                skipped += 1

    return {"filename": filename, "inserted": inserted, "skipped": skipped}


@app.get("/api/transactions", response_model=list[TransactionRecord])
def list_transactions() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC").fetchall()
    return [serialize_transaction(r) for r in rows]


@app.patch("/api/transactions/{tx_key}/category", response_model=TransactionRecord)
def update_transaction_category(tx_key: str, payload: dict[str, str]) -> dict[str, Any]:
    allowed = {
        "Food and supplies",
        "Office expenses",
        "Equipment",
        "Transportation",
        "Other expenses",
        "Income",
    }
    category = (payload.get("category") or "").strip()
    if category not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid category '{category}'.")

    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM transactions WHERE transaction_id = ? OR CAST(id AS TEXT) = ?",
            (tx_key, tx_key),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Transaction '{tx_key}' not found.")
        conn.execute("UPDATE transactions SET category = ? WHERE id = ?", (category, row["id"]))
        updated = conn.execute("SELECT * FROM transactions WHERE id = ?", (row["id"],)).fetchone()
    return serialize_transaction(updated)


@app.post("/api/reconcile", response_model=list[ReconciliationResult])
def run_reconciliation() -> list[dict[str, Any]]:
    with get_connection() as conn:
        inv_rows = conn.execute("SELECT * FROM invoices ORDER BY id ASC").fetchall()
        tx_rows = conn.execute("SELECT * FROM transactions ORDER BY transaction_date ASC, id ASC").fetchall()

        invoices = [serialize_invoice(r) for r in inv_rows]
        transactions = [serialize_transaction(r) for r in tx_rows]

        results = reconcile_records(invoices, transactions)

        conn.execute("DELETE FROM reconciliation_results")
        for res in results:
            conn.execute(
                """
                INSERT INTO reconciliation_results (
                    invoice_id, invoice_number, source_filename, transaction_id,
                    status, message, needs_manual_review, amount_difference
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    res["invoice_id"],
                    res["invoice_number"],
                    res["source_filename"],
                    res["transaction_id"],
                    res["status"],
                    res["message"],
                    int(bool(res["needs_manual_review"])),
                    res["amount_difference"],
                ),
            )

        saved_rows = conn.execute("SELECT * FROM reconciliation_results ORDER BY id ASC").fetchall()
    return [serialize_reconciliation(r) for r in saved_rows]


@app.get("/api/discrepancies", response_model=list[ReconciliationResult])
def list_discrepancies() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM reconciliation_results WHERE needs_manual_review = 1 ORDER BY id ASC"
        ).fetchall()
    return [serialize_reconciliation(r) for r in rows]


@app.get("/api/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary() -> dict[str, Any]:
    with get_connection() as conn:
        tx_rows = conn.execute("SELECT * FROM transactions").fetchall()
        inv_count = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
        needs_review_count = conn.execute("SELECT COUNT(*) FROM invoices WHERE needs_review = 1").fetchone()[0]
        rec_rows = conn.execute("SELECT status, needs_manual_review FROM reconciliation_results").fetchall()

    total_income = 0.0
    total_expenses = 0.0
    category_breakdown: dict[str, float] = {}

    for tx in tx_rows:
        amount = float(tx["amount"])
        if tx["type"] == "credit":
            total_income += amount
        else:
            total_expenses += amount
            cat = tx["category"]
            category_breakdown[cat] = round(category_breakdown.get(cat, 0.0) + amount, 2)

    status_counts: dict[str, int] = {}
    discrepancy_count = 0
    for r in rec_rows:
        st = r["status"]
        status_counts[st] = status_counts.get(st, 0) + 1
        if r["needs_manual_review"]:
            discrepancy_count += 1

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "net_balance": round(total_income - total_expenses, 2),
        "invoice_count": int(inv_count),
        "transaction_count": len(tx_rows),
        "needs_review_invoices": int(needs_review_count),
        "discrepancy_count": discrepancy_count,
        "status_counts": status_counts,
        "category_breakdown": category_breakdown,
    }
