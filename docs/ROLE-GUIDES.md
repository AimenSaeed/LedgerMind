# Role Guides and Shared Data Contract

Each team member owns one core module so development stays parallel, predictable, and easy to integrate. All cross-module data follows the Shared Data Contract in Section 4.

---

## 1. Aimen Saeed: Invoice Processing / OCR (`ocr/`, `data/`, `tests/ocr/`)

### Responsibilities
- Create and maintain the reproducible synthetic dataset in `data/generate_sample_data.py`:
  - 18 diverse synthetic invoices (`data/sample_invoices/`): clean PDFs (3 layouts, PKR and USD), edge-case PDFs (duplicate, no tax, missing payment, alternate date format), clean images (PNG/JPG and receipt), and noisy scans (tilted, blurry, partial).
  - 25-row paired bank statement CSV (`data/sample_bank_statements/bank_statement_dec_2026.csv`).
  - Ground truth files (`data/expected_outputs/invoices_ground_truth.json`, `bank_transactions_labels.csv`).
- Build the modular OCR pipeline:
  - `ocr/check_env.py`: environment check for PyMuPDF, Pillow, pytesseract, and Tesseract binary.
  - `ocr/reader.py`: smart router (digital PDF to PyMuPDF, scanned PDF to PyMuPDF + Tesseract `hybrid` fallback, images with Pillow preprocessing to Tesseract). Supports both file paths and raw bytes.
  - `ocr/parser.py`: line-anchored field extractor and normalizer handling both same-line OCR output and split-line PDF output; normalizes ISO dates, currencies, and amounts (`PKR`, `Rs.`, `USD`, `EUR`, `GBP`).
  - `ocr/extractor.py`: public API (`extract_invoice`, `extract_invoice_bytes`), arithmetic sanity checks (`subtotal + tax == total`, `tax <= total`, non-negative values), weighted confidence scores, `needs_review`, and graceful error handling.
- Maintain `tests/ocr/test_ocr.py` (24 automated tests).

### Verified Prototype Results
- **Extraction accuracy:** 18/18 invoices x 9 fields = **162/162 exact matches (100%)** on the synthetic benchmark.
- **Automated tests:** 24/24 passed (image tests auto-skip cleanly when the Tesseract binary is unavailable in CI).

---

## 2. Hassan Ahmad: Backend and AI/ML (`backend/`, `tests/backend/`)

### Responsibilities
- Build and maintain the FastAPI server (`backend/main.py`) with CORS enabled for local frontend servers.
- Manage SQLite persistence (`backend/database.py`): `invoices`, `transactions`, and `reconciliation_results` tables.
- Define Pydantic request/response contracts (`backend/schemas.py`) matching Section 4.
- Connect the OCR pipeline via `backend/ocr_adapter.py` while preserving the original uploaded `source_filename`.
- Implement transaction categorization (`backend/categorizer.py`): Scikit-learn (`TfidfVectorizer` + `LogisticRegression`) with whole-word regex keyword fallback supporting singular and plural vendor terms (credits map to `Income`).
- Implement reconciliation and discrepancy detection (`backend/matcher.py`):
  - Duplicate invoice detection (`invoice_number` + `total_amount`).
  - Payment reference matching first, then supplier token similarity + date tolerance (5 days) + amount tolerance (0.01).
  - Status classification: `matched`, `amount_mismatch`, `missing_transaction`, `unmatched_invoice`, and `duplicate_record`.
  - Duplicate bank transaction detection (date + normalized description + amount).
- Support CRUD corrections: `PUT /api/invoices/{id}`, `DELETE /api/invoices/{id}` (for discarding unconfirmed uploads), and `PATCH /api/transactions/{tx_key}/category`.
- Maintain `tests/backend/test_backend.py` (5 automated tests).

### Verified Prototype Results
- **Categorization accuracy:** 25/25 exact matches (100%) on the sample bank CSV (including `CARD CLOUDDESK SOFTWARE INC` mapped to `Other expenses`).
- **Reconciliation:** detects all 5 statuses with neutral manual-review wording (zero use of "fraud").
- **Automated tests:** 5/5 passed.

---

## 3. Mujeeb Ullah: Frontend / UI (`frontend/`)

