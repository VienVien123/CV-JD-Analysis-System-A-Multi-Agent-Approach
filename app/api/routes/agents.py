"""Agents endpoint: chay orchestrator tong (CV/JD/query tuy y)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.agents.orchestrator import Orchestrator
from app.api.auth import require_admin
from app.api.deps import get_orchestrator
from app.schemas.api import AgentsRunRequest
from app.schemas.common import ok

router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[Depends(require_admin)])


@router.post("/run")
def run_agents(body: AgentsRunRequest, orch: Orchestrator = Depends(get_orchestrator)) -> dict:
    """Dieu phoi: chay cac agent phu hop voi dau vao (cv_text / jd_text / query)."""
    result = orch.run(
        cv_text=body.cv_text, jd_text=body.jd_text, query=body.query, top_k=body.top_k
    )
    return ok(result)
