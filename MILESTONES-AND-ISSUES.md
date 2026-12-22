# Milestones & Issues Backlog

Use these milestones, labels, and starter issues to track all work on the GitHub board (`Backlog` → `In Progress` → `In Review` → `Done`).

---

## Milestones (4-Day Plan)

1. **`Day 1 - Planning & Setup`** — Structure, confirmed contract, sample data, dashboard skeleton, DB schema.
2. **`Day 2 - Core Modules`** — Working basic OCR, core UI pages, baseline ML categorization & backend APIs.
3. **`Day 3 - System Integration`** — Connected end-to-end flow: upload → OCR → DB → match → alerts UI.
4. **`Day 4 - Testing & Presentation`** — Tested prototype, bug fixes, accuracy summary, docs & slides.

---

## Labels

| Label | Purpose |
| --- | --- |
| `module:ocr` | OCR / invoice extraction (Aimen) |
| `module:backend` | API, DB, matching, discrepancy detection (Hassan) |
| `module:ml` | Transaction categorization / ML (Hassan) |
| `module:frontend` | UI, dashboard, pages, alerts (Mujeeb) |
| `module:docs` | Docs, contract, presentation (All) |
| `priority:high` | Blocks integration or milestone deliverable |
| `blocked` | Waiting on teammate/decision |
| `bug` / `enhancement` | Standard GitHub labels |

---

## Starter Issue Checklist

### Day 1 — Planning & Setup
- [ ] **All (`module:docs`, `priority:high`):** Confirm FastAPI vs. Flask & finalize the Data Contract in `ROLE-GUIDES.md`.
- [ ] **Aimen (`module:ocr`, `priority:high`):** Collect/generate 5–10 synthetic sample invoices (PDF + JPG/PNG) in `data/sample_invoices/`.
- [ ] **Aimen (`module:ocr`):** Evaluate PyMuPDF vs. Tesseract on sample invoices and decide routing logic.
- [ ] **Hassan (`module:backend`, `priority:high`):** Set up backend skeleton, SQLite schema, and `data/sample_bank_statements/` synthetic CSV.
- [ ] **Mujeeb (`module:frontend`, `priority:high`):** Set up HTML/CSS/JS pages, navigation, and basic dashboard layout.

### Day 2 — Core Modules
- [ ] **Aimen (`module:ocr`, `priority:high`):** Implement basic OCR extraction (`invoice_number`, `invoice_date`, `supplier_name`, `total_amount`).
- [ ] **Aimen (`module:ocr`):** Add `tax_amount`, `payment_information`, `confidence`, `needs_review`, and `warnings` matching the contract.
- [ ] **Hassan (`module:ml`):** Build baseline transaction categorizer with Scikit-learn (5 proposal categories).
- [ ] **Hassan (`module:backend`):** Implement invoice upload, transaction upload, and list API endpoints.
- [ ] **Mujeeb (`module:frontend`):** Build invoice upload page & transactions table with sample records.

### Day 3 — System Integration
- [ ] **Aimen (`module:ocr`):** Test on varied/noisy invoice samples; handle missing/wrong fields gracefully.
- [ ] **Hassan (`module:backend`, `priority:high`):** Connect SQLite DB, integrate `ocr/` module, and implement matching + discrepancy detection.
- [ ] **Mujeeb (`module:frontend`, `priority:high`):** Connect frontend pages to live backend APIs; display extracted fields (editable!) & matching results.
- [ ] **Mujeeb (`module:frontend`):** Add discrepancy alert badges using **"Needs manual review"** wording.

### Day 4 — Testing & Presentation
- [ ] **Aimen (`module:ocr`):** Run accuracy check across all sample invoices; fix extraction edge cases and note limitations.
- [ ] **Hassan (`module:backend`):** Test categorization, matching tolerances, missing/duplicate detection, and fix API bugs.
- [ ] **Mujeeb (`module:frontend`):** Test all pages/flows, polish layout & tables, capture screenshots for slides.
- [ ] **All (`module:docs`):** Run full end-to-end demo check, finalize slides/documentation, practice presentation.

---

## Global Definition of Done (Every Issue)
- Matches `ROLE-GUIDES.md` Data Contract (if applicable).
- Tested locally with synthetic/sample data before opening PR.
- CI checks pass and 1 teammate approves the PR.
- No secrets, `.db` files, `.venv/`, or real personal/financial data committed.
