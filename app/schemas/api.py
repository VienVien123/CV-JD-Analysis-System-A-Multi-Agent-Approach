"""Request body cho cac endpoint nhan JSON."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class JobSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Cau truy van tim viec")
    top_k: Optional[int] = Field(None, ge=1, le=50)


class AgentsRunRequest(BaseModel):
    cv_text: Optional[str] = None
    jd_text: Optional[str] = None
    query: Optional[str] = None
    top_k: Optional[int] = Field(None, ge=1, le=50)


class RefreshJobsRequest(BaseModel):
    keyword: str = "thuc tap sinh"
    sources: Optional[list[str]] = None
    pages: int = Field(1, ge=1, le=10)
