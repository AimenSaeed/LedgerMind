# Milestones and Issues Tracker

Tracks all deliverables for the 4-day LedgerMind prototype across `ocr/`, `backend/`, `frontend/`, `data/`, and `docs/`.

---

## Milestones

1. **`Day 1 - Planning & Setup`**: Repository setup, shared data contract, synthetic dataset, backend skeleton, dashboard layout.
2. **`Day 2 - Core Modules`**: OCR reader & parser, FastAPI endpoints, SQLite schema, categorizer, frontend pages.
3. **`Day 3 - System Integration`**: Full OCR pipeline wired into FastAPI, frontend wired to live APIs, end-to-end reconciliation and review warnings.
4. **`Day 4 - Testing & Presentation`**: Bug fixes, automated test coverage, architecture docs, Vercel deployment link, final demo.

---

## Labels

| Label | Purpose |
| --- | --- |
| `module:ocr` | Invoice extraction and validation (Aimen) |
| `module:backend` | FastAPI endpoints, SQLite DB, matcher (Hassan) |
| `module:ml` | Transaction categorization (Hassan) |
| `module:frontend` | UI, dashboard, pages, alerts (Mujeeb) |
| `module:docs` | Documentation, contract, architecture, slides (All) |
| `priority:high` | Blocks integration or milestone deliverable |
| `blocked` | Waiting on teammate or external dependency |
| `bug` / `enhancement` | Standard GitHub labels |

---

## Completed Pull Requests and Issue Checklist

### Day 1: Planning and Setup
- [x] **All (`module:docs`):** Confirmed FastAPI backend and finalized Shared Data Contract in `docs/ROLE-GUIDES.md`.
- [x] **Aimen (`module:ocr`, PR #1 `chore/ocr-setup`):** Added `ocr/requirements.txt` and `ocr/check_env.py`; verified PyMuPDF, Pillow, pytesseract, and Tesseract binary.
- [x] **Aimen (`module:ocr`, PR #2 `test/ocr-sample-invoices`):** Generated 18 synthetic invoices, 25-row bank statement CSV, and ground truth labels.
- [x] **Hassan (`module:backend`, PR #3 `feat/backend-fastapi-ml`):** Created FastAPI backend, SQLite schema, categorizer, matcher, and backend pytest suite.

### Day 2: Core Modules
- [x] **Aimen (`module:ocr`, PR #4 `feat/ocr-reader`):** Built `ocr/reader.py` with digital PDF, image preprocessing, and scanned-PDF hybrid fallback.
- [x] **Aimen (`module:ocr`, PR #5 `feat/ocr-parser`):** Built `ocr/parser.py` fixing `Subtotal` vs. `Total` matching and normalizing dates, currencies, and amounts.
- [x] **Hassan (`module:backend` / `module:ml`):** Implemented baseline Scikit-learn categorizer with keyword fallback and matching/discrepancy engine.

### Day 3: System Integration
- [x] **Aimen (`module:ocr`, PR #6 `feat/ocr-extractor-and-tests`):** Wired full `ocr/extractor.py` pipeline with real confidence scores, arithmetic checks, byte support, and 24 OCR pytest tests.
- [x] **Mujeeb & Hassan (`module:frontend`, PR #7 `feat/frontend-integration`):** Integrated dashboard, upload, transactions, matching, alerts, and reports pages with FastAPI.
- [x] **Aimen (`module:frontend`, `fix/frontend-transactions-upload`):** Wired bank CSV and manual transaction uploads directly to `POST /api/transactions/upload`.

### Day 4: Testing, Polish and Presentation
- [x] **Aimen (`module:backend` / `module:frontend`, `fix/backend-frontend-bugs`):** Preserved original upload filenames, fixed `CloudDesk` substring categorization bug (25/25), added `DELETE /api/invoices/{id}` and `PATCH /api/transactions/{tx_key}/category`, fixed `saveInvoice()` edit persistence, displayed OCR warnings/confidence, connected live `/api/reconcile`, and added currency-aware formatting.
- [x] **All (`module:docs`, `docs/architecture-and-final-docs`):** Consolidated docs into `docs/`, updated all role docs, added UML design and architecture doc, and left Vercel deployment placeholder in `README.md`.
- [ ] **All (`module:docs`):** Deploy frontend (Vercel), replace placeholder link in `README.md`, record demo screenshots, and complete final presentation rehearsal.
- [ ] **Optional (`ci`):** Install `tesseract-ocr` apt package in GitHub Actions so image OCR tests also run on `ubuntu-latest`.

---

## Global Definition of Done

- Follows the Shared Data Contract in `docs/ROLE-GUIDES.md`.
- Passes `pytest` (29/29 locally) and GitHub Actions CI checks.
- Reviewed via Pull Request with zero forbidden files, secrets, or real financial data committed.
- All discrepancy messaging frames flags as **needs manual review**, never as **fraud**.
