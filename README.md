# LedgerMind

> **AI-Powered Financial Management and Invoice Analysis System**
> A collaborative prototype for automated invoice extraction (OCR), transaction categorization (ML and rule-based fallback), bank record matching, discrepancy detection, and financial dashboard reporting.

**Live Demo (Vercel):** `https://your-ledgermind-app.vercel.app` *(placeholder: replace with deployed Vercel URL)*
**Repository:** https://github.com/AimenSaeed/LedgerMind

---

## Team & Role Ownership

| Member | Role | Owned Folder(s) | Core Deliverables |
| --- | --- | --- | --- |
| **Aimen Saeed** | Invoice Processing / OCR Developer & Project Manager | `ocr/`, `data/`, `tests/ocr/` | Document reader (PyMuPDF, Tesseract, hybrid fallback), field parser, extractor API, 18 synthetic invoices, 25-row bank CSV, ground truth, 24 OCR tests |
| **Hassan Ahmad** | Backend & AI/ML Developer | `backend/`, `tests/backend/` | FastAPI server, SQLite database, transaction categorization, invoice-to-bank matching, discrepancy detection, API integration, 5 backend tests |
| **Mujeeb Ullah** | Frontend / UI Developer | `frontend/` | Dashboard UI, invoice upload & manual review form, transactions view, matching & alerts interface, reports & CSV export |

*(Frontend integration into FastAPI was completed jointly with Hassan Ahmad.)*

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Language** | Python 3.12+ (compatible with Python 3.15 using optional ML packages) |
| **OCR & Document Processing** | PyMuPDF (`pymupdf`), Tesseract OCR (`pytesseract`), Pillow |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2, `python-multipart` |
| **Database** | SQLite (`backend/ledgermind.db`, auto-initialized at startup) |
| **Categorization (ML)** | Scikit-learn (`TfidfVectorizer` + `LogisticRegression`) with whole-word keyword fallback |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Lucide icons |
| **Testing & CI** | Pytest (29 tests: 24 OCR + 5 backend), GitHub Actions |

---

## Project Structure

```text
LedgerMind/
├── .github/                  # PR template, issue templates, CI workflow
├── backend/                  # FastAPI app, SQLite DB, categorizer, matcher, OCR adapter
├── frontend/                 # Web dashboard (HTML, CSS, JS) wired to FastAPI
├── ocr/                      # Document reader, field parser, extractor API, env check
├── data/
│   ├── sample_invoices/      # 18 synthetic invoices (PDF, PNG, JPG, noisy scans)
│   ├── sample_bank_statements/ # 25-row synthetic bank statement CSV
│   ├── expected_outputs/     # Ground truth JSON & CSV labels
│   └── generate_sample_data.py # Reproducible dataset generator
├── tests/
│   ├── backend/              # Backend unit & accuracy tests
│   └── ocr/                  # OCR contract, accuracy & edge-case tests
├── docs/
│   ├── DESIGN-AND-ARCHITECTURE.md # System design, ER, sequence, class & state UML diagrams
│   ├── ROLE-GUIDES.md        # Role responsibilities & shared data contract
│   ├── CONTRIBUTING.md       # Git workflow, branching, commits & PR rules
│   ├── MILESTONES-AND-ISSUES.md # 4-day milestones, labels & issue tracker
│   ├── PLANNER.md            # Day-by-day execution schedule & handoffs
│   └── SCOPE.md              # In-scope, out-of-scope, risks & ethics
├── README.md                 # Project overview & quick start
└── LedgerMind Project Proposal.docx
```

---

## Quick Start (Local Development)

### 1. Clone & Set Up Virtual Environment
```bash
git clone https://github.com/AimenSaeed/LedgerMind.git
cd LedgerMind
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r ocr/requirements.txt
pip install -r backend/requirements.txt
```

Install the **Tesseract OCR system binary** (required for image and scanned-PDF extraction):
- **Windows:** `winget install --id UB-Mannheim.TesseractOCR --exact`
- **Ubuntu/Debian:** `sudo apt-get install -y tesseract-ocr`
- **macOS:** `brew install tesseract`

Verify OCR setup:
```bash
python ocr/check_env.py
```

### 3. Run the Backend API (Terminal 1)
```bash
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
- Health check: `http://127.0.0.1:8000/api/health`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

### 4. Run the Frontend (Terminal 2)
```bash
cd frontend
python -m http.server 5500
```
- Open the app: `http://localhost:5500`

### 5. Run Automated Tests
```bash
pytest -v
```
Current verified results: **29 passed, 0 failed** (OCR extraction: **18/18 invoices x 9 fields = 162/162 exact matches**; categorizer: **25/25 exact matches**).

---

## Documentation Index

- [Design and Architecture (UML Diagrams)](docs/DESIGN-AND-ARCHITECTURE.md)
- [Role Guides and Shared Data Contract](docs/ROLE-GUIDES.md)
- [Contributing and GitHub Rules](docs/CONTRIBUTING.md)
- [Milestones and Issues](docs/MILESTONES-AND-ISSUES.md)
- [4-Day Working Planner](docs/PLANNER.md)
- [Scope, Risks and Ethics](docs/SCOPE.md)

---

## Key Integrity Principles

1. **Synthetic or public data only:** never commit real financial documents, personal details, `.env`, `.venv/`, or SQLite `.db` files.
2. **Human-in-the-loop:** every flagged discrepancy is framed for **manual review**, never labeled as fraud.
3. **Editable OCR output:** low-confidence or missing fields trigger `needs_review: true` and `warnings` so users can verify and correct extracted values before reconciliation.
