"""Key pool — xoay vong cac OpenRouter key (OPENROUTER1..N trong .env).

Muc tieu: tranh rate-limit cua tung key. Round-robin + tam thoi "cooldown"
key bi 429/401 de khong dung lai ngay.
"""
from __future__ import annotations

import threading
import time
from typing import List, Optional

from app.utils.config import get_settings
from app.utils.logging_config import get_logger

logger = get_logger("llm")


class KeyPool:
    def __init__(self, keys: Optional[List[str]] = None, cooldown_seconds: int = 60) -> None:
        self._keys = list(keys if keys is not None else get_settings().openrouter_keys)
        self._idx = 0
        self._lock = threading.Lock()
        self._cooldown_until = {k: 0.0 for k in self._keys}
        self._cooldown_seconds = cooldown_seconds

    @property
    def size(self) -> int:
        return len(self._keys)

    def has_keys(self) -> bool:
        return self.size > 0

    def get_key(self) -> str:
        """Lay key tiep theo (round-robin), bo qua key dang cooldown neu con key khac."""
        if not self._keys:
            raise RuntimeError("Khong co OpenRouter API key nao trong .env")
        with self._lock:
            now = time.time()
            n = len(self._keys)
            for _ in range(n):
                key = self._keys[self._idx % n]
                self._idx = (self._idx + 1) % n
                if self._cooldown_until.get(key, 0) <= now:
                    return key
            # tat ca dang cooldown -> dung key it cooldown nhat
            key = min(self._keys, key=lambda k: self._cooldown_until.get(k, 0))
            return key

    def penalize(self, key: str) -> None:
        """Danh dau key vua loi (429/401) -> cooldown."""
        with self._lock:
            self._cooldown_until[key] = time.time() + self._cooldown_seconds
        logger.warning("key penalized (cooldown)", extra={"context": {"key_tail": key[-6:], "seconds": self._cooldown_seconds}})
