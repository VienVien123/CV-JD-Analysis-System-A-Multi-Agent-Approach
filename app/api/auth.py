"""Auth admin don gian — 1 tai khoan, session cookie ky bang HMAC.

KHONG dung thu vien ngoai: cookie = base64(payload).hmac_sha256(secret).
payload chua username + thoi diem het han. Tu verify chu ky + han dung.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Optional

from fastapi import Request

from app.utils.config import get_settings
from app.utils.errors import AppError, Stage

COOKIE_NAME = "session"


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64d(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _sign(payload_b64: str, secret: str) -> str:
    sig = hmac.new(secret.encode(), payload_b64.encode(), hashlib.sha256).digest()
    return _b64e(sig)


def check_credentials(username: str, password: str) -> bool:
    """So sanh hang-thoi-gian voi tai khoan admin. Encode bytes de ho tro
    mat khau co ky tu unicode (compare_digest tren str chi cho ASCII)."""
    s = get_settings()
    enc = lambda x: (x or "").encode("utf-8")
    ok_user = hmac.compare_digest(enc(username), enc(s.admin_username))
    ok_pass = hmac.compare_digest(enc(password), enc(s.admin_password))
    return ok_user and ok_pass


def create_session(username: str) -> str:
    """Tao gia tri cookie session da ky (het han sau session_ttl)."""
    s = get_settings()
    payload = {"u": username, "exp": int(time.time()) + s.session_ttl}
    payload_b64 = _b64e(json.dumps(payload, separators=(",", ":")).encode())
    return f"{payload_b64}.{_sign(payload_b64, s.session_secret)}"


def verify_session(cookie: Optional[str]) -> Optional[str]:
    """Tra ve username neu cookie hop le & con han, nguoc lai None."""
    if not cookie or "." not in cookie:
        return None
    payload_b64, sig = cookie.rsplit(".", 1)
    expected = _sign(payload_b64, get_settings().session_secret)
    if not hmac.compare_digest(sig, expected):
        return None
    try:
        payload = json.loads(_b64d(payload_b64))
    except (ValueError, json.JSONDecodeError):
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload.get("u")


def require_admin(request: Request) -> str:
    """FastAPI dependency: chan request neu chua dang nhap. Tra ve username."""
    user = verify_session(request.cookies.get(COOKIE_NAME))
    if not user:
        raise AppError(Stage.AUTH, "unauthorized", "Can dang nhap", http_status=401)
    return user
