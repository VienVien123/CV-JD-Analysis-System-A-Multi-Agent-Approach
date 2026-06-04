"""Upload file + parse file."""
from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.auth import require_admin
from app.api.deps import get_parser_service
from app.schemas.common import ok
from app.utils.config import get_settings
from app.utils.errors import AppError, Stage
from app.utils.logging_config import get_logger

router = APIRouter(tags=["files"], dependencies=[Depends(require_admin)])
logger = get_logger("app")


@router.post("/files/upload")
async def upload_file(file: UploadFile = File(...)) -> dict:
    """Luu file vao storage/uploads, tra ve file_id de dung lai."""
    settings = get_settings()
    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise AppError(Stage.UPLOAD, "file_too_large",
                       f"File vuot qua {settings.max_upload_mb}MB", http_status=413)
    if not data:
        raise AppError(Stage.UPLOAD, "empty_file", "File rong", http_status=400)

    ext = Path(file.filename or "").suffix
    file_id = f"{uuid.uuid4().hex}{ext}"
    dest = settings.upload_path / file_id
    with open(dest, "wb") as f:
        f.write(data)
    logger.info("file uploaded", extra={"context": {"file_id": file_id, "size": len(data),
                                                    "orig": file.filename}})
    return ok({"file_id": file_id, "filename": file.filename, "size": len(data)})


@router.post("/parser/parse")
async def parse_file(file: UploadFile = File(...)) -> dict:
    """Parse text tu file (co OCR fallback). Tra ve ParseResult."""
    data = await file.read()
    if not data:
        raise AppError(Stage.UPLOAD, "empty_file", "File rong", http_status=400)
    result = get_parser_service().parse(data, file.filename or "upload.bin")
    return ok(result.model_dump())
