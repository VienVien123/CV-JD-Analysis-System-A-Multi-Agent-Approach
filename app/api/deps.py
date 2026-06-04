"""Dependency injection — khoi tao service dang singleton (lazy).

Cac service nang (embedder, vector store, LLM) chi tao 1 lan, dung lai cho
moi request de tranh load lai model.
"""
from __future__ import annotations

from functools import lru_cache

from app.agents.orchestrator import Orchestrator
from app.parsers.service import ParserService
from app.services.job_service import JobService


@lru_cache(maxsize=1)
def get_parser_service() -> ParserService:
    return ParserService()


@lru_cache(maxsize=1)
def get_job_service() -> JobService:
    return JobService()


@lru_cache(maxsize=1)
def get_orchestrator() -> Orchestrator:
    # dung chung JobService da cache
    return Orchestrator(job_service=get_job_service())
