# Role Guides & Shared Data Contract

Every team member owns one module so we can build in parallel without stepping on each other's files. All cross-module data **must** follow the Shared Data Contract below.

---

## 1. Aimen Saeed — Invoice Processing / OCR (`ocr/`)

### Responsibilities
- Collect/create **synthetic or public** sample invoices (clean PDFs, scanned PDFs, JPG/PNG photos).
- Build the OCR pipeline using **PyMuPDF (`fitz`)** for text-based PDFs and **Tesseract OCR (`pytesseract` + `Pillow`)** for images/scanned documents.
- Extract all required invoice fields and normalize values (ISO dates, numeric amounts without currency symbols/commas).
- Handle missing, ambiguous, or low-quality fields cleanly by returning `null` + `warnings` + `needs_review: true` (never crash).
- Expose a clean Python entrypoint function (e.g., `extract_invoice(file_path) -> dict`) matching the contract below.
- Evaluate extraction accuracy on Day 4 across clean vs. noisy samples and document limitations.

### Definition of Done (Prototype)
- Accepts PDF, PNG, JPG/JPEG inputs from `data/sample_invoices/`.
- Returns valid JSON/dict matching [`data/expected_outputs/sample_invoice_output.json`](data/expected_outputs/sample_invoice_output.json).
- Flags low-confidence or missing fields with `needs_review: true`.

---

## 2. Hassan Ahmad — Backend & AI/ML (`backend/`)

### Responsibilities
- Confirm backend framework (**FastAPI** or **Flask**) on Day 1 and set up the SQLite database schema.
- Build REST endpoints connecting `frontend/` and `ocr/`.
- Prepare synthetic bank statement CSV records (`data/sample_bank_statements/`).
- Implement **transaction categorization** using **Scikit-learn** (baseline model + fallback rule if needed).
- Implement **invoice-to-bank matching** (amount, date tolerance, description/reference similarity).
- Implement **discrepancy detection**: `amount_mismatch`, `missing_transaction`, `duplicate_record`, `unmatched_invoice`.
- Save user corrections to OCR-extracted fields (`PUT /api/invoices/{id}`).
- Always return neutral **manual review** statuses (never "fraud").

### Definition of Done (Prototype)
- Full API workflow works locally: upload invoice → extract → store → upload CSV → categorize → match → list discrepancies → dashboard summary.
- Handles `null` OCR fields gracefully without 500 errors.

---

## 3. Mujeeb Ullah — Frontend / UI (`frontend/`)

### Responsibilities
- Build responsive pages using **HTML, CSS, JavaScript** (Bootstrap optional).
- Core views:
  1. **Dashboard** — totals (income, expenses), summaries, category chart (Matplotlib/Plotly or Chart.js)
  2. **Invoice Upload & Review** — upload PDF/image, show extracted fields, let user **edit/correct** values when `needs_review` is `true`
  3. **Transactions** — table with categories and CSV upload
  4. **Matching & Discrepancy Alerts** — clear status badges framed as **"Needs manual review"**, never "fraud"
- Add basic client-side validation (file types, required fields, friendly error states).
- Connect pages to Hassan's backend APIs on Day 3 using mock JSON first if APIs aren't ready yet.
- Capture clean screenshots for Day 4 slides/presentation.

### Definition of Done (Prototype)
- All pages navigate cleanly with no broken links or console errors.
- Users can upload an invoice, inspect/edit OCR results, upload bank CSV, and view matched/flagged records end-to-end.

---

## 4. Shared Data Contract (Confirm on Day 1)

If any field name, type, or status changes later, update **this section** and [`data/expected_outputs/sample_invoice_output.json`](data/expected_outputs/sample_invoice_output.json) in the same PR.

### A. OCR → Backend Output JSON

```json
{
  "source_filename": "sample_inv_001.pdf",
  "file_type": "pdf",
  "extraction_method": "pymupdf",
  "invoice_number": "INV-2026-001",
  "invoice_date": "2026-12-10",
  "supplier_name": "Acme Office Supplies",
  "currency": "PKR",
  "total_amount": 15750.0,
  "tax_amount": 750.0,
  "payment_information": {
    "method": "Bank Transfer",
    "status": "Paid",
    "reference": "TXN-88912"
  },
  "confidence": {
    "invoice_number": 0.96,
    "invoice_date": 0.94,
    "supplier_name": 0.91,
    "total_amount": 0.98,
    "tax_amount": 0.9,
    "payment_information": 0.85,
    "overall": 0.92
  },
  "needs_review": false,
  "warnings": []
}
```

- `file_type`: `"pdf" | "png" | "jpg" | "jpeg"`
- `extraction_method`: `"pymupdf" | "tesseract" | "hybrid"`
- Nullable fields when missing/unreadable: `invoice_number`, `invoice_date` (`YYYY-MM-DD`), `supplier_name`, `currency`, `total_amount` (float), `tax_amount` (float), `payment_information` (keys may be `null`).
- `confidence`: floats `0.0–1.0` per key + `"overall"`.
- `needs_review`: `true` if any key field is `null`, confidence `< 0.75`, or `warnings` is non-empty.

### B. Bank Statement CSV Columns

| Column | Type | Example |
| --- | --- | --- |
| `transaction_id` | string | `TXN-88912` |
| `transaction_date` | `YYYY-MM-DD` | `2026-12-11` |
| `description` | string | `ACME OFFICE SUPPLIES` |
| `amount` | float | `15750.00` |
| `type` | `"debit" \| "credit"` | `debit` |

### C. Transaction Categories

- `Food and supplies`
- `Office expenses`
- `Equipment`
- `Transportation`
- `Other expenses`

### D. Matching & Discrepancy Statuses

| Status | Meaning |
| --- | --- |
| `matched` | Invoice matches a bank transaction within configured tolerance |
| `amount_mismatch` | Possible match found, amounts differ — needs manual review |
| `missing_transaction` | Expected transaction record appears missing — needs manual review |
| `duplicate_record` | Possible duplicate invoice or transaction — needs manual review |
| `unmatched_invoice` | No matching bank record found — needs manual review |

### E. Draft API Endpoints (Hassan to confirm)

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/invoices/upload` | Upload PDF/image → run OCR → return extracted JSON |
| `PUT` | `/api/invoices/{id}` | Save user corrections to OCR fields |
| `GET` | `/api/invoices` | List invoices |
| `POST` | `/api/transactions/upload` | Upload bank statement CSV |
| `GET` | `/api/transactions` | List categorized transactions |
| `POST` | `/api/reconcile` | Run matching & discrepancy detection |
| `GET` | `/api/discrepancies` | List items flagged for manual review |
| `GET` | `/api/dashboard/summary` | Income, expense totals, counts & category breakdown |
