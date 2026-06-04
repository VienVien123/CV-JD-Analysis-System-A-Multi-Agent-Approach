"""FastAPI app — AI Career Assistant.

- Correlation ID middleware (trace xuyen suot, tra ve qua header).
- Global exception handler: AppError -> structured error; loi khac -> 500 chung
  (KHONG lo stacktrace ra client). Tat ca deu log day du o server.
"""
from __future__ import annotations

import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import agents, auth, chat, cv, files, health, history, jd, jobs
from app.db.sqlite import init_db
from app.schemas.common import fail
from app.utils.errors import AppError
from app.utils.logging_config import get_logger, set_correlation_id, setup_logging

WEB_DIR = Path(__file__).resolve().parent / "web"

setup_logging()
logger = get_logger("app")

app = FastAPI(
    title="AI Career Assistant",
    description="Multi-Agent AI Career Assistant — CV/JD analysis, semantic job matching.",
    version="1.0.0",
)


@app.on_event("startup")
def _startup() -> None:
    init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    cid = request.headers.get("x-correlation-id") or uuid4().hex
    set_correlation_id(cid)
    request.state.correlation_id = cid
    started = time.time()
    try:
        response = await call_next(request)
    finally:
        set_correlation_id(None)
    response.headers["x-correlation-id"] = cid
    latency_ms = int((time.time() - started) * 1000)
    logger.info("http", extra={"context": {
        "method": request.method, "path": request.url.path, "latency_ms": latency_ms}})
    return response


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    cid = getattr(request.state, "correlation_id", None)
    # log day du o server (co the kem details)
    logger.warning("app error", extra={"context": {
        "stage": exc.stage, "reason": exc.reason, "path": request.url.path}})
    # response: vua theo format structured-error (spec muc 7), vua co envelope success=false
    body = exc.to_dict(cid)
    body.update(fail(code=f"{exc.stage}.{exc.reason}", message=exc.message,
                     correlation_id=cid, details=exc.details))
    return JSONResponse(status_code=exc.http_status, content=body)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    cid = getattr(request.state, "correlation_id", None)
    return JSONResponse(status_code=422, content=fail(
        code="validation_error", message="Du lieu gui len khong hop le",
        correlation_id=cid, details=exc.errors()[:5]))


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    cid = getattr(request.state, "correlation_id", None)
    # log full stacktrace o server, KHONG tra ra client
    logger.error("unhandled exception", exc_info=exc, extra={"context": {"path": request.url.path}})
    return JSONResponse(status_code=500, content=fail(
        code="internal_error", message="Loi he thong, vui long thu lai sau",
        correlation_id=cid))


# --- mount routers ---
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(history.router)
app.include_router(files.router)
app.include_router(cv.router)
app.include_router(jd.router)
app.include_router(jobs.router)
app.include_router(agents.router)

# --- UI web (HTML tinh + CSS/JS thuan, FastAPI serve truc tiep) ---
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", tags=["web"], include_in_schema=False)
def web_root() -> FileResponse:
    """Trang UI. JS tu goi /auth/me; chua dang nhap -> hien overlay login."""
    return FileResponse(WEB_DIR / "index.html")
