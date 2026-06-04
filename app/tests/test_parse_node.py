"""Test node 'parse' trong LangGraph: doc tai lieu dinh kem trong graph.

parse gio la NODE dau graph (truoc khong nam trong graph). Test xac nhan:
- file hop le -> parse OK -> chay tiep tac vu.
- file hong -> status parse_error -> event error (khong crash).
- khong file -> pass-through (dung text/khong can parse).
"""
from __future__ import annotations

from app.agents.orchestrator import Orchestrator
from app.parsers.quality import assess
from app.schemas.job import JobSearchHit
from app.schemas.parse import ParseResult
from app.utils.errors import ParseError


class FakeParser:
    def parse(self, data, filename, lang=None):
        if data == b"BAD":
            raise ParseError("hong", reason="parse_failed")
        text = data.decode("utf-8", "ignore")
        return ParseResult(text=text, method="text", file_type="pdf", page_count=1,
                           char_count=len(text), quality=assess(text), ocr_used=False, notes=[])


class FakeLLM:
    def __init__(self, task): self.task = task
    def chat_json(self, msgs, **kw):
        if "dinh tuyen" in msgs[0]["content"]:
            return {"task": self.task, "reason": "x", "reply": "hi"}
        return {"ats_score": 80, "seniority": "Mid", "key_skills": ["Python"]}


class FakeJS:
    def ensure_index(self): pass
    def search(self, q, top_k=None):
        return [JobSearchHit(job_id=f"j{i}", title=f"J{i}", company="C", score=0.8) for i in range(5)]


def _orch(task):
    return Orchestrator(llm=FakeLLM(task), job_service=FakeJS(), parser=FakeParser())


def test_parse_ok_then_runs_task():
    events = list(_orch("cv_analysis").run_chat_stream(
        "phân tích", file_bytes=b"Python SQL 4 nam email a@b.com experience education", file_name="cv.txt"))
    types = [e["type"] for e in events]
    assert "result" in types
    assert "error" not in types
    # buoc dau tien la "Dang doc tai lieu..." (node parse)
    assert events[0]["type"] == "step" and "đọc tài liệu" in events[0]["label"].lower()


def test_parse_error_emits_error():
    events = list(_orch("cv_analysis").run_chat_stream(
        "phân tích", file_bytes=b"BAD", file_name="cv.pdf"))
    assert events[-1]["type"] == "error"
    assert "tài liệu" in events[-1]["message"].lower()


def test_no_file_passthrough_runs():
    # khong file -> node parse pass-through -> job_matching chay binh thuong
    events = list(_orch("job_matching").run_chat_stream("tìm việc data engineer"))
    types = [e["type"] for e in events]
    assert "candidates" in types
    assert "result" in types
