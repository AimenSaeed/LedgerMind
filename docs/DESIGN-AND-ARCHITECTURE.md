# Design and Architecture

Technical design reference for **LedgerMind**, covering system architecture, UML diagrams, database design, OCR routing logic, and API contracts matching the implemented codebase.

---

## 1. High-Level System Architecture

```mermaid
flowchart TB
    User["Small Business User / Accountant"]

    subgraph FE["Frontend Layer (frontend/) - Mujeeb Ullah"]
        UI["HTML5 / CSS3 / Vanilla JS Dashboard"]
        APIClient["api.js (REST Client + Offline Fallback)"]
        UI --> APIClient
    end

    subgraph BE["Backend Layer (backend/) - Hassan Ahmad"]
        FastAPI["FastAPI App (backend/main.py)"]
        Schemas["Pydantic Schemas (schemas.py)"]
        Adapter["OCR Adapter (ocr_adapter.py)"]
        Cat["Categorizer (categorizer.py)"]
        Matcher["Reconciliation Engine (matcher.py)"]
        DBLayer["Database Helpers (database.py)"]
        FastAPI --> Schemas
        FastAPI --> Adapter
        FastAPI --> Cat
        FastAPI --> Matcher
        FastAPI --> DBLayer
    end

    subgraph OCR["OCR Module (ocr/) - Aimen Saeed"]
        Extractor["Extractor & Validator (extractor.py)"]
        Reader["Document Reader & Router (reader.py)"]
        Parser["Field Parser & Normalizer (parser.py)"]
        PyMuPDF["PyMuPDF (Digital PDF Text)"]
        Tesseract["Tesseract OCR + Pillow (Images / Scans)"]
        Extractor --> Reader
        Extractor --> Parser
        Reader --> PyMuPDF
        Reader --> Tesseract
    end

    SQLite[("SQLite Database\nledgermind.db")]

    User --> UI
    APIClient -- "HTTP / JSON (CORS)" --> FastAPI
    Adapter -- "extract_invoice(path)" --> Extractor
    DBLayer --> SQLite
```

---

## 2. Use Case Diagram

```mermaid
flowchart LR
    Actor(("User"))

    subgraph Sys["LedgerMind System"]
        UC1["Upload Invoice (PDF / PNG / JPG)"]
        UC2["Review, Edit or Discard Extracted Fields"]
        UC3["Import Bank Statement CSV or Add Transaction"]
        UC4["Override Transaction Category"]
        UC5["Run Invoice-to-Bank Reconciliation"]
        UC6["Review Discrepancy Alerts"]
        UC7["View Dashboard Charts and Export CSV Reports"]
    end

    Actor --> UC1
    Actor --> UC2
    Actor --> UC3
    Actor --> UC4
    Actor --> UC5
    Actor --> UC6
    Actor --> UC7
```

---

## 3. Sequence Diagram: Invoice Upload, Review and Reconciliation

```mermaid
sequenceDiagram
    actor U as User
    participant FE as Frontend (app.js / api.js)
    participant API as FastAPI (backend/main.py)
    participant OCR as OCR Pipeline (ocr/)
    participant DB as SQLite (ledgermind.db)
    participant ML as Categorizer & Matcher

    U->>FE: Drop invoice file (PDF / PNG / JPG)
    FE->>API: POST /api/invoices/upload (multipart)
    API->>OCR: extract_invoice(temp_path)
    OCR-->>API: Contract JSON (fields, confidence, needs_review, warnings)
    API->>API: Restore original source_filename
    API->>ML: categorize_transaction(supplier_name, debit)
    API->>DB: INSERT INTO invoices
    DB-->>API: InvoiceRecord
    API-->>FE: InvoiceRecord JSON
    FE-->>U: Show editable form + review banner / warnings

    alt User saves corrections
        U->>FE: Click Save invoice
        FE->>API: PUT /api/invoices/{id}
        API->>DB: UPDATE invoices
        DB-->>API: Updated InvoiceRecord
    else User discards upload
        U->>FE: Click Discard
        FE->>API: DELETE /api/invoices/{id}
        API->>DB: DELETE FROM invoices & reconciliation_results
    end

    FE->>API: POST /api/reconcile
    API->>DB: SELECT invoices & transactions
    API->>ML: reconcile_records(invoices, transactions)
    ML-->>API: Matched / discrepancy results (manual review wording)
    API->>DB: Replace reconciliation_results rows
    API-->>FE: ReconciliationResult[]
    FE-->>U: Render Dashboard, Matching & Alerts
```

