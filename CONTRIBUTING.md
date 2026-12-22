# Contributing & GitHub Rules

These rules keep our 3-person, 4-day prototype fast, clean, and free of merge conflicts.

---

## 1. Daily Workflow (5 Steps)

1. **Pull latest `main`:**
   ```bash
   git checkout main
   git pull origin main
   ```
2. **Create a focused feature branch:**
   ```bash
   git checkout -b feat/ocr-pdf-extractor
   ```
3. **Commit small, clear changes (only your files):**
   ```bash
   git status
   git add ocr/
   git commit -m "feat(ocr): extract invoice number and total using PyMuPDF"
   ```
4. **Push & open a Pull Request (PR) into `main`:**
   ```bash
   git push -u origin feat/ocr-pdf-extractor
   ```
   Fill out the PR template and link the matching issue (`Closes #...`).
5. **Pass CI, get 1 review, squash-merge, and delete the branch.**

---

## 2. Branch Rules & Naming

- **`main` is always working and demo-ready.** Never push directly or force-push to `main`.
- **Format:** `<type>/<module>-<short-description>` (lowercase, hyphens only).

| Type | Use For | Example |
| --- | --- | --- |
| `feat` | New feature | `feat/backend-matching-api` |
| `fix` | Bug fix | `fix/ocr-date-parsing` |
| `refactor` | Cleanup (no behavior change) | `refactor/frontend-table` |
| `docs` | Documentation / contract change | `docs/update-contract` |
| `test` | Tests or synthetic sample data | `test/ocr-sample-invoices` |
| `chore` | Dependencies, config, setup | `chore/add-requirements` |

**Module names:** `ocr`, `backend`, `ml`, `frontend`, `data`, `docs`, `ci`.

---

## 3. Commit Message Format

`<type>(<module>): <imperative summary>`

- `feat(ocr): parse tax amount and payment reference from PDF`
- `feat(ml): train baseline transaction categorizer with scikit-learn`
- `feat(frontend): add invoice upload form and preview panel`
- `fix(backend): handle null tax_amount during matching`

Use present/imperative tense (`add`, `fix`, `update`), not past tense (`added`, `fixed`).

---

## 4. Pull Request & Review Rules

- **1 approving review** required before merging (don't self-merge).
- **CI must be green** (syntax check, forbidden-file check, JSON contract check, `pytest` when tests exist).
- **Attach evidence:**
  - Frontend PRs: screenshot or short GIF
  - OCR PRs: sample extracted JSON (synthetic data only)
  - Backend PRs: sample request/response snippet
- **Merge strategy:** **Squash and merge**, then delete the feature branch.
- **Recommended review pairing:**
  - `ocr/` PRs → Hassan reviews (confirms backend compatibility)
  - `backend/` PRs → Mujeeb or Aimen reviews (depending on API vs. OCR impact)
  - `frontend/` PRs → Hassan reviews (confirms API integration)
  - Data contract updates → both teammates acknowledge

---

## 5. Folder Ownership

- **`ocr/`** — Aimen Saeed
- **`backend/`** — Hassan Ahmad
- **`frontend/`** — Mujeeb Ullah
- **`data/` & `tests/`** — Shared (use `tests/ocr/`, `tests/backend/`, etc.)

Ask before editing another teammate's folder.

---

## 6. Data Safety & Ethics Rules

1. **Synthetic or public data ONLY** — never commit real invoices, bank statements, personal info, or account numbers.
2. **Never commit secrets or runtime artifacts** — `.env`, API keys, `.venv/`, `*.db`, `*.sqlite*`, or uploaded files (CI blocks these).
3. **No "fraud" labeling** — always describe flagged discrepancies as **"possible discrepancy / needs manual review"**.
4. **Support human correction** — keep `confidence`, `needs_review`, and `warnings` intact so users can review/fix OCR fields.

---

## 7. Resolving Merge Conflicts

```bash
git checkout main && git pull origin main
git checkout <your-branch>
git merge main
# Resolve conflicts carefully, re-test, then:
git add <resolved-files>
git commit -m "chore: merge main into <your-branch>"
git push
```
If unsure about a conflict in someone else's code, ask them before deleting lines.
