"""Unit test LLM client (offline): key pool rotation + parse_json."""
from __future__ import annotations

import pytest

from app.llm.client import LLMClient
from app.llm.key_pool import KeyPool
from app.utils.errors import LLMError


def test_key_pool_rotation():
    pool = KeyPool(keys=["k1", "k2", "k3"], cooldown_seconds=60)
    got = [pool.get_key() for _ in range(6)]
    assert got == ["k1", "k2", "k3", "k1", "k2", "k3"]


def test_key_pool_penalize_skips_key():
    pool = KeyPool(keys=["k1", "k2"], cooldown_seconds=60)
    pool.penalize("k1")
    # k1 dang cooldown -> chi tra k2
    assert {pool.get_key() for _ in range(4)} == {"k2"}


def test_key_pool_empty_raises():
    pool = KeyPool(keys=[])
    assert pool.has_keys() is False
    with pytest.raises(RuntimeError):
        pool.get_key()


@pytest.mark.parametrize("raw,expected", [
    ('{"a":1}', {"a": 1}),
    ('```json\n{"b":2}\n```', {"b": 2}),
    ('Ket qua:\n{"c":3}\nhet', {"c": 3}),
    ('[{"x":1},{"y":2}]', [{"x": 1}, {"y": 2}]),
])
def test_parse_json_robust(raw, expected):
    assert LLMClient.parse_json(raw) == expected


def test_parse_json_empty_raises():
    with pytest.raises(LLMError):
        LLMClient.parse_json("")


def test_parse_json_invalid_raises():
    with pytest.raises(LLMError):
        LLMClient.parse_json("hoan toan khong phai json")
