"""Automated tests for LedgerMind OCR package (`ocr/`).

Covers:
- Shared Data Contract keys, types, and value ranges (matches ROLE-GUIDES.md & backend schemas)
- All 11 synthetic PDF invoices (always run, including in CI)
- All 7 synthetic image invoices + scanned PDF hybrid fallback (run when Tesseract is installed)
- Parser normalization & arithmetic validation edge cases
- Graceful error handling (missing file, empty bytes, unsupported type, corrupt image)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf
import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ocr import extract_invoice, extract_invoice_bytes
from ocr.check_env import find_tesseract
from ocr.parser import detect_currency, parse_amount, parse_date, parse_invoice_with_meta

SAMPLE_DIR = ROOT / "data" / "sample_invoices"
GROUND_TRUTH_PATH = ROOT / "data" / "expected_outputs" / "invoices_ground_truth.json"
GROUND_TRUTH = json.loads(GROUND_TRUTH_PATH.read_text(encoding="utf-8"))

REQUIRED_CONTRACT_KEYS = {
    "source_filename",
    "file_type",
    "extraction_method",
    "invoice_number",
    "invoice_date",
    "supplier_name",
    "currency",
    "total_amount",
    "tax_amount",
    "payment_information",
    "confidence",
    "needs_review",
    "warnings",
}
REQUIRED_CONF_KEYS = {
    "invoice_number",
    "invoice_date",
    "supplier_name",
    "total_amount",
    "tax_amount",
    "payment_information",
    "overall",
}
PDF_ENTRIES = [item for item in GROUND_TRUTH if item["file_type"] == "pdf"]
IMG_ENTRIES = [item for item in GROUND_TRUTH if item["file_type"] != "pdf"]
HAS_TESSERACT = find_tesseract() is not None


def _assert_contract(result: dict) -> None:
    assert set(result.keys()) == REQUIRED_CONTRACT_KEYS
    assert result["file_type"] in {"pdf", "png", "jpg", "jpeg"}
    assert result["extraction_method"] in {"pymupdf", "tesseract", "hybrid"}
    assert set(result["payment_information"].keys()) == {"method", "status", "reference"}
    assert set(result["confidence"].keys()) == REQUIRED_CONF_KEYS
    for score in result["confidence"].values():
        assert isinstance(score, (int, float))
        assert 0.0 <= score <= 1.0
    assert isinstance(result["needs_review"], bool)
    assert isinstance(result["warnings"], list)
    for w in result["warnings"]:
        assert "fraud" not in w.lower()


@pytest.mark.parametrize("entry", PDF_ENTRIES, ids=[e["source_filename"] for e in PDF_ENTRIES])
def test_extract_pdf_invoices_match_ground_truth(entry: dict) -> None:
    path = SAMPLE_DIR / entry["source_filename"]
    result = extract_invoice(path)

    _assert_contract(result)
    assert result["extraction_method"] == "pymupdf"

    exp = entry["expected_fields"]
    for field in ("invoice_number", "invoice_date", "supplier_name", "currency", "total_amount", "tax_amount"):
        assert result[field] == exp[field], f"{entry['source_filename']} mismatch on {field}"
    assert result["payment_information"] == exp["payment_information"]
    assert result["needs_review"] is False
    assert result["warnings"] == []


@pytest.mark.parametrize("entry", PDF_ENTRIES[:2], ids=[e["source_filename"] for e in PDF_ENTRIES[:2]])
def test_extract_invoice_bytes_matches_file_path(entry: dict) -> None:
    path = SAMPLE_DIR / entry["source_filename"]
    from_path = extract_invoice(path)
    from_bytes = extract_invoice_bytes(path.read_bytes(), path.name)
    assert from_bytes == from_path


@pytest.mark.skipif(not HAS_TESSERACT, reason="Tesseract OCR binary not installed in this environment")
@pytest.mark.parametrize("entry", IMG_ENTRIES, ids=[e["source_filename"] for e in IMG_ENTRIES])
def test_extract_image_invoices_match_ground_truth(entry: dict) -> None:
    path = SAMPLE_DIR / entry["source_filename"]
    result = extract_invoice(path)

    _assert_contract(result)
    assert result["extraction_method"] == "tesseract"

    exp = entry["expected_fields"]
    for field in ("invoice_number", "invoice_date", "supplier_name", "currency", "total_amount", "tax_amount"):
        assert result[field] == exp[field], f"{entry['source_filename']} mismatch on {field}"
    assert result["payment_information"] == exp["payment_information"]

    if exp["invoice_number"] is None:
        assert result["needs_review"] is True
        assert any("invoice_number" in w for w in result["warnings"])
    else:
        assert result["needs_review"] is False


@pytest.mark.skipif(not HAS_TESSERACT, reason="Tesseract OCR binary not installed in this environment")
def test_scanned_pdf_uses_hybrid_fallback() -> None:
    img_bytes = (SAMPLE_DIR / "inv_012_img_clean.png").read_bytes()
    pdf = pymupdf.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=img_bytes)
    scanned_bytes = pdf.tobytes()
    pdf.close()

    result = extract_invoice_bytes(scanned_bytes, "scanned_inv_012.pdf")
    _assert_contract(result)
    assert result["extraction_method"] == "hybrid"
    assert result["invoice_number"] == "INV-2026-012"
    assert result["total_amount"] == 11200.0
    assert result["needs_review"] is True
    assert any("fallback" in w.lower() for w in result["warnings"])


def test_parser_normalizers_and_edge_cases() -> None:
    assert parse_date("15/12/2026") == "2026-12-15"
    assert parse_date("Dec 15, 2026") == "2026-12-15"
    assert parse_date("15 December 2026") == "2026-12-15"
    assert parse_date("not-a-date") is None

    assert parse_amount("PKR 15,750.00") == 15750.0
    assert parse_amount("Rs. 900") == 900.0
    assert parse_amount("Rs.900.50") == 900.5
    assert parse_amount("EUR 1,234.50") == 1234.5

    assert detect_currency("Total: \u20ac50.00") == "EUR"
    assert detect_currency("Total: \u00a399.00") == "GBP"
    assert detect_currency("Amount only: 500") is None

    split_text = "ACME Corp\nInvoice # INV-777\nDate: 15 Dec 2026\nSubtotal\nUSD 200.00\nVAT\nUSD 30.00\nBalance Due\nUSD 230.00"
    parsed = parse_invoice_with_meta(split_text)
    assert parsed.fields["invoice_number"] == "INV-777"
    assert parsed.fields["invoice_date"] == "2026-12-15"
    assert parsed.fields["currency"] == "USD"
    assert parsed.subtotal == 200.0
    assert parsed.fields["tax_amount"] == 30.0
    assert parsed.fields["total_amount"] == 230.0


def test_error_handling_never_raises() -> None:
    missing = extract_invoice(SAMPLE_DIR / "does_not_exist.pdf")
    _assert_contract(missing)
    assert missing["needs_review"] is True
    assert missing["warnings"]

    unsupported = extract_invoice_bytes(b"hello", "notes.txt")
    _assert_contract(unsupported)
    assert unsupported["needs_review"] is True
    assert "Unsupported" in unsupported["warnings"][0]

    empty = extract_invoice_bytes(b"", "empty.pdf")
    _assert_contract(empty)
    assert empty["needs_review"] is True
    assert "empty" in empty["warnings"][0].lower()

    corrupt = extract_invoice_bytes(b"not-an-image", "broken.png")
    _assert_contract(corrupt)
    assert corrupt["needs_review"] is True
    assert corrupt["warnings"]


def test_arithmetic_sanity_check_flags_mismatch(tmp_path: Path) -> None:
    pdf_path = tmp_path / "bad_math.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (50, 80),
        "INVOICE\nSupplier: Demo Vendor\nInvoice Number: INV-999\nInvoice Date: 2026-12-20\n"
        "Subtotal: PKR 1,000.00\nTax: PKR 100.00\nTotal Amount: PKR 1,500.00\n",
    )
    doc.save(str(pdf_path))
    doc.close()

    result = extract_invoice(pdf_path)
    _assert_contract(result)
    assert result["total_amount"] == 1500.0
    assert result["needs_review"] is True
    assert result["confidence"]["total_amount"] < 0.75
    assert any("does not equal" in w for w in result["warnings"])
