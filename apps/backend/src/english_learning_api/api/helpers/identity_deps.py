"""#72 — reusable request principal and same-origin guard.

Downstream #23/#35 depend on :func:`get_current_principal` (or the thin
``get_current_owner_id`` alias); they never read a caller-supplied owner.
"""
from __future__ import annotations

from fastapi import Depends, Request
from fastapi.responses import Response

from english_learning_api.application.identity_application import IdentityApplication
from english_learning_api.domain.identity.models import Principal
from english_learning_api.shared.exception.exceptions import UnauthorizedException
from english_learning_api.shared.settings.identity import IdentitySetting


def _application(request: Request) -> IdentityApplication:
    app = getattr(request.app.state, "identity_application", None)
    if app is None:
        raise UnauthorizedException("identity is not configured")
    return app


def get_current_principal(request: Request) -> Principal:
    """The single verified principal for any authenticated downstream route."""
    application = _application(request)
    return application.current_principal(request.cookies.get(application.settings.cookie_name))


def get_current_owner_id(principal: Principal = Depends(get_current_principal)) -> str:
    """Convenience adapter matching the historical ``get_current_user_id`` shape."""
    return principal.owner_id


def set_session_cookie(response: Response, setting: IdentitySetting, token: str) -> None:
    """Shared #72/#95 opaque session cookie writer (flags are never caller-set)."""
    response.set_cookie(
        setting.cookie_name,
        token,
        httponly=setting.cookie_httponly,
        secure=setting.cookie_secure,
        samesite=setting.cookie_samesite,
        path="/",
        max_age=setting.session_ttl_seconds,
    )


def verify_same_origin(request: Request) -> None:
    """Fail closed for state-changing requests with cookie authentication."""
    application = _application(request)
    allowed = application.settings.allowed_origin
    origin = request.headers.get("origin")
    fetch_site = request.headers.get("sec-fetch-site")
    if fetch_site == "cross-site":
        raise UnauthorizedException("cross-site request denied")
    if origin is not None:
        if origin.rstrip("/") != allowed:
            raise UnauthorizedException("request origin is not allowed")
        return
    if fetch_site == "same-origin":
        return
    raise UnauthorizedException("missing origin on state-changing request")
