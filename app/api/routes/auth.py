"""Auth endpoints: login / logout / me (admin don gian)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.api.auth import COOKIE_NAME, check_credentials, create_session, require_admin
from app.schemas.common import ok
from app.utils.config import get_settings
from app.utils.errors import AppError, Stage
from app.utils.logging_config import get_logger

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger("app")


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginRequest, response: Response) -> dict:
    if not check_credentials(body.username, body.password):
        logger.warning("login failed", extra={"context": {"username": body.username}})
        raise AppError(Stage.AUTH, "invalid_credentials", "Sai tai khoan hoac mat khau", http_status=401)
    token = create_session(body.username)
    response.set_cookie(
        key=COOKIE_NAME, value=token, httponly=True, samesite="lax",
        max_age=get_settings().session_ttl, path="/",
    )
    logger.info("login ok", extra={"context": {"username": body.username}})
    return ok({"username": body.username})


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return ok({"logged_out": True})


@router.get("/me")
def me(user: str = Depends(require_admin)) -> dict:
    return ok({"username": user})