### Responsibilities
- Build a responsive web dashboard using HTML5, CSS3, Vanilla JavaScript, and Lucide icons.
- Core views (`frontend/index.html`, `frontend/css/styles.css`, `frontend/js/app.js`):
  1. **Dashboard:** total income, total expenses, net balance, invoice count, monthly cashflow chart, expense category breakdown, and recent transactions.
  2. **Invoices (Upload and Review):** drag-and-drop PDF/PNG/JPG upload, **Needs manual review** banner displaying OCR `warnings` and overall confidence percentage, editable field form saving via `PUT /api/invoices/{id}`, and Discard action calling `DELETE /api/invoices/{id}`.
  3. **Transactions:** import bank CSV (accepts both contract columns and legacy `date,description,amount`), manual transaction entry wired to FastAPI, search/category filter, sorting, and persistent category dropdown edits.
  4. **Matching:** displays reconciliation results from `POST /api/reconcile` with status filters (`All`, `Matched`, `Needs review`), currency-aware formatting, and human confirm/reject actions.
  5. **Alerts:** displays discrepancies framed as possible differences for manual review, with mark-reviewed tracking.
  6. **Reports:** summary totals, charts, open discrepancies list, CSV exports, and print view.
- Maintain `frontend/js/api.js` with live FastAPI integration (`http://127.0.0.1:8000/api`) and safe offline mock fallback (`USE_MOCK: true`).

### Prototype Checkpoints
- Connected to FastAPI with zero console errors.
- Supports both contract CSV and manual transaction persistence in SQLite.
- Preserves invoice edits and displays OCR warnings clearly.

---

## 4. Shared Data Contract

Update this section and `data/expected_outputs/sample_invoice_output.json` in the same PR whenever any shared field name, type, or status value changes.

### A. OCR Output JSON (`extract_invoice` / `extract_invoice_bytes`)

```json
{
  "source_filename": "inv_001_clean_office.pdf",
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
    "invoice_date": 0.96,
    "supplier_name": 0.96,
    "total_amount": 0.96,
    "tax_amount": 0.92,
    "payment_information": 0.91,
    "overall": 0.95
  },
  "needs_review": false,
  "warnings": []
}
```

- `file_type`: `"pdf" | "png" | "jpg" | "jpeg"`
- `extraction_method`: `"pymupdf" | "tesseract" | "hybrid"`
- Nullable fields when missing/unreadable: `invoice_number`, `invoice_date` (`YYYY-MM-DD`), `supplier_name`, `currency`, `total_amount` (float), `tax_amount` (float), and `payment_information` subfields (`method`, `status`, `reference`).
- `confidence`: floats in `[0.0, 1.0]` per key plus `overall`.
- `needs_review`: `true` if any required field is `null`, overall confidence `< 0.75`, arithmetic check fails, or `warnings` is non-empty.

### B. Bank Statement CSV Columns

| Column | Type | Example |
| --- | --- | --- |
| `transaction_id` | string | `TXN-88912` |
| `transaction_date` | `YYYY-MM-DD` | `2026-12-10` |
| `description` | string | `IBFT ACME OFFICE SUPPLIES` |
| `amount` | float | `15750.00` |
| `type` | `"debit" \| "credit"` | `debit` |

### C. Transaction Categories

- `Food and supplies`
- `Office expenses`
- `Equipment`
- `Transportation`
- `Other expenses`
- `Income` (assigned automatically for `credit` transactions)

### D. Reconciliation Statuses

| Status | Meaning |
| --- | --- |
| `matched` | Invoice matches a bank transaction within amount/date tolerance |
| `amount_mismatch` | Possible match found, amounts differ (needs manual review) |
| `missing_transaction` | Expected transaction appears missing for a pending invoice (needs manual review) |
| `duplicate_record` | Possible duplicate invoice or bank transaction (needs manual review) |
| `unmatched_invoice` | No matching bank record found (needs manual review) |

### E. Implemented Backend REST API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health check |
| `POST` | `/api/invoices/upload` | Upload PDF/image, run OCR, store invoice record |
| `GET` | `/api/invoices` | List all stored invoices |
| `PUT` | `/api/invoices/{invoice_id}` | Save user corrections to OCR-extracted fields |
| `DELETE` | `/api/invoices/{invoice_id}` | Discard/delete an invoice and its reconciliation rows |
| `POST` | `/api/transactions/upload` | Upload bank statement CSV and auto-categorize rows |
| `GET` | `/api/transactions` | List stored transactions |
| `PATCH` | `/api/transactions/{tx_key}/category` | Override category for a transaction |
| `POST` | `/api/reconcile` | Run invoice-to-bank matching and discrepancy detection |
| `GET` | `/api/discrepancies` | List records flagged with `needs_manual_review = true` |
| `GET` | `/api/dashboard/summary` | Income, expenses, net balance, counts, and category breakdown |
