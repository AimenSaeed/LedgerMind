"""Rule-based invoice field parser and normalizer for LedgerMind OCR.

Handles both:
- Same-line OCR text (typical of Tesseract):  "Total Amount: PKR 11,200.00"
- Split-line PDF text (typical of PyMuPDF):   "Total Amount:\\nPKR 15,750.00"

Strictly anchors total labels so "Subtotal:" can never be misread as "Total:".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

DATE_FORMATS = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%b %d %Y",
    "%B %d %Y",
)

DATE_TOKEN_PATTERN = (
    r"\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}"
    r"|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}"
    r"|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}"
)

MONEY_VALUE_PATTERN = (
    r"(?:PKR|Rs\.?|USD|EUR|GBP|[\$\u20ac\u00a3])?\s*"
    r"([0-9]{1,3}(?:,[0-9]{3})*(?:\.\d{1,2})?|[0-9]+(?:\.\d{1,2})?)"
)

HEADER_SKIP_WORDS = {"INVOICE", "TAX INVOICE", "RECEIPT", "BILL", "SALES RECEIPT"}


@dataclass
class ParsedInvoice:
    """Contract fields plus internal metadata used by the validator in extractor.py."""

    fields: dict[str, Any]
    subtotal: float | None = None
    supplier_from_label: bool = False
    total_label_matched: str | None = None


def _normalize_lines(text: str) -> list[str]:
    return [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n") if line.strip()]


def parse_amount(raw: str | None) -> float | None:
    """Convert a formatted money string (e.g. 'PKR 15,750.00' or 'Rs. 900') to a float."""
    if not raw:
        return None
    stripped = re.sub(
        r"\b(?:PKR|USD|EUR|GBP)\b|\bRs\.?(?=\s|\d|$)|[\$\u20ac\u00a3]",
        "",
        raw,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"[^0-9.]", "", stripped.replace(",", "")).strip(".")
    if not cleaned or cleaned.count(".") > 1:
        return None
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return None


def parse_date(raw: str | None) -> str | None:
    """Normalize common invoice date strings to ISO YYYY-MM-DD."""
    if not raw:
        return None
    candidate = re.sub(r"\s+", " ", raw.strip())
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(candidate, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def detect_currency(text: str) -> str | None:
    """Detect the primary invoice currency code from text, or None if absent."""
    checks = (
        (r"\bPKR\b|\bRs\.?\b", "PKR"),
        (r"\bUSD\b|\$", "USD"),
        (r"\bEUR\b|\u20ac", "EUR"),
        (r"\bGBP\b|\u00a3", "GBP"),
    )
    for pattern, code in checks:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return code
    return None


def _match_label_line(
    lines: list[str],
    label_pattern: str,
    value_pattern: str = r"(.+)",
) -> tuple[str | None, str | None]:
    """Find a value matching `label_pattern` on the same line or the next line.

    Returns `(matched_value, matched_label)` or `(None, None)`.
    """
    same_line_re = re.compile(
        rf"^(?P<label>{label_pattern})\s*(?:[:\-]\s*|\s+)(?P<val>{value_pattern})\s*$",
        flags=re.IGNORECASE,
    )
    label_only_re = re.compile(
        rf"^(?P<label>{label_pattern})\s*[:\-]?\s*$",
        flags=re.IGNORECASE,
    )
    value_re = re.compile(rf"^\s*(?P<val>{value_pattern})\s*$", flags=re.IGNORECASE)

    for idx, line in enumerate(lines):
        same = same_line_re.match(line)
        if same:
            # Prefer the first capture group if value_pattern defines one
            val = same.group(same.lastindex) if same.lastindex and same.lastindex >= 2 else same.group("val")
            return val.strip(), same.group("label").strip()

        only = label_only_re.match(line)
        if only and idx + 1 < len(lines):
            nxt = value_re.match(lines[idx + 1])
            if nxt:
                val = nxt.group(nxt.lastindex) if nxt.lastindex and nxt.lastindex >= 1 else nxt.group("val")
                return val.strip(), only.group("label").strip()

    return None, None


def _extract_money_field(lines: list[str], label_patterns: tuple[str, ...]) -> tuple[float | None, str | None]:
    for label_pat in label_patterns:
        raw_val, matched_label = _match_label_line(lines, label_pat, MONEY_VALUE_PATTERN)
        if raw_val is not None:
            parsed = parse_amount(raw_val)
            if parsed is not None:
                return parsed, matched_label
    return None, None


def _extract_supplier(lines: list[str]) -> tuple[str | None, bool]:
    val, _ = _match_label_line(lines, r"(?:supplier|vendor|merchant|from)", r"(.+)")
    if val:
        return val[:120], True

    # Fallback: first non-generic header line
    for line in lines[:5]:
        cleaned = line.strip()
        if cleaned.upper() in HEADER_SKIP_WORDS:
            continue
        if len(cleaned) >= 3 and not re.search(r"^(invoice|bill|date|receipt)\b", cleaned, re.IGNORECASE):
            return cleaned[:120], False
    return None, False


def _extract_payment_info(lines: list[str]) -> dict[str, str | None]:
    method, _ = _match_label_line(lines, r"(?:payment\s*method|method|paid\s*via)", r"(.+)")
    raw_status, _ = _match_label_line(
        lines,
        r"(?:payment\s*status|status)",
        r"(Paid|Pending|Unpaid|Partial|Overdue)",
    )
    reference, _ = _match_label_line(
        lines,
        r"(?:payment\s*reference|payment\s*ref\.?|reference|ref\.?|txn(?:\s*id)?)",
        r"([A-Z0-9][A-Z0-9\-/]+)",
    )

    return {
        "method": method.strip() if method else None,
        "status": raw_status.title() if raw_status else None,
        "reference": reference.strip() if reference else None,
    }


def parse_invoice_with_meta(text: str) -> ParsedInvoice:
    """Parse raw invoice text into contract fields plus validation metadata."""
    lines = _normalize_lines(text)

    invoice_number, _ = _match_label_line(
        lines,
        r"(?:invoice\s*(?:number|no\.?|#)|bill\s*(?:number|no\.?|#)|receipt\s*(?:number|no\.?|#))",
        r"([A-Z0-9][A-Z0-9\-/]+)",
    )

    raw_date, _ = _match_label_line(
        lines,
        r"(?:invoice\s*date|bill\s*date|receipt\s*date|date)",
        rf"({DATE_TOKEN_PATTERN})",
    )
    invoice_date = parse_date(raw_date)

    supplier_name, supplier_from_label = _extract_supplier(lines)
    currency = detect_currency(text)

    # Strictly anchored total labels so "Subtotal:" can NEVER match "Total:"
    subtotal, _ = _extract_money_field(lines, (r"sub[\s\-]?total",))
    total_amount, total_label = _extract_money_field(
        lines,
        (
            r"grand\s*total",
            r"total\s*amount",
            r"amount\s*due",
            r"balance\s*due",
            r"net\s*total",
            r"total",
        ),
    )
    tax_amount, _ = _extract_money_field(
        lines,
        (
            r"tax\s*amount",
            r"sales\s*tax",
            r"gst",
            r"vat",
            r"tax",
        ),
    )

    payment_information = _extract_payment_info(lines)

    fields: dict[str, Any] = {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "supplier_name": supplier_name,
        "currency": currency,
        "total_amount": total_amount,
        "tax_amount": tax_amount,
        "payment_information": payment_information,
    }
    return ParsedInvoice(
        fields=fields,
        subtotal=subtotal,
        supplier_from_label=supplier_from_label,
        total_label_matched=total_label,
    )


def parse_invoice_fields(text: str) -> dict[str, Any]:
    """Parse raw invoice text into the Shared Data Contract field dict."""
    return parse_invoice_with_meta(text).fields
