"""Quality check cho text da parse — quyet dinh co can OCR fallback khong.

Theo spec muc 6: text qua ngan / parse loi / nhieu ky tu rac / thieu keyword
co ban => OCR fallback.
"""
from __future__ import annotations

from typing import List

from app.schemas.parse import QualityReport

# Keyword co ban cua CV/JD (ca tieng Viet va tieng Anh)
BASIC_KEYWORDS = [
    "skill", "skills", "experience", "education", "email", "phone",
    "ky nang", "kinh nghiem", "hoc van", "trinh do", "lien he", "muc tieu",
    "responsib", "requirement", "trach nhiem", "yeu cau", "cong viec",
    "@",  # dau hieu email
]

MIN_CHARS = 120          # text ngan hon => nghi ngo parse loi
MIN_WORDS = 25
MIN_ALPHA_RATIO = 0.55   # < 55% ky tu la chu => nhieu rac
MIN_KEYWORD_HITS = 1


def _alpha_ratio(text: str) -> float:
    if not text:
        return 0.0
    # tinh ca chu cai unicode (tieng Viet co dau)
    alpha = sum(1 for ch in text if ch.isalpha())
    non_space = sum(1 for ch in text if not ch.isspace())
    return alpha / non_space if non_space else 0.0


def assess(text: str) -> QualityReport:
    text = text or ""
    char_count = len(text.strip())
    word_count = len(text.split())
    alpha_ratio = round(_alpha_ratio(text), 3)

    low = text.lower()
    hits = sorted({kw for kw in BASIC_KEYWORDS if kw in low})

    reasons: List[str] = []
    if char_count < MIN_CHARS:
        reasons.append("text_too_short")
    if word_count < MIN_WORDS:
        reasons.append("too_few_words")
    if alpha_ratio < MIN_ALPHA_RATIO:
        reasons.append("low_alpha_ratio")
    if len(hits) < MIN_KEYWORD_HITS:
        reasons.append("missing_basic_keywords")

    return QualityReport(
        ok=len(reasons) == 0,
        char_count=char_count,
        word_count=word_count,
        alpha_ratio=alpha_ratio,
        keyword_hits=hits,
        reasons=reasons,
    )
