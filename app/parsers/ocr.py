"""OCR engine — pytesseract + Pillow, co tien xu ly anh.

Xu ly mem: neu tesseract chua cai dat -> raise OCRError co cau truc
(reason="tesseract_not_installed"), khong de crash server.
"""
from __future__ import annotations

import io
from typing import Optional

from app.preprocessing.image_ops import preprocess_for_ocr
from app.utils.config import get_settings
from app.utils.errors import OCRError
from app.utils.logging_config import get_logger

logger = get_logger("parser")

_tesseract_ok: Optional[bool] = None


def tesseract_available() -> bool:
    """Kiem tra binary tesseract co san khong (cache ket qua)."""
    global _tesseract_ok
    if _tesseract_ok is not None:
        return _tesseract_ok
    try:
        import pytesseract

        pytesseract.get_tesseract_version()
        _tesseract_ok = True
    except Exception as exc:  # noqa: BLE001
        logger.warning("tesseract not available", extra={"context": {"error": str(exc)}})
        _tesseract_ok = False
    return _tesseract_ok


def ocr_image_bytes(data: bytes, lang: Optional[str] = None) -> str:
    """OCR mot anh (bytes) -> text."""
    if not tesseract_available():
        raise OCRError("Tesseract chua duoc cai dat tren may chu", reason="tesseract_not_installed", http_status=503)
    import pytesseract
    from PIL import Image

    settings = get_settings()
    lang = lang or settings.ocr_lang
    try:
        img = Image.open(io.BytesIO(data))
        img = preprocess_for_ocr(img)
    except Exception as exc:  # noqa: BLE001
        raise OCRError(f"Khong the mo/anh xu ly anh: {exc}", reason="image_open_failed", http_status=422)

    try:
        text = pytesseract.image_to_string(img, lang=lang)
    except Exception:
        # fallback ve eng neu thieu goi ngon ngu vie
        logger.warning("ocr lang fallback to eng", extra={"context": {"lang": lang}})
        text = pytesseract.image_to_string(img, lang="eng")
    return text.strip()


def ocr_pdf_bytes(data: bytes, lang: Optional[str] = None, dpi: int = 220, max_pages: int = 15) -> str:
    """OCR PDF scan: render tung trang ra anh bang PyMuPDF roi OCR."""
    if not tesseract_available():
        raise OCRError("Tesseract chua duoc cai dat tren may chu", reason="tesseract_not_installed", http_status=503)
    import fitz  # PyMuPDF
    import pytesseract
    from PIL import Image

    settings = get_settings()
    lang = lang or settings.ocr_lang
    out = []
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise OCRError(f"Khong the mo PDF de OCR: {exc}", reason="pdf_open_failed", http_status=422)

    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    for page_index in range(min(len(doc), max_pages)):
        page = doc[page_index]
        pix = page.get_pixmap(matrix=matrix)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img = preprocess_for_ocr(img)
        try:
            page_text = pytesseract.image_to_string(img, lang=lang)
        except Exception:
            page_text = pytesseract.image_to_string(img, lang="eng")
        out.append(page_text.strip())
    doc.close()
    return "\n\n".join(t for t in out if t).strip()
