"""JD endpoint: phan tich Job Description."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.agents.orchestrator import Orchestrator
from app.api.auth import require_admin
from app.api.deps import get_orchestrator
from app.api.io_utils import read_text_input
from app.db.sqlite import save_history
from app.schemas.common import ok

router = APIRouter(prefix="/jd", tags=["jd"], dependencies=[Depends(require_admin)])


@router.post("/analyze")
async def analyze_jd(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    orch: Orchestrator = Depends(get_orchestrator),
) -> dict:
    jd_text, parse = await read_text_input(file, text, field="jd")
    result = orch.analyze_jd(jd_text)
    save_history("jd", jd_text, result)
    meta = {"parse": parse.model_dump() if parse else None}
    return ok(result, meta=meta)
