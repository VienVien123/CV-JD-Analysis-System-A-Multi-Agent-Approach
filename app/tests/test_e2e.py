"""End-to-end test voi LLM that (OpenRouter).

Chay: RUN_LLM_TESTS=1 pytest app/tests/test_e2e.py
Mac dinh skip de CI khong ton token / khong can network.
"""
from __future__ import annotations

import pytest

from app.tests.conftest import run_llm_tests

pytestmark = [
    pytest.mark.llm,
    pytest.mark.skipif(not run_llm_tests(), reason="dat RUN_LLM_TESTS=1 de chay e2e LLM"),
]


def test_e2e_upload_parse_analyze(cv_pdf_bytes):
    """Upload CV -> parse -> CV agent -> validator -> final output."""
    from app.parsers.service import ParserService
    from app.agents.orchestrator import Orchestrator

    text = ParserService().parse(cv_pdf_bytes, "cv_normal.pdf").text
    env = Orchestrator().analyze_cv(text)
    assert env["status"] in ("ok", "ok_unvalidated", "best_effort")
    assert 0 <= env["result"]["ats_score"] <= 100


def test_e2e_full_pipeline_match(sample_cv_text):
    """CV -> embedding retrieval -> job matching agent -> validator."""
    from app.agents.orchestrator import Orchestrator

    env = Orchestrator().match_cv_to_jobs(sample_cv_text, top_k=3)
    assert env["status"] in ("ok", "ok_unvalidated", "best_effort", "no_candidates")
    if env["status"] != "no_candidates":
        assert "matches" in env["result"]


def test_e2e_api_cv_analyze(cv_pdf_bytes):
    """Goi that qua HTTP layer."""
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as client:
        r = client.post("/cv/analyze",
                        files={"file": ("cv.pdf", cv_pdf_bytes, "application/pdf")})
        assert r.status_code == 200
        assert r.json()["data"]["result"]["ats_score"] >= 0
