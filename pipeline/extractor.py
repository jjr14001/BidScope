"""PDF text extraction with page-awareness and OCR fallback."""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF
import pymupdf4llm

from config import OCR_TRIGGER_CHARS_PER_PAGE


@dataclass
class PageText:
    page_number: int  # 1-indexed
    text: str
    char_count: int = field(init=False)

    def __post_init__(self) -> None:
        self.char_count = len(self.text.strip())


@dataclass
class ExtractionResult:
    pages: list[PageText]
    full_markdown: str
    page_count: int
    used_ocr: bool
    ocr_available: bool
    quality: str  # "Clean" | "Degraded" | "OCR"

    @property
    def full_text(self) -> str:
        return "\n\n".join(
            f"[Page {p.page_number}]\n{p.text}" for p in self.pages if p.text.strip()
        )

    @property
    def total_chars(self) -> int:
        return sum(p.char_count for p in self.pages)


def _is_ocr_available() -> bool:
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _extract_with_ocr(pdf_path: Path) -> list[PageText]:
    from pdf2image import convert_from_path
    import pytesseract

    images = convert_from_path(str(pdf_path), dpi=300)
    pages = []
    for i, img in enumerate(images, start=1):
        text = pytesseract.image_to_string(img, lang="eng")
        pages.append(PageText(page_number=i, text=text))
    return pages


def extract(pdf_path: str | Path) -> ExtractionResult:
    """Extract text from a PDF file, falling back to OCR if needed."""
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc = fitz.open(str(pdf_path))
    page_count = len(doc)

    native_pages: list[PageText] = []
    for page in doc:
        text = page.get_text("text")
        native_pages.append(PageText(page_number=page.number + 1, text=text))

    avg_chars = sum(p.char_count for p in native_pages) / max(page_count, 1)
    needs_ocr = avg_chars < OCR_TRIGGER_CHARS_PER_PAGE
    ocr_available = _is_ocr_available()

    used_ocr = False
    pages = native_pages

    if needs_ocr and ocr_available:
        try:
            pages = _extract_with_ocr(pdf_path)
            used_ocr = True
        except Exception:
            pass  # fall through to native text

    if used_ocr:
        quality = "OCR"
    elif avg_chars < OCR_TRIGGER_CHARS_PER_PAGE * 3:
        quality = "Degraded"
    else:
        quality = "Clean"

    # pymupdf4llm gives well-structured markdown with page markers — best for LLM
    try:
        full_markdown = pymupdf4llm.to_markdown(str(pdf_path), show_progress=False)
    except Exception:
        full_markdown = "\n\n".join(
            f"## Page {p.page_number}\n\n{p.text}" for p in pages if p.text.strip()
        )

    doc.close()

    return ExtractionResult(
        pages=pages,
        full_markdown=full_markdown,
        page_count=page_count,
        used_ocr=used_ocr,
        ocr_available=ocr_available,
        quality=quality,
    )


def extract_from_bytes(pdf_bytes: bytes, filename: str = "upload.pdf") -> ExtractionResult:
    """Extract text from in-memory PDF bytes (e.g. Streamlit UploadedFile)."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = Path(tmp.name)

    try:
        return extract(tmp_path)
    finally:
        tmp_path.unlink(missing_ok=True)
