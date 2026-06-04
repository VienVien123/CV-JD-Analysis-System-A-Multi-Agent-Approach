"""Structured JSON logging + correlation ID.

Tuan theo rule logging cua cong ty (dich sang Python):
- KHONG dung print trong code production.
- Log JSON, co correlationId de trace xuyen suot request.
- KHONG log sensitive data (api key, token...).
- Log ra file rieng theo domain: app / error / parser / agent.
"""
from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from typing import Optional

from app.utils.config import get_settings

# correlationId hien tai cua request (set boi middleware)
correlation_id_ctx: ContextVar[Optional[str]] = ContextVar("correlation_id", default=None)

_SENSITIVE_KEYS = {"api_key", "apikey", "authorization", "token", "password", "secret"}
_CONFIGURED = False


def set_correlation_id(cid: Optional[str]) -> None:
    correlation_id_ctx.set(cid)


def _redact(value: object) -> object:
    if isinstance(value, dict):
        return {
            k: ("***" if k.lower() in _SENSITIVE_KEYS else _redact(v))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_redact(v) for v in value]
    return value


class JsonFormatter(logging.Formatter):
    """Format moi log record thanh 1 dong JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        cid = correlation_id_ctx.get()
        if cid:
            payload["correlationId"] = cid
        # cac field bo sung qua extra={"context": {...}}
        ctx = getattr(record, "context", None)
        if isinstance(ctx, dict):
            payload.update(_redact(ctx))
        if record.exc_info:
            payload["error"] = str(record.exc_info[1])
            payload["stack"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def _file_handler(filename: str, level: int) -> RotatingFileHandler:
    settings = get_settings()
    handler = RotatingFileHandler(
        settings.log_path / filename, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    handler.setFormatter(JsonFormatter())
    handler.setLevel(level)
    return handler


def setup_logging() -> None:
    """Cau hinh root logger — goi 1 lan luc khoi dong app."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    settings = get_settings()
    level = getattr(logging, settings.log_level, logging.INFO)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(JsonFormatter())
    console.setLevel(level)
    root.addHandler(console)

    root.addHandler(_file_handler("app.log", level))

    err = _file_handler("error.log", logging.ERROR)
    root.addHandler(err)

    # ChromaDB co' telemetry (posthog) hay loi "capture() takes 1 positional arg"
    # — vo hai nhung spam log ERROR. Dap logger nay xuong de log sach.
    logging.getLogger("chromadb.telemetry").setLevel(logging.CRITICAL)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Lay logger theo ten module. Tu dong setup neu chua."""
    if not _CONFIGURED:
        setup_logging()
    return logging.getLogger(name)
