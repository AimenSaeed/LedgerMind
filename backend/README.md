# LedgerMind Backend & AI/ML (`backend/`)

FastAPI backend, SQLite database, Scikit-learn ML transaction categorizer, and rule/tolerance-based invoice-to-bank matching & discrepancy detection for **LedgerMind**.

---

## Setup & Run Locally

```powershell
# Install backend dependencies
pip install -r backend/requirements.txt

# Start FastAPI server (with auto-reload)
python -m uvicorn backend.main:app --reload
```

- **API Base URL:** `http://127.0.0.1:8000`
- **Interactive Swagger Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/api/health`

---

## API Endpoints (For Frontend Integration)

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/invoices/upload` | Upload PDF/PNG/JPG invoice → OCR → save to DB |
| `GET` | `/api/invoices` | List all uploaded invoices |
| `PUT` | `/api/invoices/{invoice_id}` | Save manual user corrections to OCR fields |
| `POST` | `/api/transactions/upload` | Upload bank statement CSV → ML categorize → save to DB |
| `GET` | `/api/transactions` | List all categorized transactions |
| `POST` | `/api/reconcile` | Run invoice-to-bank matching & discrepancy detection |
| `GET` | `/api/discrepancies` | List items flagged **"needs manual review"** |
| `GET` | `/api/dashboard/summary` | Income, expenses, net balance, counts & category breakdown |

> **CORS** is enabled for local development so `frontend/` can connect directly to `http://127.0.0.1:8000`.

---

## Modules

- `main.py` — FastAPI routes, file validation, CORS, and startup DB initialization.
- `database.py` — SQLite schema (`invoices`, `transactions`, `reconciliation_results`) & serializers.
- `schemas.py` — Pydantic models matching [ROLE-GUIDES.md](../ROLE-GUIDES.md).
- `categorizer.py` — Scikit-learn (`TfidfVectorizer` + `LogisticRegression`) model for the 5 proposal categories + keyword fallback.
- `matcher.py` — Matching & discrepancy engine (`matched`, `amount_mismatch`, `missing_transaction`, `duplicate_record`, `unmatched_invoice`). All flags use neutral **manual review** wording — never "fraud".
- `ocr_adapter.py` — Bridge to `ocr/extractor.py` (`extract_invoice`). Falls back gracefully if `ocr/extractor.py` is not yet merged.

---

## Notes
- Database file (`backend/ledgermind.db`) is created automatically at runtime and must **not** be committed to Git.
- Tesseract OCR is required separately when running image OCR via `ocr/`:
  ```powershell
  winget install --id UB-Mannheim.TesseractOCR --exact
  ```
