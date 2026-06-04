"""Test SQLite lich su: save -> list -> get. Dung DB tam (tmp_path)."""
from __future__ import annotations

import pytest

from app.db import sqlite
from app.utils.config import get_settings


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """Tro sqlite_path sang file tam roi init_db."""
    db_file = tmp_path / "test_app.db"
    monkeypatch.setattr(get_settings(), "sqlite_path", db_file)
    sqlite.init_db()
    return db_file


def _fake_cv_envelope():
    return {
        "status": "ok", "attempts": 1,
        "result": {"ats_score": 85, "seniority": "Mid", "key_skills": ["Python"]},
        "validation": {"valid": True, "confidence": 0.9},
    }


def test_save_and_list(tmp_db):
    new_id = sqlite.save_history("cv", "CV text mau", _fake_cv_envelope())
    assert new_id > 0

    items = sqlite.list_analyses()
    assert len(items) == 1
    row = items[0]
    assert row["kind"] == "cv"
    assert row["status"] == "ok"
    assert "ATS 85" in row["title"]
    assert row["kind_label"] == "Phan tich CV"


def test_get_detail_parses_json(tmp_db):
    new_id = sqlite.save_history("cv", "CV text", _fake_cv_envelope())
    item = sqlite.get_analysis(new_id)
    assert item is not None
    assert item["kind"] == "cv"
    # result_json da duoc parse thanh dict
    assert item["result_json"]["result"]["ats_score"] == 85
    assert item["result_json"]["validation"]["valid"] is True


def test_list_filter_by_kind(tmp_db):
    sqlite.save_history("cv", "x", _fake_cv_envelope())
    sqlite.save_history("jd", "y", {"status": "ok", "result": {"title": "BE", "difficulty": "Hard"}})
    cvs = sqlite.list_analyses(kind="cv")
    jds = sqlite.list_analyses(kind="jd")
    assert len(cvs) == 1 and cvs[0]["kind"] == "cv"
    assert len(jds) == 1 and jds[0]["kind"] == "jd"


def test_get_missing_returns_none(tmp_db):
    assert sqlite.get_analysis(99999) is None


def test_save_history_never_raises(tmp_db, monkeypatch):
    # neu DB loi, save_history phai nuot loi (tra 0), khong lam hong nghiep vu
    def boom(*a, **k):
        raise RuntimeError("db down")
    monkeypatch.setattr(sqlite, "_connect", boom)
    assert sqlite.save_history("cv", "x", _fake_cv_envelope()) == 0
