"""#72 — configuration for the optional, shared application identity.

Auth is **default off**. When enabled it uses a configurable managed OIDC
issuer (Authorization Code + S256 PKCE) with server-side opaque sessions.
No secret is ever created here: ``client_secret`` is read from the operator's
environment and is excluded from :meth:`IdentitySetting.public_dict`.

Fail-closed rules follow RFC 9700 §2.1/§2.1.1/§2.3 and OIDC Core §2/§3.1:
an incomplete or ambiguous configuration is a hard error, never an anonymous
fallback. http is accepted only for loopback development fixtures.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class IdentitySetting(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="IDENTITY_",
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )

    enabled: bool = False
    # #95 — default OFF. Local username/password account routes are mounted
    # only when this is explicitly enabled; enabling it is an owner decision.
    local_enabled: bool = False
    # Explicit same-origin allowlist for local-account (non-OIDC) deployments.
    app_origin: str = ""
    issuer: str = ""
    client_id: str = ""
    client_secret: str = ""
    redirect_uri: str = ""
    scopes: str = "openid"
    post_login_path: str = "/"
    post_logout_path: str = "/"
    clock_skew_seconds: int = Field(default=60, ge=0, le=300)
    session_ttl_seconds: int = Field(default=8 * 3600, gt=0)
    pending_ttl_seconds: int = Field(default=10 * 60, gt=0)
    cookie_name: str = "el_session"
    pending_cookie_name: str = "el_authn"
    csrf_header_name: str = "x-csrf-token"
    cookie_secure: bool = True
    cookie_samesite: str = "lax"

    @property
    def cookie_httponly(self) -> bool:
        """Session and pending cookies are always HttpOnly — not configurable."""
        return True

    @property
    def allowed_origin(self) -> str:
        """The single fixed browser origin (explicit, else from callback URI)."""
        if self.app_origin:
            return self.app_origin.rstrip("/")
        parts = urlsplit(self.redirect_uri)
        return f"{parts.scheme}://{parts.netloc}" if parts.netloc else ""

    @property
    def redirect_origin(self) -> str:
        """Alias kept explicit for origin/CSRF guards and post-login redirects."""
        return self.allowed_origin

    @property
    def discovery_url(self) -> str:
        return f"{self.issuer.rstrip('/')}/.well-known/openid-configuration"

    def public_dict(self) -> dict[str, object]:
        """Non-sensitive view safe for a status endpoint, UI or docs."""
        return {
            "enabled": self.enabled,
            "local_enabled": self.local_enabled,
            "issuer": self.issuer,
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "allowed_origin": self.allowed_origin,
            "post_login_path": self.post_login_path,
            "post_logout_path": self.post_logout_path,
            "session_ttl_seconds": self.session_ttl_seconds,
            "cookie_name": self.cookie_name,
            "cookie_secure": self.cookie_secure,
            "cookie_samesite": self.cookie_samesite,
        }

    def validate_configuration(self) -> None:
        """Raise ``ValueError`` when enabled with an unusable configuration."""
        if self.app_origin:
            _require_absolute_url("app_origin", self.app_origin, allow_loopback_http=True)
            if urlsplit(self.app_origin).path not in ("", "/"):
                raise ValueError("app_origin must be an origin, not a URL with a path")
        if self.local_enabled and not self.allowed_origin:
            # CSRF guard has a single fixed origin to compare against.
            raise ValueError("local accounts enabled but no app_origin is configured")
        if not self.enabled:
            return
        if self.cookie_samesite not in ("lax", "strict", "none"):
            raise ValueError("IDENTITY_COOKIE_SAMESITE must be 'lax', 'strict' or 'none'")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("SameSite=none requires Secure cookies")
        missing = [
            name
            for name, value in (
                ("issuer", self.issuer),
                ("client_id", self.client_id),
                ("client_secret", self.client_secret),
                ("redirect_uri", self.redirect_uri),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                "identity enabled but missing configuration: " + ", ".join(missing)
            )
        _require_absolute_url("issuer", self.issuer, allow_loopback_http=True)
        _require_absolute_url("redirect_uri", self.redirect_uri, allow_loopback_http=True)
        if not self.allowed_origin:
            raise ValueError("redirect_uri must contain an origin")
        # Insecure cookies are a fixture-only concession: a real HTTPS app
        # origin must never be configured with Secure=false.
        if not self.cookie_secure and not _is_loopback_dev_origin(self.allowed_origin):
            raise ValueError(
                "IDENTITY_COOKIE_SECURE=false is only allowed for a loopback "
                "development origin"
            )
        if not self.post_login_path.startswith("/") or self.post_login_path.startswith("//"):
            raise ValueError("post_login_path must be a same-origin absolute path")
        if not self.post_logout_path.startswith("/") or self.post_logout_path.startswith("//"):
            raise ValueError("post_logout_path must be a same-origin absolute path")


def _is_loopback_dev_origin(origin: str) -> bool:
    """Only literal http loopback origins may opt out of Secure cookies."""
    parts = urlsplit(origin)
    if parts.scheme != "http" or not parts.netloc:
        return False
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        return False
    return (parts.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")


def _require_absolute_url(name: str, value: str, *, allow_loopback_http: bool) -> None:
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"{name} must be an absolute http(s) URL")
    if parts.query or parts.fragment:
        raise ValueError(f"{name} must not contain a query or fragment")
    if parts.scheme == "http":
        host = (parts.hostname or "").lower()
        if not allow_loopback_http or host not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError(f"{name} must use https outside loopback development")
