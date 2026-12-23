"""Quick environment check for the LedgerMind OCR module.

Run with:
    python ocr/check_env.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

WINDOWS_TESSERACT_CANDIDATES = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)


def find_tesseract() -> str | None:
    """Return the path to the Tesseract binary if installed, else None."""
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    for candidate in WINDOWS_TESSERACT_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    ok = True

    try:
        import pymupdf

        print(f"PyMuPDF: {pymupdf.__version__} (OK)")
    except Exception as exc:
        print(f"PyMuPDF: MISSING ({exc})")
        ok = False

    try:
        import PIL

        print(f"Pillow: {PIL.__version__} (OK)")
    except Exception as exc:
        print(f"Pillow: MISSING ({exc})")
        ok = False

    try:
        import pytesseract

        print(f"pytesseract: {pytesseract.__version__} (OK)")
        tess_path = find_tesseract()
        if tess_path:
            pytesseract.pytesseract.tesseract_cmd = tess_path
            version = pytesseract.get_tesseract_version()
            print(f"Tesseract binary: {tess_path} (v{version}, OK)")
        else:
            print("Tesseract binary: NOT FOUND (install UB-Mannheim.TesseractOCR or add to PATH)")
            ok = False
    except Exception as exc:
        print(f"pytesseract / Tesseract: ERROR ({exc})")
        ok = False

    if ok:
        print("\nOCR environment is READY.")
        return 0
    print("\nOCR environment is INCOMPLETE — fix the items above.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
