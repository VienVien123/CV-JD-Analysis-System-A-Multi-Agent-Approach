"""Test router phan loai y dinh — dung FakeLLM tra tung nhan (offline)."""
from __future__ import annotations

from app.agents.router import route_intent
from app.schemas.agents import RouteDecision


class FakeRouterLLM:
    def __init__(self, task, reply=""):
        self.task = task
        self.reply = reply

    def chat_json(self, messages, **kw):
        return {"task": self.task, "reason": "test", "reply": self.reply}


def test_route_cv():
    d = route_intent("phan tich CV nay", has_file=True, llm=FakeRouterLLM("cv_analysis"))
    assert isinstance(d, RouteDecision)
    assert d.task == "cv_analysis"


def test_route_job_matching():
    d = route_intent("tim viec cho toi", has_file=False, llm=FakeRouterLLM("job_matching"))
    assert d.task == "job_matching"


def test_route_jd():
    d = route_intent("JD nay yeu cau gi", has_file=False, llm=FakeRouterLLM("jd_analysis"))
    assert d.task == "jd_analysis"


def test_route_chitchat_keeps_reply():
    d = route_intent("chao ban", has_file=False, llm=FakeRouterLLM("chitchat", reply="Chao ban!"))
    assert d.task == "chitchat"
    assert d.reply == "Chao ban!"


def test_route_invalid_task_falls_back_chitchat():
    d = route_intent("abc", has_file=False, llm=FakeRouterLLM("nonsense_task"))
    assert d.task == "chitchat"


def test_route_llm_error_falls_back():
    class BoomLLM:
        def chat_json(self, *a, **k): raise RuntimeError("llm down")
    d = route_intent("xyz", has_file=False, llm=BoomLLM())
    assert d.task == "chitchat"
    assert d.reply  # co cau goi y mac dinh
