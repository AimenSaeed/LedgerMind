"""Invoice OCR extractor matching the LedgerMind Shared Data Contract (ROLE-GUIDES.md).

Wires together:
- `ocr.reader`  -> digital PDF (PyMuPDF), image (Tesseract), or scanned PDF (hybrid)
- `ocr.parser`  -> strict field extraction & normalization (handles same- & split-line)
- Validator     -> real confidence scores, subtotal/tax/total sanity checks, warnings

Public API (compatible with FastAPI backend in `backend/ocr_adapter.py`):
- `extract_invoice(file_path)` -> dict
- `extract_invoice_bytes(content, filename)` -> dict
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ocr.parser import ParsedInvoice, parse_invoice_with_meta
from ocr.reader import (
    LOW_OCR_CONFIDENCE_THRESHOLD,
    SUPPORTED_EXTENSIONS,
    DocumentReadResult,
    read_invoice,
    read_invoice_bytes,
)

KEY_REQUIRED_FIELDS = ("invoice_number", "invoice_date", "supplier_name", "total_amount")
AMOUNT_TOLERANCE = 0.05


def _infer_file_type(filename: str) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext in {"pdf", "png", "jpg", "jpeg"}:
        return ext
    return "pdf"


def _empty_fields() -> dict[str, Any]:
    return {
        "invoice_number": None,
        "invoice_date": None,
        "supplier_name": None,
        "currency": None,
        "total_amount": None,
        "tax_amount": None,
        "payment_information": {
            "method": None,
            "status": None,
            "reference": None,
        },
    }


def _zero_confidence() -> dict[str, float]:
    return {
        "invoice_number": 0.0,
        "invoice_date": 0.0,
        "supplier_name": 0.0,
        "total_amount": 0.0,
        "tax_amount": 0.0,
        "payment_information": 0.0,
        "overall": 0.0,
    }


def _build_error_response(filename: str, message: str) -> dict[str, Any]:
    file_type = _infer_file_type(filename)
    return {
        "source_filename": Path(filename).name,
        "file_type": file_type,
        "extraction_method": "pymupdf" if file_type == "pdf" else "tesseract",
        **_empty_fields(),
        "confidence": _zero_confidence(),
        "needs_review": True,
        "warnings": [message],
    }


def _validate_amounts(parsed: ParsedInvoice, warnings: list[str]) -> bool:
    """Check internal arithmetic consistency; returns True if an inconsistency is found."""
    fields = parsed.fields
    total = fields.get("total_amount")
    tax = fields.get("tax_amount")
    subtotal = parsed.subtotal
    has_issue = False

    if total is not None and total < 0:
        warnings.append(f"Extracted total_amount ({total}) is negative; please verify.")
        has_issue = True

    if tax is not None and tax < 0:
        warnings.append(f"Extracted tax_amount ({tax}) is negative; please verify.")
        has_issue = True

    if total is not None and tax is not None and tax > total:
        warnings.append(
            f"Extracted tax_amount ({tax:.2f}) exceeds total_amount ({total:.2f}); please verify."
        )
        has_issue = True

    if subtotal is not None and total is not None:
        expected_total = subtotal + (tax or 0.0)
        if abs(expected_total - total) > AMOUNT_TOLERANCE:
            warnings.append(
                f"Subtotal ({subtotal:.2f}) + tax ({(tax or 0.0):.2f}) does not equal "
                f"total ({total:.2f}); please verify."
            )
            has_issue = True

    return has_issue


def _compute_confidence(
    read_result: DocumentReadResult,
    parsed: ParsedInvoice,
    amount_issue: bool,
) -> dict[str, float]:
    """Compute honest per-field and overall confidence scores in [0.0, 1.0]."""
    fields = parsed.fields
    if read_result.extraction_method == "pymupdf":
        base = 0.96
    else:
        raw_conf = read_result.ocr_confidence if read_result.ocr_confidence is not None else 0.75
        base = max(0.0, min(0.95, raw_conf))

    def _clamp(value: float) -> float:
        return round(max(0.0, min(1.0, value)), 2)

    pay = fields["payment_information"]
    present_pay_parts = sum(1 for v in pay.values() if v)
    pay_score = (base * (0.65 + 0.1 * present_pay_parts)) if present_pay_parts else 0.0

    supplier_score = (
        base if parsed.supplier_from_label else base * 0.78
    ) if fields["supplier_name"] else 0.0

    total_score = (
        (base * 0.65 if amount_issue else base)
        if fields["total_amount"] is not None
        else 0.0
    )

    scores: dict[str, float] = {
        "invoice_number": _clamp(base if fields["invoice_number"] else 0.0),
        "invoice_date": _clamp(base if fields["invoice_date"] else 0.0),
        "supplier_name": _clamp(supplier_score),
        "total_amount": _clamp(total_score),
        "tax_amount": _clamp(base * 0.96 if fields["tax_amount"] is not None else 0.0),
        "payment_information": _clamp(pay_score),
    }

    # Weight overall confidence toward core invoice fields (missing optional tax shouldn't tank a clean invoice)
    weighted = (
        scores["invoice_number"] * 0.22
        + scores["invoice_date"] * 0.20
        + scores["supplier_name"] * 0.20
        + scores["total_amount"] * 0.24
        + scores["tax_amount"] * 0.07
        + scores["payment_information"] * 0.07
    )
    scores["overall"] = _clamp(weighted)
    return scores


def _build_contract_output(read_result: DocumentReadResult) -> dict[str, Any]:
    warnings = list(read_result.warnings)

    if not read_result.text.strip():
        if not warnings:
            warnings.append("No readable text extracted from document.")
        return {
            "source_filename": read_result.source_filename,
            "file_type": read_result.file_type,
            "extraction_method": read_result.extraction_method,
            **_empty_fields(),
            "confidence": _zero_confidence(),
            "needs_review": True,
            "warnings": warnings,
        }

    parsed = parse_invoice_with_meta(read_result.text)
    fields = parsed.fields

    for key in KEY_REQUIRED_FIELDS:
        if fields.get(key) is None:
            warnings.append(f"Could not extract required field '{key}'; please enter manually.")

    amount_issue = _validate_amounts(parsed, warnings)
    confidence = _compute_confidence(read_result, parsed, amount_issue)

    key_missing = any(fields.get(k) is None for k in KEY_REQUIRED_FIELDS)
    low_conf = confidence["overall"] < LOW_OCR_CONFIDENCE_THRESHOLD
    needs_review = bool(key_missing or low_conf or amount_issue or warnings)

    return {
        "source_filename": read_result.source_filename,
        "file_type": read_result.file_type,
        "extraction_method": read_result.extraction_method,
        **fields,
        "confidence": confidence,
        "needs_review": needs_review,
        "warnings": warnings,
    }


def extract_invoice_bytes(content: bytes, filename: str) -> dict[str, Any]:
    """Extract structured invoice fields from raw bytes (ideal for FastAPI UploadFile).

    Always returns a contract-compliant dict and never raises on bad input.
    """
    try:
        read_result = read_invoice_bytes(content, filename)
    except Exception as exc:
        return _build_error_response(filename, f"Could not read invoice '{Path(filename).name}': {exc}")
    return _build_contract_output(read_result)


def extract_invoice(file_path: str | Path) -> dict[str, Any]:
    """Extract structured invoice fields from a file path matching ROLE-GUIDES.md.

    Always returns a contract-compliant dict and never raises on bad input.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        return _build_error_response(path.name, f"File not found: {path.name}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        return _build_error_response(
            path.name,
            f"Unsupported file type '{ext or '(none)'}'. Supported: {allowed}.",
        )

    try:
        read_result = read_invoice(path)
    except Exception as exc:
        return _build_error_response(path.name, f"Could not read invoice '{path.name}': {exc}")
    return _build_contract_output(read_result)
