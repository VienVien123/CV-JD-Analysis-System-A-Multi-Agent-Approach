"""LLM client — chi lo GOI OpenRouter. Khong chua business logic.

- Xoay vong key (key_pool) + doi model du phong khi 429 (free tier hay rate-limit).
- chat() tra text, chat_json() parse JSON.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any, Dict, List, Optional

import requests

from app.llm.key_pool import KeyPool
from app.utils.config import get_settings
from app.utils.errors import LLMError
from app.utils.logging_config import get_logger

logger = get_logger("llm")
_JSON = re.compile(r"\{.*\}|\[.*\]", re.DOTALL)


class LLMClient:
    def __init__(self, key_pool: Optional[KeyPool] = None) -> None:
        s = get_settings()
        self.pool = key_pool or KeyPool()
        self.base_url = s.openrouter_base_url.rstrip("/")
        self.timeout = s.openrouter_timeout
        self.default_model = s.model_cv_agent
        self.fallbacks = s.model_fallbacks

    def chat(self, messages: List[Dict[str, str]], model: Optional[str] = None,
             temperature: float = 0.2, max_tokens: int = 1500, json_mode: bool = False) -> str:
        """Goi chat completion. Thu lan luot: model chinh -> fallback; moi model xoay het key."""
        if not self.pool.has_keys():
            raise LLMError("Khong co OpenRouter API key", reason="no_api_key", http_status=500)

        chain: List[str] = []
        for m in [model or self.default_model, *self.fallbacks]:
            if m and m not in chain:
                chain.append(m)

        body: Dict[str, Any] = {"messages": messages, "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        for model_name in chain:
            for _ in range(max(self.pool.size, 3)):
                key = self.pool.get_key()
                t0 = time.time()
                try:
                    r = requests.post(f"{self.base_url}/chat/completions",
                                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                                      json={"model": model_name, **body}, timeout=self.timeout)
                except requests.RequestException as exc:
                    logger.warning("llm network error", extra={"context": {"error": str(exc)}})
                    continue
                if r.status_code in (401, 403, 429) or r.status_code >= 500:
                    self.pool.penalize(key)
                    logger.warning("llm http error", extra={"context": {"status": r.status_code, "model": model_name}})
                    continue
                if r.status_code != 200:
                    logger.warning("llm bad status", extra={"context": {"status": r.status_code}})
                    continue
                try:
                    content = r.json()["choices"][0]["message"]["content"] or ""
                except (KeyError, IndexError, ValueError) as exc:
                    logger.warning("llm bad shape", extra={"context": {"error": str(exc)}})
                    continue
                # content rong = that bai (reasoning model an het token budget) -> doi model
                if not content.strip():
                    logger.warning("llm empty content -> next model",
                                   extra={"context": {"model": model_name}})
                    break  # khong retry cung model, sang model ke tiep trong chain
                logger.info("llm ok", extra={"context": {
                    "model": model_name, "latency_ms": int((time.time() - t0) * 1000), "out_chars": len(content)}})
                return content

        raise LLMError(f"LLM that bai tren moi model ({len(chain)})", reason="llm_exhausted")

    def chat_json(self, messages: List[Dict[str, str]], model: Optional[str] = None,
                  temperature: float = 0.1, max_tokens: int = 2000) -> Any:
        return self.parse_json(self.chat(messages, model=model, temperature=temperature,
                                         max_tokens=max_tokens, json_mode=True))

    @staticmethod
    def parse_json(raw: str) -> Any:
        """Parse JSON ben vung: nguyen van -> bo ```fence -> lay khoi {}/[] dau tien."""
        raw = (raw or "").strip()
        if not raw:
            raise LLMError("LLM tra ve rong", reason="empty_response")
        for candidate in (raw, re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()):
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass
        m = _JSON.search(raw)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
        raise LLMError("LLM khong tra ve JSON hop le", reason="json_parse_failed",
                       details={"raw_preview": raw[:300]})
