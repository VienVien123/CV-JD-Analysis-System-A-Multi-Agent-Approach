"""CV endpoints: phan tich CV, so khop CV voi JD."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.agents.orchestrator import Orchestrator
from app.api.auth import require_admin
from app.api.deps import get_orchestrator
from app.api.io_utils import read_text_input
from app.db.sqlite import save_history
from app.schemas.common import ok

router = APIRouter(prefix="/cv", tags=["cv"], dependencies=[Depends(require_admin)])


@router.post("/analyze")
async def analyze_cv(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    orch: Orchestrator = Depends(get_orchestrator),
) -> dict:
    cv_text, parse = await read_text_input(file, text, field="cv")
    result = orch.analyze_cv(cv_text)
    save_history("cv", cv_text, result)
    meta = {"parse": parse.model_dump() if parse else None}
    return ok(result, meta=meta)


@router.post("/compare-jd")
async def compare_cv_jd(
    cv_file: Optional[UploadFile] = File(None),
    cv_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
    jd_text: Optional[str] = Form(None),
    orch: Orchestrator = Depends(get_orchestrator),
) -> dict:
    cv, cv_parse = await read_text_input(cv_file, cv_text, field="cv")
    jd, jd_parse = await read_text_input(jd_file, jd_text, field="jd")
    result = orch.compare_cv_jd(cv, jd)
    save_history("cv_jd_match", f"CV:\n{cv}\n\nJD:\n{jd}", result)
    meta = {
        "cv_parse": cv_parse.model_dump() if cv_parse else None,
        "jd_parse": jd_parse.model_dump() if jd_parse else None,
    }
    return ok(result, meta=meta)
