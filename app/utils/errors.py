"""Structured error — khong raise loi mo ho, khong crash, khong tra raw stacktrace.

Format chuan (theo spec muc 7):
{
  "status": "error",
  "stage": "parser",
  "reason": "ocr_failed",
  "message": "Unable to extract text"
}
"""
from __future__ import annotations

from typing import Any, Dict, Optional


class Stage:
    """Cac giai doan trong pipeline — dung cho truong `stage`."""
    AUTH = "auth"
    UPLOAD = "upload"
    PARSER = "parser"
    OCR = "ocr"
    VECTOR_SEARCH = "vector_search"
    LLM = "llm"
    AGENT = "agent"
    ORCHESTRATOR = "orchestrator"


class AppError(Exception):
    """Loi nghiep vu co cau truc. Global handler se serialize ra response."""

    def __init__(
        self,
        stage: str,
        reason: str,
        message: str,
        http_status: int = 422,
        details: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.reason = reason
        self.message = message
        self.http_status = http_status
        self.details = details

    def to_dict(self, correlation_id: Optional[str] = None) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "status": "error",
            "stage": self.stage,
            "reason": self.reason,
            "message": self.message,
        }
        if self.details is not None:
            body["details"] = self.details
        if correlation_id:
            body["correlationId"] = correlation_id
        return body


# --- Cac loi thuong gap, dung de raise ngan gon ---

class ParseError(AppError):
    def __init__(self, message: str = "Khong the trich xuat van ban tu tai lieu",
                 reason: str = "parse_failed", http_status: int = 422, details=None):
        super().__init__(Stage.PARSER, reason, message, http_status=http_status, details=details)


class OCRError(AppError):
    def __init__(self, message: str = "Unable to extract text",
                 reason: str = "ocr_failed", http_status: int = 422, details=None):
        super().__init__(Stage.OCR, reason, message, http_status=http_status, details=details)


class UnsupportedFileError(AppError):
    def __init__(self, message: str = "Dinh dang file khong duoc ho tro",
                 reason: str = "unsupported_file_type", http_status: int = 400, details=None):
        super().__init__(Stage.UPLOAD, reason, message, http_status=http_status, details=details)


class LLMError(AppError):
    def __init__(self, message: str = "Loi goi LLM",
                 reason: str = "llm_failed", http_status: int = 502, details=None):
        super().__init__(Stage.LLM, reason, message, http_status=http_status, details=details)


class VectorSearchError(AppError):
    def __init__(self, message: str = "Loi tim kiem vector",
                 reason: str = "vector_search_failed", http_status: int = 500, details=None):
        super().__init__(Stage.VECTOR_SEARCH, reason, message, http_status=http_status, details=details)
