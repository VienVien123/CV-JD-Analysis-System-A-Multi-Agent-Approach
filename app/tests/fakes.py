"""Fake LLM + fake JobService — test graph/orchestrator tat dinh, khong network."""
from __future__ import annotations

import json
from typing import Any, List

from app.schemas.job import JobSearchHit


class FakeLLM:
    """Tra lan luot cac phan tu trong `responses` cho moi lan chat_json/chat.
    Phan tu la dict/list -> tra ve; la Exception -> raise (gia lap LLM loi)."""

    def __init__(self, responses: List[Any]) -> None:
        self.responses = list(responses)
        self.calls = 0

    def _next(self) -> Any:
        self.calls += 1
        if not self.responses:
            raise AssertionError("FakeLLM het response")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    def chat_json(self, messages, model=None, temperature=0.1, max_tokens=2000) -> Any:
        return self._next()

    def chat(self, messages, model=None, **kw) -> str:
        item = self._next()
        return item if isinstance(item, str) else json.dumps(item)


class FakeJobService:
    """JobService gia cho test job_matching."""

    def __init__(self, hits: List[JobSearchHit] | None = None) -> None:
        self._hits = hits or []

    def ensure_index(self) -> int:
        return len(self._hits)

    def search(self, query: str, top_k=None) -> List[JobSearchHit]:
        return self._hits
