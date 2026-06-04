"""Schema cho ket qua parse tai lieu."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class QualityReport(BaseModel):
    ok: bool
    char_count: int
    word_count: int
    alpha_ratio: float          # ty le ky tu chu/tong (phat hien text rac)
    keyword_hits: List[str]     # cac keyword co ban tim thay
    reasons: List[str]          # ly do neu khong dat (de quyet dinh OCR fallback)


class ParseResult(BaseModel):
    text: str
    method: str                 # "text" (parse truc tiep) | "ocr" (fallback)
    file_type: str              # pdf | docx | image | txt
    page_count: int = 0
    char_count: int = 0
    quality: Optional[QualityReport] = None
    ocr_used: bool = False
    notes: List[str] = []
