"""#72 — browser login / current session / logout for shared app identity.

Mounted only as an authentication surface. It never changes Shadowing or
catalog routes, which stay public whether identity is enabled or not.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response

from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,
    verify_same_origin,
)
from english_learning_api.shared.exception.exceptions import UnauthorizedException
from english_learning_api.shared.settings.identity import IdentitySetting

router = APIRouter(prefix="/api/v1/auth", tags=["identity"])


def _enabled(request: Request) -> tuple[Any, IdentitySetting]:
    app = getattr(request.app.state, "identity_application", None)
    if app is None or not app.enabled:
        raise UnauthorizedException("identity is not configured")
    return app, app.settings


def _set_cookies(response: Response, setting: IdentitySetting, session: str) -> None:
    response.set_cookie(
        setting.cookie_name,
        session,
        httponly=setting.cookie_httponly,
        secure=setting.cookie_secure,
        samesite=setting.cookie_samesite,
        path="/",
        max_age=setting.session_ttl_seconds,
    )


@router.get("/config")
def auth_config(request: Request) -> dict[str, Any]:
    """Public, non-secret view used by the UI to decide whether to show login."""
    app = getattr(request.app.state, "identity_application", None)
    if app is None:
        return {"enabled": False}
    return app.settings.public_dict()


@router.get("/login")
def login(request: Request) -> RedirectResponse:
    app, setting = _enabled(request)
    pending = app.begin_login()
    response = RedirectResponse(pending.authorization_url, status_code=302)
    response.set_cookie(
        setting.pending_cookie_name,
        pending.pending_handle,
        httponly=setting.cookie_httponly,
        secure=setting.cookie_secure,
        samesite=setting.cookie_samesite,
        path="/",
        max_age=setting.pending_ttl_seconds,
    )
    return response


@router.get("/callback")
def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    app, setting = _enabled(request)
    handle = request.cookies.get(setting.pending_cookie_name)
    if error or not code or not state or not handle:
        raise UnauthorizedException("invalid authentication callback")
    result = app.complete_login(handle, code, state)
    response = RedirectResponse(setting.post_login_path, status_code=302)
    _set_cookies(response, setting, result.session_token)
    response.delete_cookie(
        setting.pending_cookie_name, path="/", secure=setting.cookie_secure
    )
    return response


@router.get("/me")
def current_session(
    request: Request, principal: Any = Depends(get_current_principal)
) -> dict[str, Any]:
    return {
        "enabled": True,
        "authenticated": True,
        "owner_id": principal.owner_id,
        "issuer": principal.issuer,
        "subject": principal.subject,
    }


@router.post("/logout")
def logout(
    request: Request, _: None = Depends(verify_same_origin)
) -> JSONResponse:
    app, setting = _enabled(request)
    app.logout(request.cookies.get(setting.cookie_name))
    response = JSONResponse({"authenticated": False})
    response.delete_cookie(
        setting.cookie_name,
        path="/",
        httponly=setting.cookie_httponly,
        secure=setting.cookie_secure,
        samesite=setting.cookie_samesite,
    )
    return response


@router.post("/rotate")
def rotate(
    request: Request, _: None = Depends(verify_same_origin)
) -> JSONResponse:
    app, setting = _enabled(request)
    token = app.rotate_session(request.cookies.get(setting.cookie_name))
    response = JSONResponse({"rotated": True})
    _set_cookies(response, setting, token)
    return response
