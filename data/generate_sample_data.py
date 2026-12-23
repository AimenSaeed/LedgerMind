"""Generate reproducible synthetic invoices, bank statements, and ground truth.

All names, invoices, amounts, and transactions are 100% fictional and safe for
public GitHub repositories.
"""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
INVOICES_DIR = ROOT / "sample_invoices"
BANK_DIR = ROOT / "sample_bank_statements"
EXPECTED_DIR = ROOT / "expected_outputs"

rng = random.Random(42)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fmt_money(currency: str | None, amount: float | None) -> str:
    if amount is None:
        return ""
    prefix = f"{currency} " if currency else ""
    return f"{prefix}{amount:,.2f}"


INVOICE_SPECS: list[dict[str, Any]] = [
    # --- A. Clean Digital Text PDFs (3 distinct layouts) ---
    {
        "filename": "inv_001_clean_office.pdf",
        "kind": "pdf",
        "layout": "classic",
        "invoice_number": "INV-2026-001",
        "invoice_date": "2026-12-10",
        "display_date": "2026-12-10",
        "supplier_name": "Acme Office Supplies",
        "currency": "PKR",
        "subtotal": 15000.0,
        "tax_label": "Tax",
        "tax_amount": 750.0,
        "total_label": "Total Amount",
        "total_amount": 15750.0,
        "items": [("A4 Copier Paper (10 reams)", 2, 4500.0), ("Printer Toner Cartridge", 1, 6000.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88912"},
        "category": "Office expenses",
        "difficulty": "clean_pdf",
        "scenario": "matched",
    },
    {
        "filename": "inv_002_clean_food.pdf",
        "kind": "pdf",
        "layout": "modern",
        "invoice_number": "INV-2026-002",
        "invoice_date": "2026-12-11",
        "display_date": "2026-12-11",
        "supplier_name": "GreenValley Foods & Catering",
        "currency": "PKR",
        "subtotal": 8000.0,
        "tax_label": "GST",
        "tax_amount": 400.0,
        "total_label": "Grand Total",
        "total_amount": 8400.0,
        "items": [("Office Lunch Catering Pack", 4, 1500.0), ("Beverage & Snack Box", 2, 1000.0)],
        "payment_information": {"method": "Card", "status": "Paid", "reference": "TXN-88915"},
        "category": "Food and supplies",
        "difficulty": "clean_pdf",
        "scenario": "matched",
    },
    {
        "filename": "inv_003_clean_equipment.pdf",
        "kind": "pdf",
        "layout": "minimal",
        "invoice_number": "BILL-2026-103",
        "invoice_date": "2026-12-11",
        "display_date": "2026-12-11",
        "supplier_name": "TechCore Hardware Ltd",
        "currency": "PKR",
        "subtotal": 107000.0,
        "tax_label": "Tax",
        "tax_amount": 18000.0,
        "total_label": "Total",
        "total_amount": 125000.0,
        "items": [("Business Laptop Workstation", 1, 95000.0), ("USB-C Docking Hub", 2, 6000.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88920"},
        "category": "Equipment",
        "difficulty": "clean_pdf",
        "scenario": "matched",
    },
    {
        "filename": "inv_004_amount_mismatch.pdf",
        "kind": "pdf",
        "layout": "classic",
        "invoice_number": "INV-2026-004",
        "invoice_date": "2026-12-12",
        "display_date": "12/12/2026",
        "supplier_name": "Metro Stationery Hub",
        "currency": "PKR",
        "subtotal": 6000.0,
        "tax_label": "Tax",
        "tax_amount": 200.0,
        "total_label": "Total Amount",
        "total_amount": 6200.0,
        "items": [("Arch Lever Folders (20 pcs)", 1, 3500.0), ("Whiteboard Markers Set", 5, 500.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88924"},
        "category": "Office expenses",
        "difficulty": "clean_pdf",
        "scenario": "amount_mismatch",
    },
    {
        "filename": "inv_005_unmatched_transport.pdf",
        "kind": "pdf",
        "layout": "modern",
        "invoice_number": "INV-2026-005",
        "invoice_date": "2026-12-12",
        "display_date": "2026-12-12",
        "supplier_name": "SwiftRide Logistics",
        "currency": "PKR",
        "subtotal": 9000.0,
        "tax_label": "GST",
        "tax_amount": 850.0,
        "total_label": "Grand Total",
        "total_amount": 9850.0,
        "items": [("Client Site Delivery Runs", 3, 2500.0), ("Waiting & Handling Fee", 1, 1500.0)],
        "payment_information": {"method": "Online Payment", "status": "Pending", "reference": None},
        "category": "Transportation",
        "difficulty": "clean_pdf",
        "scenario": "unmatched_invoice",
    },
    {
        "filename": "inv_006_duplicate_a.pdf",
        "kind": "pdf",
        "layout": "classic",
        "invoice_number": "INV-2026-006",
        "invoice_date": "2026-12-13",
        "display_date": "2026-12-13",
        "supplier_name": "City Brew Supplies",
        "currency": "PKR",
        "subtotal": 4250.0,
        "tax_label": "Tax",
        "tax_amount": 250.0,
        "total_label": "Total Amount",
        "total_amount": 4500.0,
        "items": [("Espresso Coffee Beans (2 kg)", 1, 3200.0), ("Paper Cups Pack", 3, 350.0)],
        "payment_information": {"method": "Card", "status": "Paid", "reference": "TXN-88931"},
        "category": "Food and supplies",
        "difficulty": "clean_pdf",
        "scenario": "matched",
    },
    {
        "filename": "inv_007_duplicate_copy.pdf",
        "kind": "pdf",
        "layout": "classic",
        "invoice_number": "INV-2026-006",
        "invoice_date": "2026-12-13",
        "display_date": "2026-12-13",
        "supplier_name": "City Brew Supplies",
        "currency": "PKR",
        "subtotal": 4250.0,
        "tax_label": "Tax",
        "tax_amount": 250.0,
        "total_label": "Total Amount",
        "total_amount": 4500.0,
        "items": [("Espresso Coffee Beans (2 kg)", 1, 3200.0), ("Paper Cups Pack", 3, 350.0)],
        "payment_information": {"method": "Card", "status": "Paid", "reference": "TXN-88931"},
        "category": "Food and supplies",
        "difficulty": "edge_case",
        "scenario": "duplicate_record",
    },
    {
        "filename": "inv_008_usd_software.pdf",
        "kind": "pdf",
        "layout": "minimal",
        "invoice_number": "INV-USD-008",
        "invoice_date": "2026-12-14",
        "display_date": "2026-12-14",
        "supplier_name": "CloudDesk Software Inc",
        "currency": "USD",
        "subtotal": 100.0,
        "tax_label": "VAT",
        "tax_amount": 20.0,
        "total_label": "Amount Due",
        "total_amount": 120.0,
        "items": [("Team Workspace Monthly Plan", 1, 100.0)],
        "payment_information": {"method": "Credit Card", "status": "Paid", "reference": "TXN-88940"},
        "category": "Other expenses",
        "difficulty": "clean_pdf",
        "scenario": "matched",
    },
    # --- B. Edge-Case Digital Text PDFs ---
    {
        "filename": "inv_009_no_tax.pdf",
        "kind": "pdf",
        "layout": "modern",
        "invoice_number": "INV-2026-009",
        "invoice_date": "2026-12-14",
        "display_date": "2026-12-14",
        "supplier_name": "BrightSpark Electricians",
        "currency": "PKR",
        "subtotal": 7200.0,
        "tax_label": None,
        "tax_amount": None,
        "total_label": "Total Amount",
        "total_amount": 7200.0,
        "items": [("Office Lighting Fixture Repair", 1, 4200.0), ("Power Outlet Replacement", 2, 1500.0)],
        "payment_information": {"method": "Cash", "status": "Paid", "reference": None},
        "category": "Office expenses",
        "difficulty": "edge_case",
        "scenario": "matched",
    },
    {
        "filename": "inv_010_missing_payment.pdf",
        "kind": "pdf",
        "layout": "minimal",
        "invoice_number": "INV-2026-010",
        "invoice_date": "2026-12-15",
        "display_date": "2026-12-15",
        "supplier_name": "PakPrint Solutions",
        "currency": "PKR",
        "subtotal": 5000.0,
        "tax_label": "Tax",
        "tax_amount": 500.0,
        "total_label": "Total",
        "total_amount": 5500.0,
        "items": [("Company Brochures (500 pcs)", 1, 5000.0)],
        "payment_information": None,
        "category": "Office expenses",
        "difficulty": "edge_case",
        "scenario": "matched",
    },
    {
        "filename": "inv_011_alt_date_format.pdf",
        "kind": "pdf",
        "layout": "classic",
        "invoice_number": "2026-011",
        "invoice_date": "2026-12-15",
        "display_date": "Dec 15, 2026",
        "inv_label": "Invoice #",
        "supplier_name": "Apex Fuel Station",
        "currency": "PKR",
        "subtotal": 13000.0,
        "tax_label": "GST",
        "tax_amount": 1300.0,
        "total_label": "Total Amount",
        "total_amount": 14300.0,
        "items": [("Fleet Diesel Refill", 50, 260.0)],
        "payment_information": {"method": "Debit Card", "status": "Paid", "reference": "TXN-88952"},
        "category": "Transportation",
        "difficulty": "edge_case",
        "scenario": "matched",
    },
    # --- C. Clean Image Invoices (for Tesseract OCR) ---
    {
        "filename": "inv_012_img_clean.png",
        "kind": "image",
        "style": "standard",
        "invoice_number": "INV-2026-012",
        "invoice_date": "2026-12-16",
        "display_date": "2026-12-16",
        "supplier_name": "FreshMart Wholesale",
        "currency": "PKR",
        "subtotal": 10500.0,
        "tax_label": "Tax",
        "tax_amount": 700.0,
        "total_label": "Total Amount",
        "total_amount": 11200.0,
        "items": [("Pantry Supplies Bulk Pack", 2, 3500.0), ("Bottled Water Crates", 5, 700.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88955"},
        "category": "Food and supplies",
        "difficulty": "clean_image",
        "scenario": "matched",
    },
    {
        "filename": "inv_013_img_receipt.jpg",
        "kind": "image",
        "style": "receipt",
        "invoice_number": "RCP-4021",
        "invoice_date": "2026-12-16",
        "display_date": "2026-12-16",
        "supplier_name": "QuickCafe Supplies",
        "currency": "PKR",
        "subtotal": 2700.0,
        "tax_label": "Tax",
        "tax_amount": 150.0,
        "total_label": "Total",
        "total_amount": 2850.0,
        "items": [("Tea Bags & Sugar Pack", 3, 600.0), ("Fresh Milk Cartons", 3, 300.0)],
        "payment_information": {"method": "Cash", "status": "Paid", "reference": None},
        "category": "Food and supplies",
        "difficulty": "clean_image",
        "scenario": "unmatched_invoice",
    },
    {
        "filename": "inv_014_img_equipment.png",
        "kind": "image",
        "style": "standard",
        "invoice_number": "INV-2026-014",
        "invoice_date": "2026-12-17",
        "display_date": "2026-12-17",
        "supplier_name": "Nova Tech Displays",
        "currency": "PKR",
        "subtotal": 44000.0,
        "tax_label": "GST",
        "tax_amount": 4000.0,
        "total_label": "Grand Total",
        "total_amount": 48000.0,
        "items": [("27-inch IPS Monitor", 1, 44000.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88961"},
        "category": "Equipment",
        "difficulty": "clean_image",
        "scenario": "amount_mismatch",
    },
    {
        "filename": "inv_015_img_transport.jpg",
        "kind": "image",
        "style": "standard",
        "invoice_number": "INV-2026-015",
        "invoice_date": "2026-12-17",
        "display_date": "2026-12-17",
        "supplier_name": "Express Courier Co",
        "currency": "PKR",
        "subtotal": 3300.0,
        "tax_label": "Tax",
        "tax_amount": 300.0,
        "total_label": "Total Amount",
        "total_amount": 3600.0,
        "items": [("Overnight Parcel Dispatch", 6, 550.0)],
        "payment_information": {"method": "Online Transfer", "status": "Paid", "reference": "TXN-88966"},
        "category": "Transportation",
        "difficulty": "clean_image",
        "scenario": "matched",
    },
    # --- D. Noisy / Scanned / Partial Images (stress tests) ---
    {
        "filename": "inv_016_scan_tilted.png",
        "kind": "image",
        "style": "tilted",
        "invoice_number": "INV-2026-016",
        "invoice_date": "2026-12-18",
        "display_date": "2026-12-18",
        "supplier_name": "Summit Paper Mills",
        "currency": "PKR",
        "subtotal": 18000.0,
        "tax_label": "Tax",
        "tax_amount": 900.0,
        "total_label": "Total Amount",
        "total_amount": 18900.0,
        "items": [("Bulk Recycled Printing Paper", 12, 1500.0)],
        "payment_information": {"method": "Bank Transfer", "status": "Paid", "reference": "TXN-88970"},
        "category": "Office expenses",
        "difficulty": "noisy_scan",
        "scenario": "matched",
    },
    {
        "filename": "inv_017_scan_blurry.jpg",
        "kind": "image",
        "style": "blurry",
        "invoice_number": "INV-2026-017",
        "invoice_date": "2026-12-18",
        "display_date": "2026-12-18",
        "supplier_name": "Delta Maintenance Services",
        "currency": "PKR",
        "subtotal": 6500.0,
        "tax_label": "Tax",
        "tax_amount": 250.0,
        "total_label": "Total Amount",
        "total_amount": 6750.0,
        "items": [("AC Filter Cleaning Service", 2, 3250.0)],
        "payment_information": {"method": "Cheque", "status": "Pending", "reference": None},
        "category": "Other expenses",
        "difficulty": "noisy_scan",
        "scenario": "missing_transaction",
    },
    {
        "filename": "inv_018_scan_partial.png",
        "kind": "image",
        "style": "partial",
        "invoice_number": None,
        "invoice_date": "2026-12-19",
        "display_date": "2026-12-19",
        "supplier_name": "Urban Pantry Ltd",
        "currency": "PKR",
        "subtotal": 3100.0,
        "tax_label": None,
        "tax_amount": None,
        "total_label": "Total",
        "total_amount": 3100.0,
        "items": [("Kitchen Tissue & Supplies", 1, 3100.0)],
        "payment_information": None,
        "category": "Food and supplies",
        "difficulty": "noisy_scan",
        "scenario": "matched",
    },
]


def _draw_pdf(spec: dict[str, Any], out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    layout = spec["layout"]
    inv_label = spec.get("inv_label", "Invoice Number")

    if layout == "modern":
        c.setFillColor(colors.HexColor("#1E3A5F"))
        c.rect(0, h - 110, w, 110, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 22)
        c.drawString(48, h - 55, "INVOICE")
        c.setFont("Helvetica", 12)
        c.drawRightString(w - 48, h - 55, spec["supplier_name"])
        c.drawRightString(w - 48, h - 75, "Fictional Sample Supplier (Synthetic)")
        y = h - 150
        c.setFillColor(colors.black)
    elif layout == "minimal":
        c.setFillColor(colors.HexColor("#F2F4F7"))
        c.rect(0, 0, 15, h, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(48, h - 65, spec["supplier_name"])
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.HexColor("#555555"))
        c.drawString(48, h - 82, "Synthetic Test Document - LedgerMind")
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 14)
        c.drawRightString(w - 48, h - 65, "INVOICE")
        y = h - 125
    else:
        c.setFont("Helvetica-Bold", 22)
        c.drawString(48, h - 65, "INVOICE")
        c.setFont("Helvetica-Bold", 13)
        c.drawRightString(w - 48, h - 65, spec["supplier_name"])
        c.setFont("Helvetica", 10)
        c.drawRightString(w - 48, h - 82, "Synthetic Demo Vendor, Sample City")
        c.setStrokeColor(colors.HexColor("#222222"))
        c.setLineWidth(1.5)
        c.line(48, h - 100, w - 48, h - 100)
        y = h - 135

    # Metadata block
    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, "Supplier:")
    c.setFont("Helvetica", 11)
    c.drawString(165, y, spec["supplier_name"])
    y -= 20

    if spec["invoice_number"]:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(48, y, f"{inv_label}:")
        c.setFont("Helvetica", 11)
        c.drawString(165, y, spec["invoice_number"])
        y -= 20

    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, "Invoice Date:")
    c.setFont("Helvetica", 11)
    c.drawString(165, y, spec["display_date"])
    y -= 20

    c.setFont("Helvetica-Bold", 11)
    c.drawString(48, y, "Bill To:")
    c.setFont("Helvetica", 11)
    c.drawString(165, y, "LedgerMind Demo Shop")
    y -= 35

    # Line items header
    c.setFillColor(colors.HexColor("#E8EEF5"))
    c.rect(48, y - 6, w - 96, 24, fill=1, stroke=0)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(58, y + 2, "Description")
    c.drawRightString(380, y + 2, "Qty")
    c.drawRightString(460, y + 2, "Unit Price")
    c.drawRightString(w - 58, y + 2, "Amount")
    y -= 28

    c.setFont("Helvetica", 10)
    for desc, qty, unit_price in spec["items"]:
        line_total = qty * unit_price
        c.drawString(58, y, desc)
        c.drawRightString(380, y, str(qty))
        c.drawRightString(460, y, f"{unit_price:,.2f}")
        c.drawRightString(w - 58, y, f"{line_total:,.2f}")
        y -= 20
        c.setStrokeColor(colors.HexColor("#DDDDDD"))
        c.setLineWidth(0.5)
        c.line(48, y + 10, w - 48, y + 10)

    y -= 18
    # Totals
    c.setFont("Helvetica", 11)
    c.drawRightString(430, y, "Subtotal:")
    c.drawRightString(w - 58, y, _fmt_money(spec["currency"], spec["subtotal"]))
    y -= 20

    if spec["tax_amount"] is not None:
        c.drawRightString(430, y, f"{spec['tax_label']}:")
        c.drawRightString(w - 58, y, _fmt_money(spec["currency"], spec["tax_amount"]))
        y -= 22

    c.setStrokeColor(colors.HexColor("#222222"))
    c.setLineWidth(1)
    c.line(325, y + 14, w - 48, y + 14)
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(430, y, f"{spec['total_label']}:")
    c.drawRightString(w - 58, y, _fmt_money(spec["currency"], spec["total_amount"]))
    y -= 45

    # Payment information
    pay = spec["payment_information"]
    if pay is not None:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(48, y, "Payment Information")
        y -= 18
        c.setFont("Helvetica", 10)
        if pay.get("method"):
            c.drawString(48, y, f"Payment Method: {pay['method']}")
            y -= 16
        if pay.get("status"):
            c.drawString(48, y, f"Payment Status: {pay['status']}")
            y -= 16
        if pay.get("reference"):
            c.drawString(48, y, f"Payment Reference: {pay['reference']}")
            y -= 16

    # Footer
    c.setFont("Helvetica-Oblique", 9)
    c.setFillColor(colors.HexColor("#777777"))
    c.drawString(48, 42, "SYNTHETIC SAMPLE INVOICE FOR LEDGERMIND PROTOTYPE TESTING ONLY.")
    c.save()


def _add_speckle_noise(img: Image.Image, intensity: int = 12) -> Image.Image:
    pixels = img.load()
    w, h = img.size
    for _ in range(int(w * h * 0.03)):
        x = rng.randrange(w)
        y = rng.randrange(h)
        delta = rng.randint(-intensity, intensity)
        r, g, b = pixels[x, y]
        pixels[x, y] = (
            max(0, min(255, r + delta)),
            max(0, min(255, g + delta)),
            max(0, min(255, b + delta)),
        )
    return img


def _draw_image(spec: dict[str, Any], out_path: Path) -> None:
    style = spec["style"]
    is_receipt = style == "receipt"
    w, h = (640, 980) if is_receipt else (1240, 1754)
    bg = (248, 245, 236) if style in {"tilted", "blurry"} else (255, 255, 255)
    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)

    title_font = _load_font(44 if not is_receipt else 36, bold=True)
    head_font = _load_font(30 if not is_receipt else 26, bold=True)
    body_font = _load_font(26 if not is_receipt else 22)
    small_font = _load_font(20 if not is_receipt else 18)

    ink = (90, 90, 90) if style == "blurry" else (25, 25, 25)
    pad = 45 if is_receipt else 90
    y = 70 if is_receipt else 110

    draw.text((pad, y), "RECEIPT" if is_receipt else "INVOICE", fill=ink, font=title_font)
    y += 70 if is_receipt else 85
    draw.text((pad, y), f"Supplier: {spec['supplier_name']}", fill=ink, font=head_font)
    y += 48
    draw.line([(pad, y), (w - pad, y)], fill=ink, width=3)
    y += 34

    if spec["invoice_number"]:
        draw.text((pad, y), f"Invoice Number: {spec['invoice_number']}", fill=ink, font=body_font)
        y += 42
    draw.text((pad, y), f"Invoice Date: {spec['display_date']}", fill=ink, font=body_font)
    y += 42
    draw.text((pad, y), "Bill To: LedgerMind Demo Shop", fill=ink, font=body_font)
    y += 65

    draw.text((pad, y), "Description", fill=ink, font=head_font)
    draw.text((w - pad - 180, y), "Amount", fill=ink, font=head_font)
    y += 42
    draw.line([(pad, y), (w - pad, y)], fill=(120, 120, 120), width=2)
    y += 22

    for desc, qty, unit_price in spec["items"]:
        line_total = qty * unit_price
        draw.text((pad, y), f"{desc} (x{qty})", fill=ink, font=body_font)
        draw.text((w - pad - 200, y), f"{line_total:,.2f}", fill=ink, font=body_font)
        y += 44

    y += 28
    draw.line([(pad, y), (w - pad, y)], fill=ink, width=2)
    y += 28

    draw.text((pad, y), f"Subtotal: {_fmt_money(spec['currency'], spec['subtotal'])}", fill=ink, font=body_font)
    y += 42
    if spec["tax_amount"] is not None:
        draw.text(
            (pad, y),
            f"{spec['tax_label']}: {_fmt_money(spec['currency'], spec['tax_amount'])}",
            fill=ink,
            font=body_font,
        )
        y += 42

    draw.text(
        (pad, y),
        f"{spec['total_label']}: {_fmt_money(spec['currency'], spec['total_amount'])}",
        fill=ink,
        font=head_font,
    )
    y += 75

    pay = spec["payment_information"]
    if pay is not None:
        draw.text((pad, y), "Payment Information:", fill=ink, font=head_font)
        y += 44
        if pay.get("method"):
            draw.text((pad, y), f"Payment Method: {pay['method']}", fill=ink, font=body_font)
            y += 38
        if pay.get("status"):
            draw.text((pad, y), f"Payment Status: {pay['status']}", fill=ink, font=body_font)
            y += 38
        if pay.get("reference"):
            draw.text((pad, y), f"Payment Reference: {pay['reference']}", fill=ink, font=body_font)
            y += 38

    draw.text(
        (pad, h - 80),
        "Synthetic sample for LedgerMind testing only.",
        fill=(130, 130, 130),
        font=small_font,
    )

    if style == "tilted":
        img = _add_speckle_noise(img, intensity=16)
        img = img.rotate(2.4, resample=Image.BICUBIC, expand=False, fillcolor=(238, 235, 226))
    elif style == "blurry":
        img = _add_speckle_noise(img, intensity=22)
        img = img.filter(ImageFilter.GaussianBlur(radius=1.15))

    if out_path.suffix.lower() in {".jpg", ".jpeg"}:
        quality = 55 if style == "blurry" else 88
        img.save(out_path, format="JPEG", quality=quality)
    else:
        img.save(out_path, format="PNG")


def _build_bank_rows() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (public CSV rows, expected labels for matching & ML evaluation)."""
    rows = [
        # --- Invoice-linked rows ---
        ("TXN-88912", "2026-12-10", "IBFT ACME OFFICE SUPPLIES", 15750.00, "debit", "Office expenses", "matched", "inv_001_clean_office.pdf"),
        ("TXN-88915", "2026-12-11", "POS DEBIT GREENVALLEY FOODS", 8400.00, "debit", "Food and supplies", "matched", "inv_002_clean_food.pdf"),
        ("TXN-88920", "2026-12-12", "IBFT TECHCORE HARDWARE LTD", 125000.00, "debit", "Equipment", "matched", "inv_003_clean_equipment.pdf"),
        # Amount mismatch vs inv_004 (6200.00)
        ("TXN-88924", "2026-12-12", "IBFT METRO STATIONERY HUB", 6000.00, "debit", "Office expenses", "amount_mismatch", "inv_004_amount_mismatch.pdf"),
        # inv_005_unmatched_transport.pdf intentionally has NO bank row
        ("TXN-88931", "2026-12-13", "CARD CITY BREW SUPPLIES", 4500.00, "debit", "Food and supplies", "matched", "inv_006_duplicate_a.pdf"),
        # USD invoice converted/billed in USD amount for simple prototype match check
        ("TXN-88940", "2026-12-14", "CARD CLOUDDESK SOFTWARE INC", 120.00, "debit", "Other expenses", "matched", "inv_008_usd_software.pdf"),
        ("TXN-88944", "2026-12-15", "CASH WDR BRIGHTSPARK ELECTRICIANS", 7200.00, "debit", "Office expenses", "matched", "inv_009_no_tax.pdf"),
        ("TXN-88949", "2026-12-17", "IBFT PAKPRINT SOLUTIONS", 5500.00, "debit", "Office expenses", "matched", "inv_010_missing_payment.pdf"),
        ("TXN-88952", "2026-12-15", "POS APEX FUEL STATION", 14300.00, "debit", "Transportation", "matched", "inv_011_alt_date_format.pdf"),
        ("TXN-88955", "2026-12-16", "IBFT FRESHMART WHOLESALE", 11200.00, "debit", "Food and supplies", "matched", "inv_012_img_clean.png"),
        # inv_013_img_receipt.jpg intentionally has NO bank row (unmatched_invoice)
        # Amount mismatch vs inv_014 (48000.00)
        ("TXN-88961", "2026-12-17", "IBFT NOVA TECH DISPLAYS", 48500.00, "debit", "Equipment", "amount_mismatch", "inv_014_img_equipment.png"),
        ("TXN-88966", "2026-12-18", "IBFT EXPRESS COURIER CO", 3600.00, "debit", "Transportation", "matched", "inv_015_img_transport.jpg"),
        ("TXN-88970", "2026-12-19", "IBFT SUMMIT PAPER MILLS", 18900.00, "debit", "Office expenses", "matched", "inv_016_scan_tilted.png"),
        # inv_017_scan_blurry.jpg intentionally has NO bank row (missing_transaction)
        ("TXN-88974", "2026-12-20", "POS URBAN PANTRY LTD", 3100.00, "debit", "Food and supplies", "matched", "inv_018_scan_partial.png"),
        # --- Duplicate bank debit (for duplicate_record detection) ---
        ("TXN-88975", "2026-12-16", "IBFT FRESHMART WHOLESALE", 11200.00, "debit", "Food and supplies", "duplicate_record", "inv_012_img_clean.png"),
        # --- Extra bank transactions (no invoice) for ML categorization & dashboard ---
        ("TXN-88901", "2026-12-01", "CLIENT PAYMENT ALPHA AGENCY", 185000.00, "credit", "Income", "income", ""),
        ("TXN-88905", "2026-12-03", "CLIENT RETAINER BETA STUDIO", 95000.00, "credit", "Income", "income", ""),
        ("TXN-88908", "2026-12-05", "POS OFFICE DEPOT NOTEBOOKS", 2400.00, "debit", "Office expenses", "no_invoice", ""),
        ("TXN-88909", "2026-12-06", "UBER BUSINESS RIDE DOWNTOWN", 1850.00, "debit", "Transportation", "no_invoice", ""),
        ("TXN-88910", "2026-12-07", "BAKERY COFFEE MEETING SNACKS", 1600.00, "debit", "Food and supplies", "no_invoice", ""),
        ("TXN-88911", "2026-12-08", "HARDWARE STORE ERGONOMIC CHAIR", 22000.00, "debit", "Equipment", "no_invoice", ""),
        ("TXN-88918", "2026-12-09", "PETROL PUMP CITY HIGHWAY", 5200.00, "debit", "Transportation", "no_invoice", ""),
        ("TXN-88935", "2026-12-13", "GROCERY MART OFFICE TEA MILK", 1950.00, "debit", "Food and supplies", "no_invoice", ""),
        ("TXN-88958", "2026-12-16", "COURIER PRINTER INK REFILL", 3400.00, "debit", "Office expenses", "no_invoice", ""),
        ("TXN-88978", "2026-12-20", "CLIENT PAYMENT GAMMA RETAIL", 140000.00, "credit", "Income", "income", ""),
    ]

    csv_rows = [
        {
            "transaction_id": r[0],
            "transaction_date": r[1],
            "description": r[2],
            "amount": f"{r[3]:.2f}",
            "type": r[4],
        }
        for r in rows
    ]
    label_rows = [
        {
            "transaction_id": r[0],
            "expected_category": r[5],
            "expected_status": r[6],
            "linked_invoice": r[7],
        }
        for r in rows
    ]
    return csv_rows, label_rows


def main() -> None:
    INVOICES_DIR.mkdir(parents=True, exist_ok=True)
    BANK_DIR.mkdir(parents=True, exist_ok=True)
    EXPECTED_DIR.mkdir(parents=True, exist_ok=True)

    ground_truth: list[dict[str, Any]] = []

    for spec in INVOICE_SPECS:
        out_path = INVOICES_DIR / spec["filename"]
        if spec["kind"] == "pdf":
            _draw_pdf(spec, out_path)
            extraction_method = "pymupdf"
        else:
            _draw_image(spec, out_path)
            extraction_method = "tesseract"

        ground_truth.append(
            {
                "source_filename": spec["filename"],
                "file_type": out_path.suffix.lstrip(".").lower(),
                "expected_extraction_method": extraction_method,
                "difficulty": spec["difficulty"],
                "expected_category": spec["category"],
                "expected_reconciliation_status": spec["scenario"],
                "expected_fields": {
                    "invoice_number": spec["invoice_number"],
                    "invoice_date": spec["invoice_date"],
                    "supplier_name": spec["supplier_name"],
                    "currency": spec["currency"],
                    "total_amount": spec["total_amount"],
                    "tax_amount": spec["tax_amount"],
                    "payment_information": spec["payment_information"]
                    if spec["payment_information"] is not None
                    else {"method": None, "status": None, "reference": None},
                },
            }
        )

    gt_path = EXPECTED_DIR / "invoices_ground_truth.json"
    gt_path.write_text(json.dumps(ground_truth, indent=2) + "\n", encoding="utf-8")

    csv_rows, label_rows = _build_bank_rows()
    bank_csv = BANK_DIR / "bank_statement_dec_2026.csv"
    with bank_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["transaction_id", "transaction_date", "description", "amount", "type"]
        )
        writer.writeheader()
        writer.writerows(csv_rows)

    labels_csv = EXPECTED_DIR / "bank_transactions_labels.csv"
    with labels_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["transaction_id", "expected_category", "expected_status", "linked_invoice"],
        )
        writer.writeheader()
        writer.writerows(label_rows)

    print(f"Generated {len(ground_truth)} synthetic invoices in {INVOICES_DIR}")
    print(f"Generated {len(csv_rows)} bank transactions in {bank_csv}")
    print(f"Wrote ground truth to {gt_path} and {labels_csv}")


if __name__ == "__main__":
    main()
