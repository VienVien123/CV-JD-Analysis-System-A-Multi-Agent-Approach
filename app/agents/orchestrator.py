"""Orchestrator — facade mong cho API. Logic that nam trong LangGraph (graph.py).

Giu cac method analyze_cv / analyze_jd / compare_cv_jd / match_cv_to_jobs / run.
"""
from __future__ import annotations

from typing import Any, Dict, Iterator, Optional

from app.agents.graph import run_task, stream_task
from app.db.sqlite import save_history
from app.llm.client import LLMClient
from app.services.job_service import JobService
from app.utils.config import get_settings
from app.utils.errors import AppError, Stage
from app.utils.logging_config import get_logger
# re-export de tuong thich (logic da chuyen vao node route cua graph)
from app.agents.router import _needs_cv

logger = get_logger("agent")

__all__ = ["Orchestrator", "_needs_cv", "TASK_KIND"]

# tac vu -> kind luu lich su
TASK_KIND = {
    "cv_analysis": "cv", "jd_analysis": "jd",
    "job_matching": "job_matching", "cv_jd_match": "cv_jd_match",
}

# thong bao thieu CV (dung chung)
_MISSING_CV_MSG = "Bạn chưa gửi CV. Hãy đính kèm file CV (PDF/DOCX) hoặc dán nội dung CV rồi thử lại nhé."


class Orchestrator:
    def __init__(self, llm: Optional[LLMClient] = None, job_service: Optional[JobService] = None,
                 parser=None) -> None:
        self.llm = llm or LLMClient()
        self.job_service = job_service or JobService()
        if parser is None:
            from app.parsers.service import ParserService
            parser = ParserService()
        self.parser = parser
        self.max_retry = get_settings().orchestrator_max_retry

    def _run(self, task: str, **inputs) -> Dict[str, Any]:
        env = run_task(task, self.llm, self.job_service, self.max_retry, **inputs)
        env.pop("input_text", None)        # chi dung noi bo, khong tra ra client
        if env["status"] == "failed":
            raise AppError(Stage.ORCHESTRATOR, "all_attempts_failed",
                           "Khong tao duoc ket qua sau nhieu lan thu",
                           details={"limitations": env.get("limitations", [])})
        return env

    def analyze_cv(self, cv_text: str) -> Dict[str, Any]:
        return self._run("cv_analysis", cv_text=cv_text)

    def analyze_jd(self, jd_text: str) -> Dict[str, Any]:
        return self._run("jd_analysis", jd_text=jd_text)

    def compare_cv_jd(self, cv_text: str, jd_text: str) -> Dict[str, Any]:
        return self._run("cv_jd_match", cv_text=cv_text, jd_text=jd_text)

    def match_cv_to_jobs(self, cv_text: str, top_k: Optional[int] = None,
                         query: Optional[str] = None) -> Dict[str, Any]:
        return self._run("job_matching", cv_text=cv_text, top_k=top_k, query=query)

    def run(self, cv_text: Optional[str] = None, jd_text: Optional[str] = None,
            query: Optional[str] = None, top_k: Optional[int] = None) -> Dict[str, Any]:
        out: Dict[str, Any] = {"ran": [], "results": {}}
        if cv_text:
            out["results"]["cv"] = self.analyze_cv(cv_text)
            out["ran"].append("cv_agent")
        if jd_text:
            out["results"]["jd"] = self.analyze_jd(jd_text)
            out["ran"].append("jd_agent")
        if cv_text and jd_text:
            out["results"]["cv_jd_match"] = self.compare_cv_jd(cv_text, jd_text)
            out["ran"].append("cv_jd_match")
        if cv_text or query:
            out["results"]["job_matching"] = self.match_cv_to_jobs(cv_text or query or "", top_k=top_k, query=query)
            out["ran"].append("job_matching_agent")
        if not out["ran"]:
            raise AppError(Stage.ORCHESTRATOR, "no_input",
                           "Can cung cap it nhat CV, JD hoac query", http_status=400)
        return out

    # ===================== Chat streaming (SSE) =====================
    def run_chat_stream(self, message: str, file_bytes: Optional[bytes] = None, file_name: str = "",
                        jd_bytes: Optional[bytes] = None, jd_name: str = "", jd_text: str = "",
                        top_k: Optional[int] = None) -> Iterator[Dict[str, Any]]:
        """Driver mong: day input (raw bytes) vao graph. Node `parse` doc tai lieu,
        node `route` dinh tuyen — TOAN BO trong graph. KHONG raise — loi -> su kien error.
        """
        try:
            inputs = {"message": message, "file_bytes": file_bytes, "file_name": file_name,
                      "jd_bytes": jd_bytes, "jd_name": jd_name, "jd_text": jd_text, "top_k": top_k}
            envelope: Optional[Dict[str, Any]] = None
            for kind, payload in stream_task("", self.llm, self.job_service, self.max_retry,
                                             parser=self.parser, **inputs):
                if kind == "step":
                    yield {"type": "step", "label": payload}
                elif kind == "candidates":
                    yield {"type": "candidates", "task": "job_matching", "items": payload}
                elif kind == "result":
                    envelope = payload

            if not envelope:
                yield {"type": "error", "message": "Chưa tạo được kết quả, vui lòng thử lại."}
                return

            task = envelope.get("task", "")
            status = envelope.get("status")

            # cac nhanh da quyet trong graph (node parse/route)
            if status == "parse_error":
                yield {"type": "error", "message": "Không đọc được nội dung tài liệu. Hãy thử file khác hoặc dán nội dung."}
                return
            if status == "missing_cv":
                yield {"type": "error", "message": _MISSING_CV_MSG}
                return
            if status == "chitchat":
                yield {"type": "result", "task": "chitchat", "data": envelope.get("result") or {}}
                return
            if status == "failed":
                yield {"type": "error", "message": "Chưa tạo được kết quả, vui lòng thử lại."}
                return

            # tac vu nghiep vu thanh cong -> luu lich su
            hist_input = envelope.pop("input_text", "") or message
            save_history(TASK_KIND.get(task, task), hist_input, envelope)
            yield {"type": "step", "label": "Đã lưu vào lịch sử"}
            yield {"type": "result", "task": task, "data": envelope}
        except Exception as exc:  # noqa: BLE001 — stream khong duoc crash giua chung
            logger.error("chat stream error", exc_info=exc)
            yield {"type": "error", "message": "Lỗi hệ thống, vui lòng thử lại sau."}
