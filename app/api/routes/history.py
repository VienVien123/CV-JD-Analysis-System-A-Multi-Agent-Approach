"""History endpoints: xem lai cac lan phan tich CV/JD/match da luu (SQLite)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends

from app.api.auth import require_admin
from app.db import sqlite
from app.schemas.common import ok
from app.utils.errors import AppError, Stage

router = APIRouter(prefix="/history", tags=["history"])


@router.get("")
def list_history(kind: Optional[str] = None, limit: int = 50, _: str = Depends(require_admin)) -> dict:
    items = sqlite.list_analyses(kind=kind, limit=limit)
    return ok(items, meta={"count": len(items)})


@router.get("/{analysis_id}")
def get_history(analysis_id: int, _: str = Depends(require_admin)) -> dict:
    item = sqlite.get_analysis(analysis_id)
    if item is None:
        raise AppError(Stage.UPLOAD, "not_found", "Khong tim thay ban ghi", http_status=404)
    return ok(item)
