"""Test node 'compose' (cuoi graph): goi LLM viet cau tra loi tu nhien tu result.

- Co result + LLM co chat() -> envelope.answer la doan van.
- LLM khong co chat() / loi -> compose BO QUA an toan (answer rong, status van ok).
"""
from __future__ import annotations

from app.agents.graph import run_task
from app.schemas.job import JobSearchHit


class LLMWithChat:
    def chat_json(self, msgs, **kw):
        return {"ats_score": 85, "seniority": "Mid", "key_skills": ["Python", "SQL"]}
    def chat(self, msgs, **kw):
        return "CV của bạn khá mạnh: đạt 85 điểm ATS, nổi bật ở Python và SQL."


class LLMNoChat:
    def chat_json(self, msgs, **kw):
        return {"ats_score": 80, "seniority": "Mid", "key_skills": []}
    # KHONG co chat() -> compose phai bo qua an toan


class LLMChatRaises:
    def chat_json(self, msgs, **kw):
        return {"ats_score": 70, "seniority": "Junior", "key_skills": []}
    def chat(self, msgs, **kw):
        raise RuntimeError("LLM down")


class FakeJS:
    def ensure_index(self): pass
    def search(self, q, top_k=None):
        return [JobSearchHit(job_id="j1", title="DE", company="C", score=0.8)]


def test_compose_writes_answer():
    env = run_task("cv_analysis", LLMWithChat(), FakeJS(), 0, cv_text="Python SQL")
    assert env["status"] == "ok"
    assert env["answer"] and "ATS" in env["answer"]


def test_compose_skipped_when_no_chat():
    env = run_task("cv_analysis", LLMNoChat(), FakeJS(), 0, cv_text="Python SQL")
    assert env["status"] == "ok"        # luong khong vo
    assert env["answer"] == ""          # khong co answer nhung khong loi


def test_compose_skipped_on_error():
    env = run_task("cv_analysis", LLMChatRaises(), FakeJS(), 0, cv_text="Python SQL")
    assert env["status"] == "ok"
    assert env["answer"] == ""          # loi chat() -> bo qua, khong lam hong


def test_compose_not_run_for_no_candidates():
    # job_matching khong co viec -> no_candidates -> compose khong viet answer
    env = run_task("job_matching", LLMWithChat(),
                   type("JS", (), {"ensure_index": lambda s: None, "search": lambda s, q, top_k=None: []})(),
                   0, cv_text="Python")
    assert env["status"] == "no_candidates"
    assert env.get("answer", "") == ""
