"""Unit test quality check — quyet dinh OCR fallback."""
from __future__ import annotations

from app.parsers.quality import assess


def test_good_text_passes():
    text = ("Nguyen Van A email a@gmail.com phone 0901234567 "
            "skills python java experience 5 nam education university "
            "ky nang kinh nghiem hoc van " * 3)
    q = assess(text)
    assert q.ok is True
    assert q.char_count > 120
    assert len(q.keyword_hits) >= 1


def test_too_short_fails():
    q = assess("xin chao")
    assert q.ok is False
    assert "text_too_short" in q.reasons


def test_empty_fails():
    q = assess("")
    assert q.ok is False
    assert q.char_count == 0


def test_garbage_low_alpha_ratio():
    q = assess("@#$%^&*()_+=-{}[]|\\<>?/~`" * 20)
    assert q.ok is False
    assert "low_alpha_ratio" in q.reasons


def test_missing_keywords():
    # van ban du dai, du chu, nhung khong co keyword CV co ban
    q = assess("con meo ngoi tren tham xanh va nhin ra cua so buoi sang " * 6)
    assert "missing_basic_keywords" in q.reasons
