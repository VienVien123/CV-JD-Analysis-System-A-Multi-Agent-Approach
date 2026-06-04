"""Jobs endpoints: match CV voi jobs, semantic search, refresh index."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.agents.orchestrator import Orchestrator
from app.api.auth import require_admin
from app.api.deps import get_job_service, get_orchestrator
from app.api.io_utils import read_text_input
from app.db.sqlite import save_history
from app.schemas.api import JobSearchRequest, RefreshJobsRequest
from app.schemas.common import ok
from app.services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["jobs"], dependencies=[Depends(require_admin)])


@router.post("/match-cv")
async def match_cv(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    top_k: Optional[int] = Form(None),
    orch: Orchestrator = Depends(get_orchestrator),
) -> dict:
    """Retrieval Top-K (embedding) + reasoning (LLM) -> xep hang job phu hop CV."""
    cv_text, parse = await read_text_input(file, text, field="cv")
    result = orch.match_cv_to_jobs(cv_text, top_k=top_k)
    save_history("job_matching", cv_text, result)
    meta = {"parse": parse.model_dump() if parse else None}
    return ok(result, meta=meta)


@router.post("/search")
def search_jobs(body: JobSearchRequest, svc: JobService = Depends(get_job_service)) -> dict:
    """Semantic search thuan (chi embedding, khong goi LLM)."""
    svc.ensure_index()
    hits = svc.search(body.query, top_k=body.top_k)
    return ok([h.model_dump() for h in hits], meta={"count": len(hits), "query": body.query})


@router.post("/refresh")
def refresh_jobs(body: RefreshJobsRequest, svc: JobService = Depends(get_job_service)) -> dict:
    """Admin: crawl jobs moi tu cac nguon -> luu -> index vao vector DB."""
    n = svc.refresh(keyword=body.keyword, sources=body.sources, pages=body.pages)
    return ok({"crawled_indexed": n, "total_in_db": svc.store.count(), "keyword": body.keyword})
