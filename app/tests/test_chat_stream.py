"""Test endpoint /chat/stream — doc cac su kien SSE, dung FakeOrchestrator (offline)."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.api.auth import require_admin
from app.main import app


class FakeOrch:
    """Gia lap run_chat_stream: phat vai step roi result."""
    def run_chat_stream(self, message, **kwargs):
        yield {"type": "step", "label": "Đang phân tích yêu cầu..."}
        yield {"type": "step", "label": "Đã xác định: Phân tích CV"}
        yield {"type": "result", "task": "cv_analysis",
               "data": {"status": "ok", "result": {"ats_score": 80, "seniority": "Mid", "key_skills": ["Python"]},
                        "validation": {"valid": True, "confidence": 0.9}}}


class FakeJobOrch:
    """Gia lap job_matching: phat candidates TRUOC result."""
    def run_chat_stream(self, message, **kwargs):
        yield {"type": "step", "label": "Đã tìm thấy 3 việc làm"}
        yield {"type": "candidates", "task": "job_matching",
               "items": [{"job_id": "j1", "title": "DE", "company": "C", "score": 0.8}]}
        yield {"type": "step", "label": "Đang chấm điểm..."}
        yield {"type": "result", "task": "job_matching",
               "data": {"status": "ok", "retrieved": [{"job_id": "j1", "title": "DE", "company": "C", "score": 0.8}],
                        "result": {"summary": "s", "matches": [{"job_id": "j1", "compatibility_score": 90}]}}}


@pytest.fixture
def client():
    app.dependency_overrides = {require_admin: lambda: "admin", deps.get_orchestrator: lambda: FakeOrch()}
    with TestClient(app) as c:
        yield c
    app.dependency_overrides = {}


def _parse_sse(text):
    events = []
    for block in text.strip().split("\n\n"):
        for line in block.splitlines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:].strip()))
    return events


def test_chat_stream_emits_steps_then_result(client):
    r = client.post("/chat/stream", data={"message": "phan tich CV nay"})
    assert r.status_code == 200
    assert "text/event-stream" in r.headers["content-type"]
    events = _parse_sse(r.text)
    types = [e["type"] for e in events]
    assert types.count("step") >= 2          # co nhieu buoc tien trinh
    assert types[-1] == "result"             # ket thuc bang result
    result = events[-1]
    assert result["task"] == "cv_analysis"
    assert result["data"]["result"]["ats_score"] == 80


def test_chat_stream_requires_input(client):
    r = client.post("/chat/stream", data={})
    assert r.status_code == 200
    events = _parse_sse(r.text)
    assert events[-1]["type"] == "error"


def test_chat_stream_blocked_without_auth():
    # KHONG override auth
    app.dependency_overrides = {deps.get_orchestrator: lambda: FakeOrch()}
    with TestClient(app) as c:
        r = c.post("/chat/stream", data={"message": "x"})
    app.dependency_overrides = {}
    assert r.status_code == 401


def test_job_matching_candidates_before_result():
    """Su kien 'candidates' (viec lam) phai ve TRUOC 'result' -> UI hien som."""
    app.dependency_overrides = {require_admin: lambda: "admin", deps.get_orchestrator: lambda: FakeJobOrch()}
    with TestClient(app) as c:
        r = c.post("/chat/stream", data={"message": "tim viec data engineer"})
    app.dependency_overrides = {}
    events = _parse_sse(r.text)
    types = [e["type"] for e in events]
    assert "candidates" in types
    assert "result" in types
    assert types.index("candidates") < types.index("result")   # candidates SOM hon result
    cand = next(e for e in events if e["type"] == "candidates")
    assert len(cand["items"]) >= 1
