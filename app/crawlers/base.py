"""Tien ich chung cho cac crawler — HTTP, clean text, retry nhe."""
from __future__ import annotations

from typing import Optional

import requests

from app.utils.logging_config import get_logger

logger = get_logger("crawler")

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}


def clean_text(text: object) -> str:
    """Gop khoang trang thua thanh 1 space."""
    return " ".join(str(text).split())


def http_get(url: str, headers: Optional[dict] = None, timeout: int = 25) -> requests.Response:
    merged = {**DEFAULT_HEADERS, **(headers or {})}
    resp = requests.get(url, headers=merged, timeout=timeout)
    resp.raise_for_status()
    return resp


def http_post_json(url: str, body: dict, headers: Optional[dict] = None, timeout: int = 25) -> dict:
    merged = {**DEFAULT_HEADERS, "Content-Type": "application/json", "Accept": "application/json", **(headers or {})}
    resp = requests.post(url, headers=merged, json=body, timeout=timeout)
    resp.raise_for_status()
    return resp.json()