---

## 4. OCR Routing and Validation State Diagram

```mermaid
stateDiagram-v2
    [*] --> ValidateInput: File path or raw bytes
    ValidateInput --> ErrorFallback: Empty, missing, unsupported or corrupt
    ValidateInput --> ReadPDF: Extension is .pdf
    ValidateInput --> PreprocessImage: Extension is .png / .jpg / .jpeg

    ReadPDF --> PyMuPDFText: Embedded text >= 30 chars
    ReadPDF --> RenderPages: Embedded text < 30 chars (scanned PDF)
    RenderPages --> PreprocessImage: Render at 200 DPI (hybrid)

    PreprocessImage --> TesseractOCR: EXIF rotate, grayscale, upscale, autocontrast, sharpen
    PyMuPDFText --> ParseFields
    TesseractOCR --> ParseFields

    ParseFields --> ValidateMath: Same-line & split-line regex extraction
    ValidateMath --> ComputeConfidence: Check subtotal + tax = total, tax <= total, non-negative
    ComputeConfidence --> NeedsReview: Missing required field, overall < 0.75, math issue or warning
    ComputeConfidence --> ReadyClean: All checks passed
    ErrorFallback --> NeedsReview

    NeedsReview --> [*]
    ReadyClean --> [*]
```

---

## 5. Database ER Diagram (`backend/database.py`)

```mermaid
erDiagram
    INVOICES ||--o{ RECONCILIATION_RESULTS : "checked_in"

    INVOICES {
        int id PK
        text source_filename "Original uploaded filename"
        text file_type "pdf, png, jpg, jpeg"
        text extraction_method "pymupdf, tesseract, hybrid"
        text invoice_number "Nullable"
        text invoice_date "ISO YYYY-MM-DD, nullable"
        text supplier_name "Nullable"
        text currency "PKR, USD, EUR, GBP"
        real total_amount "Nullable"
        real tax_amount "Nullable"
        text payment_information "JSON object"
        text confidence "JSON object (0.0 to 1.0)"
        int needs_review "0 or 1"
        text warnings "JSON string array"
        text category "Auto-assigned expense category"
        text created_at "UTC timestamp"
    }

    TRANSACTIONS {
        int id PK
        text transaction_id UK "Unique bank transaction ID"
        text transaction_date "ISO YYYY-MM-DD"
        text description "Bank narrative"
        real amount "Positive numeric amount"
        text type "debit or credit"
        text category "5 expense categories or Income"
        text created_at "UTC timestamp"
    }

    RECONCILIATION_RESULTS {
        int id PK
        int invoice_id FK "Nullable (for duplicate bank tx)"
        text invoice_number "Nullable"
        text source_filename "Nullable"
        text transaction_id "Nullable (for unmatched invoice)"
        text status "matched, amount_mismatch, missing_transaction, duplicate_record, unmatched_invoice"
        text message "Neutral manual-review message"
        int needs_manual_review "0 or 1"
        real amount_difference "Nullable"
        text created_at "UTC timestamp"
    }
```

---

## 6. Core Module Class / Data Diagram

```mermaid
classDiagram
    class DocumentReadResult {
        +str source_filename
        +str file_type
        +str extraction_method
        +str text
        +float ocr_confidence
        +list~str~ warnings
        +int page_count
    }

    class ParsedInvoice {
        +dict fields
        +float subtotal
        +bool supplier_from_label
        +str total_label_matched
    }

    class OCRReader {
        +read_invoice(file_path) DocumentReadResult
        +read_invoice_bytes(content, filename) DocumentReadResult
    }

    class OCRParser {
        +parse_invoice_with_meta(text) ParsedInvoice
        +parse_invoice_fields(text) dict
        +parse_amount(raw) float
        +parse_date(raw) str
        +detect_currency(text) str
    }

    class OCRExtractor {
        +extract_invoice(file_path) dict
        +extract_invoice_bytes(content, filename) dict
    }

    class BackendOCRAdapter {
        +extract_invoice_safe(file_path, original_filename) dict
    }

    class Categorizer {
        +categorize_transaction(description, tx_type) str
    }

    class Matcher {
        +reconcile_records(invoices, transactions) list~dict~
    }

    OCRReader ..> DocumentReadResult : returns
    OCRParser ..> ParsedInvoice : returns
    OCRExtractor --> OCRReader : calls
    OCRExtractor --> OCRParser : calls
    BackendOCRAdapter --> OCRExtractor : wraps safely
```

