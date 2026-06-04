"""Unit test parser + OCR fallback. Bao gom CASE 1, 2, 3 cua spec."""
from __future__ import annotations

import pytest

from app.parsers import ocr
from app.parsers.service import ParserService
from app.utils.errors import AppError, UnsupportedFileError


@pytest.fixture
def parser() -> ParserService:
    return ParserService()


def test_case1_normal_pdf_no_ocr(parser, cv_pdf_bytes):
    """CASE 1: CV PDF binh thuong -> parse thanh cong, KHONG OCR."""
    result = parser.parse(cv_pdf_bytes, "cv_normal.pdf")
    assert result.method == "text"
    assert result.ocr_used is False
    assert result.file_type == "pdf"
    assert result.char_count > 100
    assert result.quality.ok is True
    assert "email" in result.quality.keyword_hits


def test_docx_parse(parser, cv_docx_bytes):
    result = parser.parse(cv_docx_bytes, "cv.docx")
    assert result.method == "text"
    assert result.file_type == "docx"
    assert "Java" in result.text or "Spring" in result.text


def test_unsupported_type(parser):
    with pytest.raises(UnsupportedFileError):
        parser.parse(b"abc", "data.xyz")


def test_txt_parse(parser):
    text = "skills python email a@b.com experience 5 nam education university " * 5
    result = parser.parse(text.encode(), "note.txt")
    assert result.file_type == "txt"
    assert result.char_count > 0


@pytest.mark.skipif(not ocr.tesseract_available(), reason="tesseract chua cai")
def test_case2_scanned_pdf_ocr_fallback(parser, scanned_pdf_bytes):
    """CASE 2: PDF scan -> OCR fallback (chi chay khi co tesseract)."""
    result = parser.parse(scanned_pdf_bytes, "cv_scanned.pdf")
    assert result.ocr_used is True
    assert result.method == "ocr"


def test_case3_ocr_fail_structured_error(parser, scanned_pdf_bytes):
    """CASE 3: PDF scan + OCR khong dung duoc -> structured error, KHONG crash."""
    if ocr.tesseract_available():
        pytest.skip("co tesseract -> CASE 3 khong ap dung (se OCR thanh cong)")
    with pytest.raises(AppError) as exc:
        parser.parse(scanned_pdf_bytes, "cv_scanned.pdf")
    assert exc.value.stage == "ocr"
    # structured error co du field theo spec muc 7
    body = exc.value.to_dict("cid-1")
    assert body["status"] == "error"
    assert body["stage"] == "ocr"
    assert "reason" in body and "message" in body
