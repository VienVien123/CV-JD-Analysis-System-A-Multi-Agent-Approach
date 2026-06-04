"""Test node 'route' trong LangGraph: phan loai y dinh + phan nhanh dung.

Router gio la NODE trong graph (khong con nam ngoai orchestrator). Test nay
xac nhan luong di qua graph cho ket qua dung voi tung y dinh.
"""
from __future__ import annotations

from app.agents.orchestrator import Orchestrator
from app.schemas.job import JobSearchHit


class FakeLLM:
    """LLM gia: router tra `task`; cac agent tra output toi thieu hop le."""
    def __init__(self, task):
        self.task = task

    def chat_json(self, msgs, **kw):
        sys = msgs[0]["content"]
        if "dinh tuyen" in sys:                         # router node
            return {"task": self.task, "reason": "test", "reply": "Mình giúp gì cho bạn?"}
        if "co van huong nghiep" in sys:                # job matching agent
            return {"summary": "s", "career_fit": "f",
                    "matches": [{"job_id": "job_0", "title": "DE", "company": "C",
                                 "compatibility_score": 90, "reasons": ["r"], "missing_skills": [], "link": ""}]}
        return {"ats_score": 80, "seniority": "Mid", "key_skills": ["Python"]}


class FakeJS:
    def ensure_index(self): pass
    def search(self, q, top_k=None):
        return [JobSearchHit(job_id=f"job_{i}", title=f"J{i}", company="C", score=0.9 - i * 0.05)
                for i in range(8)]


def _types(task, message, file_bytes=None, jd_text=""):
    orch = Orchestrator(llm=FakeLLM(task), job_service=FakeJS())
    return [e["type"] for e in orch.run_chat_stream(
        message, file_bytes=file_bytes, file_name="cv.txt", jd_text=jd_text)]


def test_route_chitchat_returns_result():
    types = _types("chitchat", "chào bạn")
    assert types[-1] == "result"


def test_route_missing_cv_returns_error():
    # router noi cv_analysis nhung khong dinh kem file -> node route bao thieu CV
    types = _types("cv_analysis", "phân tích CV của tôi")
    assert types[-1] == "error"


def test_route_job_matching_emits_candidates_before_result():
    orch = Orchestrator(llm=FakeLLM("job_matching"), job_service=FakeJS())
    events = list(orch.run_chat_stream("tìm việc data engineer"))
    types = [e["type"] for e in events]
    assert "candidates" in types
    assert types.index("candidates") < types.index("result")


def test_route_cv_analysis_with_file_runs():
    types = _types("cv_analysis", "phân tích giúp tôi",
                   file_bytes=b"Python SQL 3 nam kinh nghiem email a@b.com experience education")
    assert types[-1] == "result"
    assert "error" not in types


def test_route_job_matching_mention_cv_without_file_errors():
    types = _types("job_matching", "tìm việc hợp CV của tôi")
    assert types[-1] == "error"


def test_route_cv_jd_match_with_both_files():
    # co ca CV (file) lan JD (dan text) -> node route chon cv_jd_match, khong can router
    types = _types("chitchat", "so khớp",
                   file_bytes=b"CV Python SQL email a@b.com experience education",
                   jd_text="JD Python Senior 3 nam kinh nghiem")
    assert types[-1] == "result"
