# 4-Day Working Planner

A simple day-by-day execution plan aligned with the project proposal and module handoffs.

---

## Day 1 — Planning & Project Setup
**Goal:** Everyone unblocked, contract locked, skeletons running locally.

| Owner | Focus | Deliverable |
| --- | --- | --- |
| **All** | Kickoff sync (15 min) | Confirm FastAPI vs. Flask & sign off on Data Contract in `ROLE-GUIDES.md` |
| **Aimen (OCR)** | Sample data + tool check | 5–10 synthetic invoices in `data/sample_invoices/`; test PyMuPDF & Tesseract |
| **Hassan (Backend/ML)** | Backend skeleton | Project setup, initial SQLite schema, synthetic CSV in `data/sample_bank_statements/` |
| **Mujeeb (Frontend)** | UI skeleton | Base HTML/CSS/JS pages, navigation, and dashboard layout |

**End-of-Day Deliverable:** Basic folder structure, sample data, confirmed contract, and dashboard layout merged to `main`.

---

## Day 2 — Core Modules Development
**Goal:** Each module works independently on sample data.

| Owner | Focus | Deliverable |
| --- | --- | --- |
| **Aimen (OCR)** | Core extractor | Extract invoice number, date, supplier, total, tax & payment info → contract JSON |
| **Hassan (Backend/ML)** | Categorizer & APIs | Baseline ML categorizer, start matching logic, core REST endpoints |
| **Mujeeb (Frontend)** | Core pages | Invoice upload page, transactions table (with sample data), polished dashboard |

**End-of-Day Deliverable:** Initial frontend pages, basic OCR extraction, and initial backend APIs merged via PR.

---

## Day 3 — System Integration
**Goal:** End-to-end connected prototype working from browser to DB and back.

| Owner | Focus | Deliverable |
| --- | --- | --- |
| **Aimen (OCR)** | Edge cases & handoff | Test varied/noisy invoices, handle missing/wrong fields, support Hassan wiring `ocr/` |
| **Hassan (Backend/ML)** | Full backend wiring | Connect SQLite + `ocr/` + matching + discrepancy detection; return API responses |
| **Mujeeb (Frontend)** | API integration | Connect pages to live APIs, editable OCR fields, matching results & review alerts |

**Handoff Check (Midday Day 3):** Upload 1 sample PDF + 1 sample image + 1 CSV through the UI and confirm results render end-to-end.

**End-of-Day Deliverable:** Working integrated workflow merged to `main`.

---

## Day 4 — Testing & Final Presentation
**Goal:** Stable demo, honest evaluation metrics, clean slides & rehearsal.

| Owner | Focus | Deliverable |
| --- | --- | --- |
| **Aimen (OCR)** | Accuracy & fixes | Test across all sample invoices, fix extraction bugs, summarize accuracy/limitations |
| **Hassan (Backend/ML)** | End-to-end QA | Verify categorization, matching, duplicates & missing records; fix backend bugs |
| **Mujeeb (Frontend)** | UI QA & visuals | Test all pages, fix visual/navigation issues, capture presentation screenshots |
| **All** | Freeze, docs & demo | Full dry-run test, finalize slides/documentation, practice live demo |

**Feature Freeze:** Stop merging new features **before final demo rehearsal** — bug fixes and docs only after freeze.

---

## Daily Sync Rhythm (5 Minutes)
1. What did I merge / finish since last sync?
2. What am I working on today (linked issue)?
3. Am I blocked on another module or contract field?
