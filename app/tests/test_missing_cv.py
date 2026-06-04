"""Test validate thieu CV: bao loi khi user noi 've CV cua toi' ma chua dinh kem."""
from __future__ import annotations

from app.agents.orchestrator import Orchestrator, _needs_cv


class FakeLLM:
    def __init__(self, task): self.task = task
    def chat_json(self, msgs, **kw):
        if "dinh tuyen" in msgs[0]["content"]:
            return {"task": self.task, "reason": "x", "reply": ""}
        return {"ats_score": 70, "seniority": "Mid", "key_skills": []}


class FakeJS:
    def ensure_index(self): pass
    def search(self, q, top_k=None):
        from app.schemas.job import JobSearchHit
        return [JobSearchHit(job_id="j1", title="DE", company="C", score=0.8)]


def _events(task, message, file_bytes=None):
    orch = Orchestrator(llm=FakeLLM(task), job_service=FakeJS())
    return list(orch.run_chat_stream(message, file_bytes=file_bytes, file_name="cv.txt"))


# --- unit: _needs_cv ---
def test_needs_cv_cv_analysis():
    assert _needs_cv("cv_analysis", "bat ky") is True

def test_needs_cv_job_matching_mentions_cv():
    assert _needs_cv("job_matching", "tim viec hop CV cua toi") is True

def test_needs_cv_job_matching_no_mention():
    assert _needs_cv("job_matching", "tim viec data engineer python") is False


# --- integration: luong stream ---
def test_cv_analysis_without_file_errors():
    events = _events("cv_analysis", "phan tich CV cua toi")  # khong file
    assert events[-1]["type"] == "error"
    assert "chưa gửi CV" in events[-1]["message"]

def test_job_matching_mention_cv_without_file_errors():
    events = _events("job_matching", "tim viec hop CV cua toi")  # khong file
    assert any(e["type"] == "error" for e in events)

def test_job_matching_skill_query_runs():
    # "tim viec data engineer" khong nhac CV -> chay binh thuong (co candidates)
    events = _events("job_matching", "tim viec data engineer python")
    assert any(e["type"] == "candidates" for e in events)
    assert not any(e["type"] == "error" for e in events)

def test_cv_analysis_with_file_runs():
    events = _events("cv_analysis", "phan tich CV",
                     file_bytes=b"Python SQL 3 nam kinh nghiem email a@b.com experience education")
    assert any(e["type"] == "result" for e in events)
    assert not any(e["type"] == "error" for e in events)
