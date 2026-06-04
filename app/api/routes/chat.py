"""Chat endpoint — tro ly hop nhat: router phan loai y dinh + stream tien trinh (SSE).

Nguoi dung gui 1 tin nhan (+ tuy chon file). Server tu phan loai tac vu va
day tung buoc tien trinh ve client qua Server-Sent Events.
"""
from __future__ import annotations

import json
from typing import Iterator, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import StreamingResponse

from app.agents.orchestrator import Orchestrator
from app.api.auth import require_admin
from app.api.deps import get_orchestrator
from app.api.io_utils import read_upload

router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(require_admin)])


def _sse(event: dict) -> str:
    """Format 1 su kien theo chuan SSE."""
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


@router.post("/stream")
async def chat_stream(
    message: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    jd_file: Optional[UploadFile] = File(None),
    jd_text: Optional[str] = Form(None),
    top_k: Optional[int] = Form(None),
    orch: Orchestrator = Depends(get_orchestrator),
) -> StreamingResponse:
    # Chi DOC raw bytes (async) + check size; PARSE thuc su nam trong node `parse` cua graph.
    file_bytes, file_name, jd_bytes, jd_name = None, "", None, ""
    err: Optional[str] = None
    try:
        file_bytes, file_name = await read_upload(file)
        jd_bytes, jd_name = await read_upload(jd_file)
    except Exception as exc:  # noqa: BLE001 — loi doc file -> bao qua SSE, khong 500
        err = getattr(exc, "message", None) or "Không đọc được tài liệu đính kèm."

    msg = (message or "").strip()
    jd_txt = (jd_text or "").strip()

    def gen() -> Iterator[str]:
        if err:
            yield _sse({"type": "error", "message": err})
            return
        if not msg and not file_bytes and not jd_bytes and not jd_txt:
            yield _sse({"type": "error", "message": "Hãy nhập tin nhắn hoặc đính kèm tài liệu."})
            return
        for event in orch.run_chat_stream(msg, file_bytes=file_bytes, file_name=file_name,
                                          jd_bytes=jd_bytes, jd_name=jd_name, jd_text=jd_txt, top_k=top_k):
            yield _sse(event)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",   # tat buffer khi chay sau nginx
    })
