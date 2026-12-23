"""Invoice OCR extractor matching the LedgerMind Shared Data Contract (ROLE-GUIDES.md).

Routes text-based PDFs to PyMuPDF and images/scanned files to Tesseract OCR.
Always returns a contract-compliant dict; missing/unreadable fields are returned
as None with warnings and needs_review=True (never raises on bad input).
"""

from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

WINDOWS_TESSERACT_CANDIDATES = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)

DATE_FORMATS = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def _find_tesseract() -> str | None:
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    for candidate in WINDOWS_TESSERACT_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    return None


def _detect_file_type(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    if ext in {"pdf", "png", "jpg", "jpeg"}:
        return ext
    return "pdf"


def _extract_text_pdf(path: Path) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        import pymupdf  # type: ignore[import-not-found]
    except Exception as exc:
        return "", [f"PyMuPDF not available: {exc}"]

    try:
        with pymupdf.open(str(path)) as doc:
            text = "\n".join(page.get_text("text") for page in doc).strip()
        return text, warnings
    except Exception as exc:
        return "", [f"Failed to read PDF with PyMuPDF: {exc}"]


def _extract_text_image(path: Path) -> tuple[str, list[str]]:
    warnings: list[str] = []
    try:
        import pytesseract  # type: ignore[import-not-found]
        from PIL import Image  # type: ignore[import-not-found]
    except Exception as exc:
        return "", [f"pytesseract or Pillow not available: {exc}"]

    tess_path = _find_tesseract()
    if not tess_path:
        return "", ["Tesseract OCR binary not found on this machine."]

    try:
        pytesseract.pytesseract.tesseract_cmd = tess_path
        with Image.open(path) as img:
            text = pytesseract.image_to_string(img).strip()
        return text, warnings
    except Exception as exc:
        return "", [f"Failed to run Tesseract OCR: {exc}"]


def _parse_amount(raw: str | None) -> float | None:
    if not raw:
        return None
    cleaned = re.sub(r"[^0-9.]", "", raw.replace(",", ""))
    try:
        return round(float(cleaned), 2) if cleaned else None
    except ValueError:
        return None


def _parse_date(raw: str | None) -> str | None:
    if not raw:
        return None
    candidate = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(candidate, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _search(pattern: str, text: str) -> str | None:
    match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else None


def _parse_fields(text: str) -> dict[str, Any]:
    invoice_number = _search(
        r"(?:invoice|bill|receipt)\s*(?:no\.?|number|#)?\s*[:\-]\s*([A-Z0-9][A-Z0-9\-/]+)",
        text,
    )
    raw_date = _search(
        r"(?:invoice\s*date|date)\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4}|[A-Za-z]+\s+\d{1,2},\s+\d{4})",
        text,
    )
    invoice_date = _parse_date(raw_date)
    supplier_name = _search(
        r"(?:supplier|vendor|from)\s*[:\-]\s*([^\n\r]+)",
        text,
    )
    if not supplier_name:
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if lines:
            supplier_name = lines[0][:80]

    currency = "USD" if re.search(r"\bUSD\b|\$", text) else "PKR"
    raw_total = _search(
        r"(?:grand\s*total|total\s*amount|total)\s*[:\-]?\s*(?:PKR|Rs\.?|USD|\$)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
        text,
    )
    raw_tax = _search(
        r"(?:tax\s*amount|vat|gst|tax)\s*[:\-]?\s*(?:PKR|Rs\.?|USD|\$)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
        text,
    )
    total_amount = _parse_amount(raw_total)
    tax_amount = _parse_amount(raw_tax)

    method = _search(r"(?:payment\s*method|method|paid\s*via)\s*[:\-]\s*([^\n\r]+)", text)
    status = _search(r"(?:payment\s*status|status)\s*[:\-]\s*(Paid|Pending|Unpaid|Partial)", text)
    reference = _search(r"(?:reference|ref\.?|txn(?:\s*id)?)\s*[:\-]\s*([A-Z0-9\-]+)", text)

    return {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "supplier_name": supplier_name,
        "currency": currency,
        "total_amount": total_amount,
        "tax_amount": tax_amount,
        "payment_information": {
            "method": method,
            "status": status.title() if status else None,
            "reference": reference,
        },
    }


def extract_invoice(file_path: str | Path) -> dict[str, Any]:
    """Extract structured invoice fields matching ROLE-GUIDES.md Data Contract."""
    path = Path(file_path)
    file_type = _detect_file_type(path)
    method = "pymupdf" if file_type == "pdf" else "tesseract"
    warnings: list[str] = []

    if not path.exists():
        warnings.append(f"File not found: {path.name}")
        text = ""
    elif file_type == "pdf":
        text, extract_warnings = _extract_text_pdf(path)
        warnings.extend(extract_warnings)
    else:
        text, extract_warnings = _extract_text_image(path)
        warnings.extend(extract_warnings)

    fields = _parse_fields(text) if text else {
        "invoice_number": None,
        "invoice_date": None,
        "supplier_name": None,
        "currency": "PKR",
        "total_amount": None,
        "tax_amount": None,
        "payment_information": {"method": None, "status": None, "reference": None},
    }

    if not text and not warnings:
        warnings.append("No readable text extracted from document.")

    base_score = 0.9 if method == "pymupdf" else 0.78
    confidence = {
        "invoice_number": base_score if fields["invoice_number"] else 0.0,
        "invoice_date": base_score if fields["invoice_date"] else 0.0,
        "supplier_name": (base_score - 0.05) if fields["supplier_name"] else 0.0,
        "total_amount": base_score if fields["total_amount"] is not None else 0.0,
        "tax_amount": (base_score - 0.05) if fields["tax_amount"] is not None else 0.0,
        "payment_information": (
            (base_score - 0.08)
            if any(fields["payment_information"].values())
            else 0.0
        ),
    }
    confidence["overall"] = round(sum(confidence.values()) / len(confidence), 2)

    key_missing = any(
        fields[k] is None for k in ("invoice_number", "invoice_date", "supplier_name", "total_amount")
    )
    needs_review = bool(key_missing or confidence["overall"] < 0.75 or warnings)

    return {
        "source_filename": path.name,
        "file_type": file_type,
        "extraction_method": method,
        **fields,
        "confidence": confidence,
        "needs_review": needs_review,
        "warnings": warnings,
    }
