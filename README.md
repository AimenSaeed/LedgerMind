# LedgerMind

> **AI-Powered Financial Management and Invoice Analysis System**
> 3-person, 4-day prototype for automated invoice extraction (OCR), transaction categorization (ML), bank record matching, discrepancy detection, and dashboard reporting.

---

## Team & Ownership

| Member | Role | Folder | Branch Prefix |
| --- | --- | --- | --- |
| **Aimen Saeed** | Invoice Processing / OCR Developer | `ocr/` | `feat/ocr-*` |
| **Hassan Ahmad** | Backend & AI/ML Developer | `backend/` | `feat/backend-*` / `feat/ml-*` |
| **Mujeeb Ullah** | Frontend / UI Developer | `frontend/` | `feat/frontend-*` |

---

## Tech Stack

- **Language:** Python
- **OCR:** PyMuPDF (`fitz`) and/or Tesseract OCR
- **Backend:** FastAPI or Flask *(confirm on Day 1)*
- **Database:** SQLite (prototype)
- **Data & ML:** Pandas, NumPy, Scikit-learn
- **Frontend:** HTML, CSS, JavaScript (Bootstrap optional)
- **Charts:** Matplotlib or Plotly

---

## Repository Structure

```text
LedgerMind/
├── .github/                  # PR template, Issue templates & CI workflow
├── ocr/                      # Aimen: OCR extraction & validation
├── backend/                  # Hassan: API, SQLite DB, ML categorization, matching & discrepancies
├── frontend/                 # Mujeeb: Dashboard, upload UI, tables & alerts
├── data/
│   ├── sample_invoices/      # Synthetic / public PDFs & images ONLY
│   ├── sample_bank_statements/ # Synthetic CSV bank statements ONLY
│   └── expected_outputs/     # Sample OCR JSON matching the shared contract
├── tests/                    # Automated tests (pytest)
├── README.md                 # Project overview
├── CONTRIBUTING.md           # Team Git, branching, PR & safety rules
├── ROLE-GUIDES.md            # Role responsibilities & shared data contract
├── MILESTONES-AND-ISSUES.md  # Day 1–4 milestones, labels & issue checklist
├── SCOPE.md                  # In-scope, out-of-scope, risks & ethics rules
├── PLANNER.md                # 4-day schedule, syncs & integration handoffs
└── LedgerMind Project Proposal.docx
```

---

## Local Setup

```bash
git clone <repo-url>
cd LedgerMind
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install module dependencies once `requirements.txt` files are added.

---

## Core Documentation

- [CONTRIBUTING.md](CONTRIBUTING.md) — Git workflow, branching, commits, PR & review rules
- [ROLE-GUIDES.md](ROLE-GUIDES.md) — Detailed tasks per member + shared OCR/Backend/Frontend data contract
- [MILESTONES-AND-ISSUES.md](MILESTONES-AND-ISSUES.md) — Day 1–4 milestones, labels & starter issues
- [SCOPE.md](SCOPE.md) — Prototype boundaries, risks & data/ethics rules
- [PLANNER.md](PLANNER.md) — Day-by-day execution plan & handoff checkpoints
