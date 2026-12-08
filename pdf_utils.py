"""PDF text extraction for the News Detector."""
from __future__ import annotations

from .config import MAX_PDF_PAGES


def extract_text(file_like, max_pages: int = MAX_PDF_PAGES) -> tuple[str, int]:
    """Return (text, page_count). `file_like` can be a path or an uploaded file object.

    Scanned PDFs (images only) return empty text - OCR is not included.
    """
    try:
        import pdfplumber

        with pdfplumber.open(file_like) as pdf:
            n = len(pdf.pages)
            pages = [(p.extract_text() or "") for p in pdf.pages[:max_pages]]
        return "\n\n".join(pages).strip(), n
    except ImportError:
        pass

    from pypdf import PdfReader

    if hasattr(file_like, "seek"):
        file_like.seek(0)
    reader = PdfReader(file_like)
    n = len(reader.pages)
    pages = [(p.extract_text() or "") for p in reader.pages[:max_pages]]
    return "\n\n".join(pages).strip(), n