---

## 7. Reconciliation Matching Algorithm Design

The matcher (`backend/matcher.py`) evaluates records in four ordered steps:

1. **Duplicate invoice detection:** Tracks `(UPPER(invoice_number), ROUND(total_amount, 2))`. Repeats are flagged as `duplicate_record`.
2. **Primary match (payment reference):** If `payment_information.reference` matches a debit `transaction_id`, pair them immediately.
3. **Fallback match (similarity + tolerance):** Otherwise, score unused debit transactions using normalized supplier/description token overlap (`>= 0.5`), date window (`<= 5 days`), and amount tolerance (`0.01`).
   - Exact match within tolerance: `matched` (`needs_manual_review = false`).
   - Matched pair with amount difference: `amount_mismatch` (`needs_manual_review = true`).
   - No candidate and `payment_status == "pending"`: `missing_transaction`.
   - No candidate otherwise: `unmatched_invoice`.
4. **Duplicate bank transaction detection:** Tracks `(transaction_date, sorted_tokens(description), ROUND(amount, 2))` across debit rows. Repeats are flagged as `duplicate_record` (with `invoice_id = null`).

---

## 8. Key Design Decisions

| Decision | Rationale |
| --- | --- |
| **Hybrid OCR (PyMuPDF + Tesseract)** | Digital PDFs yield exact embedded text instantly; images and scanned PDFs still work via Pillow preprocessing and Tesseract OCR fallback. |
| **Line-anchored regex parser** | Prevents `Subtotal:` from ever being misread as `Total:`, while handling both single-line OCR output and multi-line PDF extraction. |
| **Graceful contract responses** | `extract_invoice()` never crashes on invalid/noisy inputs; returns nullable fields, `needs_review: true`, and clear `warnings` for human editing. |
| **SQLite + Pydantic** | Zero external DB server needed for local prototype setup while strictly enforcing JSON contracts. |
| **Whole-word keyword fallback for ML** | Keeps categorization accurate (25/25) even on Python versions without `scikit-learn` wheels, and prevents substring errors like matching `desk` inside `CloudDesk`. |
| **Offline-safe frontend API client** | Connects live to FastAPI when running, and falls back to mock data when `USE_MOCK: true` or the backend is offline (useful for static preview deployments such as Vercel). |
| **Neutral decision-support language** | Automated discrepancy flags are always framed as items needing manual review, never as proof of fraud. |

---

## 9. Deployment Layout

- **Frontend (Static Hosting / Vercel):** Deploy `frontend/` as a static site. Update the placeholder URL in `README.md` and configure `CONFIG.BASE_URL` in `frontend/js/api.js` if pointing to a hosted FastAPI backend.
- **Backend + OCR (Python Host):** Deploy `backend/` and `ocr/` together on a host that supports Python and the `tesseract-ocr` system package (for example, Docker, Render, or Railway).
- **Local Development:** Run FastAPI on `http://127.0.0.1:8000` and serve `frontend/` on `http://localhost:5500`.

---

## 10. Verification Summary

| Suite | Scope | Result |
| --- | --- | --- |
| `tests/ocr/test_ocr.py` | 11 PDFs, 7 images, hybrid scanned PDF, byte parity, parser normalizers, arithmetic checks, error guards | **24 / 24 passed** (162/162 exact fields) |
| `tests/backend/test_backend.py` | Categorizer accuracy, `CloudDesk` regression, credit income rule, matcher statuses, SQLite init | **5 / 5 passed** (25/25 categorized) |
| JavaScript syntax | `node --check frontend/js/api.js` and `frontend/js/app.js` | **Passed** |
| End-to-end API smoke test | Upload (filename preserved), PUT edit, DELETE discard, CSV import, PATCH category, reconcile, summary | **6 / 6 passed** |
