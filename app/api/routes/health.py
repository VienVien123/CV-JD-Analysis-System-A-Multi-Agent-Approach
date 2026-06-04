"""Health check — kiem tra app + cac thanh phan phu thuoc."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import get_job_service
from app.schemas.common import ok
from app.utils.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    try:
        job_count = get_job_service().store.count()
        vector_ok = True
    except Exception:  # noqa: BLE001
        job_count, vector_ok = 0, False

    return ok({
        "status": "healthy",
        "env": settings.app_env,
        "llm_keys": len(settings.openrouter_keys),
        "embedder": "onnx_minilm",
        "vector_db_ok": vector_ok,
        "indexed_jobs": job_count,
    })
