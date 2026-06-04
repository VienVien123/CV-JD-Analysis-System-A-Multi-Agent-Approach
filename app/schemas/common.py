"""Response envelope chuan theo rule API cua cong ty.

Success: { "success": true, "data": {...}, "meta": {...} }
Error:   { "success": false, "error": { code, message, details } }
"""
from __future__ import annotations

from typing import Any, Optional


def ok(data: Any, meta: Optional[dict] = None) -> dict:
    body: dict = {"success": True, "data": data}
    if meta is not None:
        body["meta"] = meta
    return body


def fail(code: str, message: str, correlation_id: Optional[str] = None, details: Any = None) -> dict:
    err: dict = {"code": code, "message": message}
    if correlation_id:
        err["correlationId"] = correlation_id
    if details is not None:
        err["details"] = details
    return {"success": False, "error": err}
