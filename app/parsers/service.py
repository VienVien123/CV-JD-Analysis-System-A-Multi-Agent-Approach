"""ParserService — dieu phoi parse + OCR fallback.

Flow (spec muc 5 & 6):
  1) Detect file type tu duoi file / content.
  2) Parse text truc tiep.
  3) Quality check. Neu dat -> tra ket qua (method="text").
  4) Neu khong dat -> OCR fallback (method="ocr").
  5) Neu OCR fail -> structured error (khong crash).
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.parsers import docx_parser, ocr, pdf_parser, quality
from app.schemas.parse import ParseResult
from app.utils.errors import ParseError, UnsupportedFileError
from app.utils.logging_config import get_logger

logger = get_logger("parser")

PDF_EXT = {".pdf"}
DOCX_EXT = {".docx", ".doc"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp"}
TXT_EXT = {".txt", ".md"}


def _detect_type(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext in PDF_EXT:
        return "pdf"
    if ext in DOCX_EXT:
        return "docx"
    if ext in IMAGE_EXT:
        return "image"
    if ext in TXT_EXT:
        return "txt"
    raise UnsupportedFileError(f"Dinh dang khong ho tro: {ext or 'unknown'}")


class ParserService:
    def parse(self, data: bytes, filename: str, lang: Optional[str] = None) -> ParseResult:
        file_type = _detect_type(filename)
        logger.info("parse start", extra={"context": {"filename": filename, "file_type": file_type, "bytes": len(data)}})

        if file_type == "image":
            return self._parse_image(data, lang)
        if file_type == "txt":
            return self._finalize(data.decode("utf-8", errors="ignore"), "text", "txt", 0, ocr_used=False)
        if file_type == "docx":
            return self._parse_docx(data)
        return self._parse_pdf(data, lang)

    # ---- DOCX ----
    def _parse_docx(self, data: bytes) -> ParseResult:
        text = docx_parser.extract_text(data)
        q = quality.assess(text)
        if not q.ok:
            # DOCX khong OCR duoc (khong phai anh) -> bao loi co cau truc neu rong han
            if q.char_count == 0:
                raise ParseError("File DOCX rong hoac khong doc duoc noi dung", reason="empty_docx")
            logger.warning("docx low quality but returned", extra={"context": {"reasons": q.reasons}})
        return self._finalize(text, "text", "docx", 0, ocr_used=False, quality=q)

    # ---- Image ----
    def _parse_image(self, data: bytes, lang: Optional[str]) -> ParseResult:
        # anh thi luon di OCR
        text = ocr.ocr_image_bytes(data, lang=lang)
        q = quality.assess(text)
        notes = [] if q.ok else ["ocr_low_quality"]
        return self._finalize(text, "ocr", "image", 0, ocr_used=True, quality=q, notes=notes)

    # ---- PDF (co OCR fallback) ----
    def _parse_pdf(self, data: bytes, lang: Optional[str]) -> ParseResult:
        text, pages = pdf_parser.extract_text(data)
        q = quality.assess(text)

        if q.ok:
            logger.info("pdf parsed by text", extra={"context": {"pages": pages, "chars": q.char_count}})
            return self._finalize(text, "text", "pdf", pages, ocr_used=False, quality=q)

        # --- OCR fallback ---
        logger.info(
            "pdf text low quality -> OCR fallback",
            extra={"context": {"reasons": q.reasons, "text_chars": q.char_count}},
        )
        ocr_text = ocr.ocr_pdf_bytes(data, lang=lang)  # raise OCRError neu fail/khong co tesseract
        ocr_q = quality.assess(ocr_text)

        if ocr_q.char_count == 0:
            from app.utils.errors import OCRError

            raise OCRError("Unable to extract text", reason="ocr_empty_result")

        notes = ["ocr_fallback_used"]
        if not ocr_q.ok:
            notes.append("ocr_low_quality")
        return self._finalize(ocr_text, "ocr", "pdf", pages, ocr_used=True, quality=ocr_q, notes=notes)

    # ---- helper ----
    def _finalize(self, text, method, file_type, pages, ocr_used, quality=None, notes=None) -> ParseResult:
        text = (text or "").strip()
        if quality is None:
            from app.parsers.quality import assess

            quality = assess(text)
        return ParseResult(
            text=text,
            method=method,
            file_type=file_type,
            page_count=pages,
            char_count=len(text),
            quality=quality,
            ocr_used=ocr_used,
            notes=notes or [],
        )
