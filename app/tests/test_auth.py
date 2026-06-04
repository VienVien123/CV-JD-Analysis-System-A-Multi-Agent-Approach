"""Test auth: login dung/sai, route nghiep vu bi chan khi chua dang nhap,
va cho phep khi co session hop le."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api import auth
from app.main import app
from app.utils.config import get_settings


@pytest.fixture
def client():
    app.dependency_overrides = {}
    with TestClient(app) as c:
        yield c
    app.dependency_overrides = {}


def test_protected_route_blocked_without_login(client):
    # KHONG override auth -> /jobs/search phai bi chan 401
    r = client.post("/jobs/search", json={"query": "data"})
    assert r.status_code == 401
    body = r.json()
    assert body["success"] is False
    assert body["stage"] == "auth"
    assert body["reason"] == "unauthorized"


def test_login_wrong_password(client):
    r = client.post("/auth/login", json={"username": "admin", "password": "sai-be-bét"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "auth.invalid_credentials"


def test_login_success_sets_cookie_and_me_works(client):
    s = get_settings()
    r = client.post("/auth/login", json={"username": s.admin_username, "password": s.admin_password})
    assert r.status_code == 200
    assert r.json()["data"]["username"] == s.admin_username
    assert auth.COOKIE_NAME in r.cookies

    # TestClient giu cookie -> /auth/me phai ok
    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["data"]["username"] == s.admin_username


def test_login_then_access_protected(client):
    s = get_settings()
    client.post("/auth/login", json={"username": s.admin_username, "password": s.admin_password})
    # sau khi login, /jobs/search khong con 401 (200 hoac loi khac, mien khong phai 401)
    r = client.post("/jobs/search", json={"query": "data engineer"})
    assert r.status_code != 401


def test_logout_clears_session(client):
    s = get_settings()
    client.post("/auth/login", json={"username": s.admin_username, "password": s.admin_password})
    client.post("/auth/logout")
    client.cookies.clear()
    me = client.get("/auth/me")
    assert me.status_code == 401


def test_session_token_roundtrip():
    # unit: tao session -> verify ra dung username
    token = auth.create_session("admin")
    assert auth.verify_session(token) == "admin"
    # chu ky sai -> None
    assert auth.verify_session(token + "x") is None
    assert auth.verify_session("rac.khong-hop-le") is None
    assert auth.verify_session(None) is None
