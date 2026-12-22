# Project Scope, Risks & Ethics

This document keeps the 4-day LedgerMind prototype realistic, focused, and honest about its limitations.

---

## 1. In Scope (4-Day Prototype)

- Web dashboard for small business financial overview (income, expenses, summaries, simple charts).
- Invoice upload supporting **PDF** and **image** formats (`png`, `jpg`, `jpeg`).
- Automated OCR extraction for:
  - Invoice number
  - Invoice date
  - Supplier name
  - Total amount
  - Tax amount
  - Payment information
- Confidence flags + manual review/correction of extracted OCR values.
- Bank statement upload via **CSV** (synthetic/sample data).
- ML-based transaction categorization into 5 groups:
  `Food and supplies`, `Office expenses`, `Equipment`, `Transportation`, `Other expenses`.
- Rule/tolerance-based **invoice-to-bank transaction matching**.
- Basic **discrepancy detection**: incorrect amounts, missing transactions, duplicate records, unmatched invoices.
- Simple matching results and discrepancy reports for human review.

---

## 2. Out of Scope (Not Built in This Prototype)

- Direct live bank account / Open Banking API integration.
- Production authentication, multi-tenant roles, or cloud deployment infrastructure.
- Automated accounting ledger posting, tax filing, or payment execution.
- Guaranteed 100% OCR accuracy on heavily skewed, handwritten, or blurry photos.
- Automatic fraud accusations or automated punitive actions.
- Commercial-scale PostgreSQL migration, audit compliance, or SLA monitoring.

---

## 3. Target Users (From Proposal)

- **Primary:** Small business owners, retail shop owners, accountants & bookkeepers.
- **Secondary:** Freelancers, consultants, small digital marketing & software agencies.

---

## 4. Key Risks & Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Poor-quality scans or photos lower OCR accuracy | Wrong or missing invoice fields | Route text PDFs to PyMuPDF and images to Tesseract; expose `confidence`, `needs_review`, `warnings`; allow **manual user edits**. |
| Limited labelled training data for ML | Weak transaction categorization | Use clean synthetic labelled examples across the 5 categories; note accuracy honestly and allow fallback rules if needed. |
| Bank descriptions don't match invoice text verbatim | Missed or false unmatched alerts | Match with amount/date tolerance + normalized keyword/reference checks; route ambiguous cases to manual review. |
| Discrepancies have legitimate explanations | Misleading accusations | Label every flag as **"possible discrepancy / needs manual review"** — **never** as fraud. |
| Scope creep within 4 days | Broken demo on Day 4 | Stick strictly to Section 1; move nice-to-haves to a future backlog. |

---

## 5. Data Privacy & Integrity Commitment

- All sample invoices, CSV bank statements, screenshots, and tests in this repository use **synthetic or publicly available** data only.
- LedgerMind is a **decision-support tool** — a human user reviews and confirms all extracted values and flagged discrepancies before taking action.
