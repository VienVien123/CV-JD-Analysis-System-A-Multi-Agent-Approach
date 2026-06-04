"""Integration test API bang TestClient. Override orchestrator = fake de tat dinh."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.api.auth import require_admin
from app.main import app


class FakeOrchestrator:
    def analyze_cv(self, cv_text):
        return {"status": "ok", "attempts": 1,
                "result": {"ats_score": 88, "seniority": "Senior", "key_skills": ["Python"]},
                "validation": {"valid": True, "confidence": 0.9, "issues": []},
                "limitations": []}

    def run(self, cv_text=None, jd_text=None, query=None, top_k=None):
        if not any([cv_text, jd_text, query]):
            from app.utils.errors import AppError, Stage
            raise AppError(Stage.ORCHESTRATOR, "no_input", "Can cung cap input", http_status=400)
        return {"ran": ["cv_agent"], "results": {"cv": self.analyze_cv(cv_text or "")}}


@pytest.fixture
def client():
    # Bo qua auth trong test API (auth duoc test rieng o test_auth.py)
    app.dependency_overrides = {require_admin: lambda: "admin"}
    with TestClient(app) as c:
        yield c
    app.dependency_overrides = {}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["success"] is True
    assert body["data"]["status"] == "healthy"
    assert body["data"]["llm_keys"] >= 0


def test_root_serves_ui(client):
    # "/" gio tra trang UI (HTML), khong con JSON
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")
    assert "AI Career Assistant" in r.text


def test_parser_parse_pdf(client, cv_pdf_bytes):
    r = client.post("/parser/parse",
                    files={"file": ("cv_normal.pdf", cv_pdf_bytes, "application/pdf")})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["method"] == "text"
    assert data["ocr_used"] is False


def test_files_upload(client, cv_pdf_bytes):
    r = client.post("/files/upload",
                    files={"file": ("cv.pdf", cv_pdf_bytes, "application/pdf")})
    assert r.status_code == 200
    assert "file_id" in r.json()["data"]


def test_cv_analyze_missing_input_structured_error(client):
    r = client.post("/cv/analyze")
    assert r.status_code == 400
    body = r.json()
    assert body["status"] == "error"
    assert body["stage"] == "upload"
    assert body["reason"] == "missing_input"
    assert body["success"] is False


def test_correlation_id_echoed(client):
    r = client.post("/jobs/search", json={"query": "test"},
                    headers={"x-correlation-id": "trace-xyz"})
    assert r.headers.get("x-correlation-id") == "trace-xyz"


def test_jobs_search_validation_error(client):
    # thieu query -> 422 validation
    r = client.post("/jobs/search", json={})
    assert r.status_code == 422
    assert r.json()["success"] is False


def test_cv_analyze_with_fake_orchestrator(client):
    app.dependency_overrides[deps.get_orchestrator] = lambda: FakeOrchestrator()
    r = client.post("/cv/analyze", data={"text": "AI Engineer Python LLM 3 nam"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["status"] == "ok"
    assert data["result"]["ats_score"] == 88


def test_agents_run_no_input(client):
    app.dependency_overrides[deps.get_orchestrator] = lambda: FakeOrchestrator()
    r = client.post("/agents/run", json={})
    assert r.status_code == 400
    assert r.json()["reason"] == "no_input"


def test_agents_run_with_input(client):
    app.dependency_overrides[deps.get_orchestrator] = lambda: FakeOrchestrator()
    r = client.post("/agents/run", json={"cv_text": "Python AI engineer"})
    assert r.status_code == 200
    assert "cv_agent" in r.json()["data"]["ran"]
