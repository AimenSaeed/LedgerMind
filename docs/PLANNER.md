# 4-Day Working Planner

Tracks the completed and remaining execution checkpoints for LedgerMind across the three roles.

---

## Day 1: Planning and Project Setup (Completed)
**Goal:** Repository setup, locked data contract, synthetic test data, and module skeletons.

| Owner | Planned Work | Status / Outcome |
| --- | --- | --- |
| **All** | Confirm backend framework & data contract | Done: FastAPI selected, contract documented in `docs/ROLE-GUIDES.md` |
| **Aimen (OCR)** | Sample dataset + OCR tool check | Done: PR #1 (`ocr/check_env.py`) and PR #2 (18 invoices + 25 bank CSV rows + ground truth) |
| **Hassan (Backend/ML)** | Backend skeleton, DB & API design | Done: PR #3 (FastAPI + SQLite + schemas + matcher + categorizer) |
| **Mujeeb (Frontend)** | Base dashboard layout & pages | Done: responsive multi-view layout and navigation |

---

## Day 2: Core Modules Development (Completed)
**Goal:** Build each module independently against synthetic data.

| Owner | Planned Work | Status / Outcome |
| --- | --- | --- |
| **Aimen (OCR)** | Document reader + field parser | Done: PR #4 (`ocr/reader.py`) and PR #5 (`ocr/parser.py`, 162/162 exact field matches) |
| **Hassan (Backend/ML)** | Categorizer, matching & REST APIs | Done: Scikit-learn + keyword fallback, tolerance matcher, all core endpoints |
| **Mujeeb (Frontend)** | Upload, transactions & reports views | Done: full UI flows including CSV import/export and review form |

---

## Day 3: System Integration (Completed)
**Goal:** Connect Frontend, Backend, OCR, and SQLite into one working workflow.

| Owner | Planned Work | Status / Outcome |
| --- | --- | --- |
| **Aimen (OCR)** | Extractor pipeline + automated tests | Done: PR #6 (`ocr/extractor.py`, `tests/ocr/test_ocr.py`, 24/24 passing) |
| **Hassan & Mujeeb** | Frontend-to-backend integration | Done: PR #7 (`feat/frontend-integration`) |
| **Aimen (QA / Integration)** | End-to-end audit & critical fixes | Done: `fix/frontend-transactions-upload` and `fix/backend-frontend-bugs` |

**Verified Handoff Check:** Digital PDF, partial PNG (`needs_review: true` + warnings), bank CSV (25 rows), edit/save, discard, category override, and reconciliation all verified cleanly.

---

## Day 4: Testing, Documentation and Presentation (Final Phase)
**Goal:** Polish documentation, deploy preview link, run live rehearsal, and present.

| Owner | Focus | Deliverable |
| --- | --- | --- |
| **Aimen (OCR)** | Final docs, architecture UML, accuracy summary | `docs/` consolidated, 18/18 OCR benchmark documented |
| **Hassan (Backend/ML)** | Review & merge open fix/docs PRs, verify API demo | Clean `main` branch and live backend ready for presentation |
| **Mujeeb (Frontend)** | Browser click-through, screenshots, optional Vercel deploy | Live preview URL added to `README.md` + presentation visuals |
| **All** | Full dry-run demo & Q&A prep | Live demo covering clean PDF, partial scan, CSV import, matching & alerts |

**Feature Freeze Rule:** Only bug fixes, documentation updates, and deployment config changes are merged during final rehearsal.

---

## Daily Sync Questions
1. What did I finish or merge since the last check-in?
2. What am I working on next (linked issue/branch)?
3. Am I blocked on another module or contract change?
