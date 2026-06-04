"""Tien ich doc input cho API: tu UploadFile (parse + OCR fallback) hoac text."""
from __future__ import annotations

from typing import Optional, Tuple

from fastapi import UploadFile

from app.api.deps import get_parser_service
from app.schemas.parse import ParseResult
from app.utils.config import get_settings
from app.utils.errors import AppError, Stage


async def read_upload(file: Optional[UploadFile]) -> Tuple[Optional[bytes], str]:
    """Doc raw bytes tu UploadFile (async) + check size/empty. Tra (bytes|None, filename).

    Dung cho luong chat: parse thuc su nam trong node `parse` cua LangGraph.
    """
    if file is None or not file.filename:
        return None, ""
    data = await file.read()
    settings = get_settings()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise AppError(Stage.UPLOAD, "file_too_large",
                       f"File vuot qua {settings.max_upload_mb}MB", http_status=413)
    if not data:
        raise AppError(Stage.UPLOAD, "empty_file", "File rong", http_status=400)
    return data, file.filename


async def read_text_input(
    file: Optional[UploadFile], text: Optional[str], field: str = "input"
) -> Tuple[str, Optional[ParseResult]]:
    """Tra ve (text, parse_result|None). Uu tien file neu co; neu khong dung text."""
    if file is not None and file.filename:
        data = await file.read()
        settings = get_settings()
        max_bytes = settings.max_upload_mb * 1024 * 1024
        if len(data) > max_bytes:
            raise AppError(Stage.UPLOAD, "file_too_large",
                           f"File vuot qua {settings.max_upload_mb}MB", http_status=413)
        if not data:
            raise AppError(Stage.UPLOAD, "empty_file", "File rong", http_status=400)
        result = get_parser_service().parse(data, file.filename)
        return result.text, result

    if text and text.strip():
        return text.strip(), None

    raise AppError(Stage.UPLOAD, "missing_input",
                   f"Can cung cap '{field}' (file upload hoac text)", http_status=400)
