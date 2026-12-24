"""Document reader and router for LedgerMind OCR.

Routes:
- Digital text PDFs -> PyMuPDF (fast, exact embedded text)
- Scanned PDFs (no embedded text) -> PyMuPDF renders pages -> Tesseract OCR ("hybrid")
- Images (.png, .jpg, .jpeg) -> Pillow preprocessing -> Tesseract OCR ("tesseract")

Supports both filesystem paths (`read_invoice`) and raw bytes (`read_invoice_bytes`)
so FastAPI endpoints can pass uploaded file contents directly from memory.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image, ImageFilter, ImageOps

from ocr.check_env import find_tesseract

SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}
MIN_PDF_TEXT_CHARS = 30
SCANNED_PDF_DPI = 200
LOW_OCR_CONFIDENCE_THRESHOLD = 0.75
MIN_UPSCALE_WIDTH = 1000


@dataclass
class DocumentReadResult:
    """Raw text extraction output produced by the document reader."""

    source_filename: str
    file_type: str
    extraction_method: str  # "pymupdf" | "tesseract" | "hybrid"
    text: str
    ocr_confidence: float | None = None
    warnings: list[str] = field(default_factory=list)
    page_count: int = 1


def _configure_tesseract() -> None:
    """Point pytesseract to the installed Tesseract binary or raise clearly."""
    tess_path = find_tesseract()
    if not tess_path:
        raise RuntimeError(
            "Tesseract OCR binary not found. Install it and re-run `python ocr/check_env.py`."
        )
    pytesseract.pytesseract.tesseract_cmd = tess_path


def _preprocess_image(img: Image.Image) -> Image.Image:
    """Apply lightweight, safe cleanup to improve OCR on photos and scans."""
    # Respect camera/phone EXIF rotation tags before reading
    img = ImageOps.exif_transpose(img)
    gray = img.convert("L")

    # Gently upscale small receipts/photos for sharper Tesseract recognition
    if gray.width < MIN_UPSCALE_WIDTH:
        scale = MIN_UPSCALE_WIDTH / float(gray.width)
        new_size = (int(gray.width * scale), int(gray.height * scale))
        gray = gray.resize(new_size, Image.Resampling.LANCZOS)

    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = gray.filter(ImageFilter.SHARPEN)
    return gray


def _ocr_image(img: Image.Image) -> tuple[str, float, list[str]]:
    """Run Tesseract on a PIL image and return (text, mean_confidence, warnings)."""
    _configure_tesseract()
    processed = _preprocess_image(img)
    warnings: list[str] = []

    data = pytesseract.image_to_data(
        processed,
        output_type=pytesseract.Output.DICT,
        config="--oem 3 --psm 6",
    )

    lines: dict[tuple[int, int, int], list[str]] = {}
    confidences: list[float] = []

    n_items = len(data["text"])
    for i in range(n_items):
        word = (data["text"][i] or "").strip()
        if not word:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(word)

        raw_conf = data["conf"][i]
        try:
            conf_val = float(raw_conf)
        except (TypeError, ValueError):
            conf_val = -1.0
        if conf_val >= 0:
            confidences.append(conf_val / 100.0)

    text = "\n".join(" ".join(words) for words in lines.values()).strip()
    mean_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0

    if not text:
        warnings.append("OCR could not detect readable text in the document.")
    elif mean_conf < LOW_OCR_CONFIDENCE_THRESHOLD:
        warnings.append(
            f"Low OCR image quality (confidence {mean_conf:.2f}); please verify extracted fields."
        )

    return text, mean_conf, warnings


def _read_pdf_bytes(content: bytes, filename: str) -> DocumentReadResult:
    """Read embedded text from a PDF, falling back to Tesseract on scanned PDFs."""
    warnings: list[str] = []
    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise ValueError(f"Could not open PDF '{filename}': {exc}") from exc

    with doc:
        page_count = doc.page_count
        if page_count == 0:
            return DocumentReadResult(
                source_filename=filename,
                file_type="pdf",
                extraction_method="pymupdf",
                text="",
                ocr_confidence=0.0,
                warnings=["PDF has zero pages."],
                page_count=0,
            )

        page_texts = [page.get_text("text") for page in doc]
        combined_text = "\n\n".join(t.strip() for t in page_texts if t.strip()).strip()

        if len(combined_text) >= MIN_PDF_TEXT_CHARS:
            return DocumentReadResult(
                source_filename=filename,
                file_type="pdf",
                extraction_method="pymupdf",
                text=combined_text,
                ocr_confidence=1.0,
                warnings=warnings,
                page_count=page_count,
            )

        # Fallback: scanned/image-only PDF -> render pages and run Tesseract
        warnings.append(
            "PDF contained little or no selectable text; used Tesseract OCR fallback."
        )
        ocr_texts: list[str] = []
        ocr_confs: list[float] = []
        for page in doc:
            pix = page.get_pixmap(dpi=SCANNED_PDF_DPI)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            page_text, page_conf, page_warnings = _ocr_image(img)
            if page_text:
                ocr_texts.append(page_text)
            ocr_confs.append(page_conf)
            for w in page_warnings:
                if w not in warnings:
                    warnings.append(w)

        mean_conf = round(sum(ocr_confs) / len(ocr_confs), 3) if ocr_confs else 0.0
        return DocumentReadResult(
            source_filename=filename,
            file_type="pdf",
            extraction_method="hybrid",
            text="\n\n".join(ocr_texts).strip(),
            ocr_confidence=mean_conf,
            warnings=warnings,
            page_count=page_count,
        )


def _read_image_bytes(content: bytes, filename: str, ext: str) -> DocumentReadResult:
    """Read text from an image file using Pillow preprocessing + Tesseract OCR."""
    try:
        img = Image.open(io.BytesIO(content))
        img.load()
    except Exception as exc:
        raise ValueError(f"Could not open image '{filename}': {exc}") from exc

    text, mean_conf, warnings = _ocr_image(img)
    return DocumentReadResult(
        source_filename=filename,
        file_type=ext.lstrip("."),
        extraction_method="tesseract",
        text=text,
        ocr_confidence=mean_conf,
        warnings=warnings,
        page_count=1,
    )


def read_invoice_bytes(content: bytes, filename: str) -> DocumentReadResult:
    """Read raw invoice bytes (PDF, PNG, JPG, JPEG) — convenient for FastAPI UploadFile."""
    if not content:
        raise ValueError(f"Uploaded file '{filename}' is empty.")

    safe_name = Path(filename).name
    ext = Path(safe_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{ext or '(none)'}'. Supported: {allowed}.")

    if ext == ".pdf":
        return _read_pdf_bytes(content, safe_name)
    return _read_image_bytes(content, safe_name, ext)


def read_invoice(file_path: str | Path) -> DocumentReadResult:
    """Read an invoice file from disk and return extracted text and metadata."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Invoice file not found: {path}")
    return read_invoice_bytes(path.read_bytes(), path.name)
