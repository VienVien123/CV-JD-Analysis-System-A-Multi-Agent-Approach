"""Parse text tu PDF — thu pypdf truoc, fallback pymupdf (thuong tot hon)."""
from __future__ import annotations

from typing import Tuple

from app.utils.logging_config import get_logger

logger = get_logger("parser")


def _extract_pypdf(data: bytes) -> Tuple[str, int]:
    from pypdf import PdfReader
    import io

    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in reader.pages]
    return "\n".join(pages).strip(), len(reader.pages)


def _extract_pymupdf(data: bytes) -> Tuple[str, int]:
    import fitz  # PyMuPDF

    doc = fitz.open(stream=data, filetype="pdf")
    pages = [doc[i].get_text("text") for i in range(len(doc))]
    n = len(doc)
    doc.close()
    return "\n".join(pages).strip(), n


def has_images(data: bytes) -> bool:
    """Co anh nhung trong PDF khong. Khong raise — loi detect -> False."""
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(stream=data, filetype="pdf")
        try:
            return any(doc[i].get_images(full=True) for i in range(len(doc)))
        finally:
            doc.close()
    except Exception as exc:  # noqa: BLE001
        logger.warning("image detect failed", extra={"context": {"error": str(exc)}})
        return False


def extract_text(data: bytes) -> Tuple[str, int]:
    """Tra ve (text, page_count). Khong raise — tra ('', 0) neu ca 2 cach fail
    de tang quyet dinh OCR fallback o tang service.
    """
    text, pages = "", 0
    try:
        text, pages = _extract_pypdf(data)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pypdf failed", extra={"context": {"error": str(exc)}})

    # neu pypdf ra it text, thu pymupdf (render layout tot hon)
    if len(text) < 120:
        try:
            text2, pages2 = _extract_pymupdf(data)
            if len(text2) > len(text):
                text, pages = text2, pages2
        except Exception as exc:  # noqa: BLE001
            logger.warning("pymupdf failed", extra={"context": {"error": str(exc)}})

    return text, pages
