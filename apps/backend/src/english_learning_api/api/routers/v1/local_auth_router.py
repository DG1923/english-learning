"""#95 — default-off local register / login / sign-out HTTP surface.

Caller-supplied owner identity is rejected before validation, ownership comes
only from the verified server session, and all state-changing routes reuse the
#72 same-origin guard. No guest record is moved by this router.
"""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, model_validator

from english_learning_api.api.helpers.identity_deps import (
    set_session_cookie,
    verify_same_origin,
)
from english_learning_api.application.local_account_application import (
    LocalAccountApplication,
    LocalAuthResult,
)
from english_learning_api.domain.identity.models import Principal
from english_learning_api.domain.local_account.errors import DuplicateUsername
from english_learning_api.shared.exception.exceptions import (
    NotFoundException,
    UnauthorizedException,
)

router = APIRouter(prefix="/api/v1/auth/local", tags=["local-identity"])

_BANNED_FIELDS = frozenset(
    {
        "user_id",
        "owner",
        "owner_id",
        "subject",
        "account_id",
        "username_norm",
        "password_hash",
        "guest_owner_id",
        "dest_owner_id",
    }
)


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    password: str

    @model_validator(mode="before")
    @classmethod
    def reject_caller_identity(cls, value: object) -> object:
        if isinstance(value, dict) and _BANNED_FIELDS.intersection(value):
            raise ValueError("request body must not contain owner identity fields")
        return value


def _local(request: Request) -> LocalAccountApplication:
    app = getattr(request.app.state, "local_account_application", None)
    if app is None or not app.enabled:
        raise NotFoundException("local accounts are not available")
    return app


def _principal(request: Request) -> Principal:
    """Resolve the verified principal from the opaque server session only."""
    app = _local(request)
    token = request.cookies.get(app.settings.cookie_name)
    principal = app.sessions.get_session(token, int(time.time())) if token else None
    if principal is None:
        raise UnauthorizedException("invalid or expired application session")
    return principal


def _authenticated_response(
    app: LocalAccountApplication, result: LocalAuthResult, status: int
) -> JSONResponse:
    response = JSONResponse(
        {"owner_id": result.owner_id, "username": result.principal.subject},
        status_code=status,
    )
    set_session_cookie(response, app.settings, result.session_token)
    return response


@router.post("/register")
def register(
    body: Credentials, request: Request, _: None = Depends(verify_same_origin)
) -> JSONResponse:
    app = _local(request)
    try:
        result = app.register(body.username, body.password)
    except DuplicateUsername:
        return JSONResponse(
            {"detail": "username already registered"}, status_code=409
        )
    return _authenticated_response(app, result, 201)


@router.post("/login")
def login(
    body: Credentials, request: Request, _: None = Depends(verify_same_origin)
) -> JSONResponse:
    app = _local(request)
    result = app.login(body.username, body.password)
    return _authenticated_response(app, result, 200)


@router.get("/me")
def me(request: Request) -> dict[str, str]:
    principal = _principal(request)
    return {
        "owner_id": principal.owner_id,
        "issuer": principal.issuer,
        "subject": principal.subject,
    }


@router.post("/logout")
def logout(
    request: Request, _: None = Depends(verify_same_origin)
) -> JSONResponse:
    app = _local(request)
    _principal(request)
    app.sign_out(request.cookies.get(app.settings.cookie_name))
    response = JSONResponse({"authenticated": False})
    response.delete_cookie(
        app.settings.cookie_name,
        path="/",
        httponly=app.settings.cookie_httponly,
        secure=app.settings.cookie_secure,
        samesite=app.settings.cookie_samesite,
    )
    return response
