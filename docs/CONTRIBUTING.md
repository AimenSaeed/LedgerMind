# Contributing and GitHub Rules

These rules keep the LedgerMind team aligned, prevent merge conflicts, and maintain a clean, demo-ready `main` branch.

---

## 1. Daily Git Workflow (5 Steps)

1. **Pull the latest `main` before starting new work:**
   ```bash
   git checkout main
   git pull origin main
   ```
2. **Create a short-lived feature branch from `main`:**
   ```bash
   git checkout -b feat/ocr-pdf-extractor
   ```
3. **Make small, focused commits (stage only your files):**
   ```bash
   git status
   git add ocr/
   git commit -m "feat(ocr): extract invoice number and total using PyMuPDF"
   ```
4. **Push and open a Pull Request (PR) into `main`:**
   ```bash
   git push -u origin feat/ocr-pdf-extractor
   ```
   Complete the PR checklist and reference the linked issue (`Closes #...`).
5. **Pass CI, receive 1 teammate review, squash-merge, and delete the branch.**

---

## 2. Branch Naming Rules

- **`main`** is always working and demo-ready. Never push directly or force-push to `main`.
- **Format:** `<type>/<module>-<short-description>` (lowercase, hyphens only).

| Type | When to Use | Example |
| --- | --- | --- |
| `feat` | New functionality | `feat/backend-fastapi-ml` |
| `fix` | Bug fix | `fix/frontend-transactions-upload` |
| `refactor` | Cleanup without behavior change | `refactor/ocr-parser-helpers` |
| `docs` | Documentation or contract update | `docs/architecture-and-final-docs` |
| `test` | Tests or synthetic sample data | `test/ocr-sample-invoices` |
| `chore` | Setup, dependencies, CI config | `chore/ocr-setup` |

**Module names:** `ocr`, `backend`, `ml`, `frontend`, `data`, `docs`, `ci`.

---

## 3. Commit Message Format

Format: `<type>(<module>): <imperative summary>`

Examples:
- `feat(ocr): add PDF/image document reader with hybrid fallback`
- `feat(ocr): add invoice field parser and normalizer`
- `feat(backend): add FastAPI backend, SQLite DB, ML categorizer, and matching engine`
- `fix(frontend): wire bank CSV and manual transactions to FastAPI`
- `docs(architecture): add UML diagrams and finalize project docs`

Use present/imperative tense (`add`, `fix`, `update`), not past tense (`added`, `fixed`).

---

## 4. Pull Request and Review Pairing

- **1 approving review** is required before merging into `main` (avoid self-merging).
- **CI must pass** (`Syntax, Data & Safety Checks`: forbidden-file guard, `compileall`, JSON contract validation, and `pytest`).
- **Evidence required in PR description:**
  - `ocr/` PRs: sample extracted JSON (synthetic data only) or test summary
  - `backend/` PRs: sample request/response or test output
  - `frontend/` PRs: screenshot or short recording of UI behavior
- **Merge strategy:** **Squash and merge**, then delete the merged feature branch.

| Folder / PR Area | Primary Owner | Recommended Reviewer |
| --- | --- | --- |
| `ocr/` and `tests/ocr/` | Aimen Saeed | Hassan Ahmad (checks backend compatibility) |
| `backend/` and `tests/backend/` | Hassan Ahmad | Aimen Saeed or Mujeeb Ullah (depending on OCR vs. API impact) |
| `frontend/` | Mujeeb Ullah | Hassan Ahmad (checks API integration) |
| `data/` (shared samples) | Aimen Saeed | Hassan Ahmad and Mujeeb Ullah |
| `docs/ROLE-GUIDES.md` (contract) | All members | Both other teammates acknowledge |

---

## 5. Folder Ownership Rules

Stay inside your assigned folder (`ocr/`, `backend/`, `frontend/`). Open an issue or notify the folder owner before editing another teammate's module. For shared test suites, keep module tests inside `tests/ocr/` and `tests/backend/`.

---

## 6. Data Safety, Security and Ethics Rules

1. **Synthetic or public data only:** never commit real invoices, bank statements, personal contact info, account numbers, or IDs.
2. **No secrets or runtime artifacts:** never commit `.env`, API keys, `.venv/`, `*.db`, `*.sqlite*`, or temporary upload files (CI automatically blocks forbidden files).
3. **Human-in-the-loop wording:** every flagged discrepancy in code, API messages, docs, and UI must be framed as **"possible discrepancy / needs manual review"**, never as **"fraud"**.
4. **Preserve manual correction:** OCR extraction must expose `confidence`, `needs_review`, and `warnings` so users can review and fix extracted values.

---

## 7. Resolving Merge Conflicts

```bash
git checkout main
git pull origin main
git checkout <your-branch>
git merge main
# Resolve conflict markers carefully, re-run pytest, then:
git add <resolved-files>
git commit -m "chore: merge main into <your-branch>"
git push
```

Never delete a teammate's code blindly when resolving a conflict. Check with them first if unsure.
