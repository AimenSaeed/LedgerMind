# Project Scope, Risks and Ethics

Defines realistic boundaries, target users, implementation risks, and responsible-AI commitments for the LedgerMind prototype.

---

## 1. In Scope (Implemented Prototype)

- Web dashboard showing total income, total expenses, net balance, invoice counts, monthly chart, and expense category breakdown.
- Invoice upload for **PDF**, **PNG**, **JPG**, and **JPEG** files.
- Automated OCR/document extraction for:
  - Invoice number
  - Invoice date (normalized to ISO `YYYY-MM-DD`)
  - Supplier name
  - Currency (`PKR`, `USD`, `EUR`, `GBP`)
  - Total amount
  - Tax amount
  - Payment information (`method`, `status`, `reference`)
- Hybrid routing: embedded PDF text via PyMuPDF, images via Pillow preprocessing + Tesseract OCR, and image-only PDFs via rendered-page Tesseract fallback.
- Arithmetic consistency validation (`subtotal + tax == total`, `tax <= total`, non-negative values).
- Per-field and overall confidence scores, `needs_review` flag, readable `warnings`, and **manual editing/discard** in the UI.
- Bank statement CSV upload (contract schema + legacy fallback) and manual transaction entry persisted in SQLite.
- Automatic transaction categorization into 5 expense groups (`Food and supplies`, `Office expenses`, `Equipment`, `Transportation`, `Other expenses`) plus `Income` for credits, with manual category override.
- Rule and tolerance-based invoice-to-bank matching and discrepancy detection: `matched`, `amount_mismatch`, `missing_transaction`, `unmatched_invoice`, and `duplicate_record`.
- Discrepancy alerts, reports view, CSV exports, and print support.

---

## 2. Out of Scope (Not Built in This Prototype)

- Direct live bank account or Open Banking API connections.
- User authentication, role-based access control, and multi-tenant production security.
- Automated tax filing, ledger posting, or payment execution.
- Guaranteed 100% OCR accuracy on heavily skewed, crumpled, handwritten, or shadowed real-world photos.
- Automated fraud accusation or automated financial blocking.
- Cloud-scale PostgreSQL migration, automated backups, or SLA monitoring.

---

## 3. Target Users

- **Primary:** Small business owners, retail shop owners, accountants, and bookkeepers.
- **Secondary:** Freelancers, consultants, and small digital marketing or software agencies.

---

## 4. Key Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Poor-quality scans or photos reduce OCR accuracy | Missing or wrong extracted fields | Route digital PDFs to PyMuPDF and images/scans to Tesseract with Pillow cleanup; surface `confidence`, `needs_review`, and `warnings`; require human review and editable fields. |
| Limited labelled data for ML categorization | Misclassified bank transactions | Pair Scikit-learn (`TfidfVectorizer` + `LogisticRegression`) with whole-word keyword fallback (`\bkeyword\s?\b`) and allow manual category overrides in the UI. |
| Bank descriptions differ from supplier names | False unmatched alerts | Match by payment reference first, then normalized token similarity with 5-day date tolerance and 0.01 amount tolerance. |
| Discrepancies have legitimate explanations | Misleading or unfair accusations | Every flag uses neutral wording: **"possible discrepancy / needs manual review"**, never **"fraud"**. |
| Python version wheel mismatch (`pandas`/`scikit-learn` on Python 3.15) | Setup failure on teammate laptops | Optional ML dependencies are guarded in `backend/requirements.txt`; keyword fallback keeps the server and tests functional across environments. |
| Synthetic benchmark bias | Real-world accuracy may be lower than 100% | Document transparently in evaluation slides that 100% OCR accuracy reflects the 18 synthetic test documents. |

---

## 5. Data Privacy and Responsible AI Commitment

- Every invoice, bank statement, ground-truth label, screenshot, and test in this repository uses **synthetic data only**.
- LedgerMind is strictly a **decision-support tool**: humans review, edit, and confirm all extracted values and flagged discrepancies before taking action.
