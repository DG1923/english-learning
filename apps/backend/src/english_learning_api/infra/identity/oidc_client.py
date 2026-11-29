"""#72 — OIDC relying-party adapter backed by the maintained Authlib client.

Sources:
- OIDC Core 1.0 §2 / §3.1.3.7 — required ``iss/sub/aud/exp/iat/nonce`` checks.
  https://openid.net/specs/openid-connect-core-1_0.html
- RFC 9700 §2.1.1 / §2.1 / §2.3 — S256 PKCE, exact redirect, audience.
  https://www.rfc-editor.org/rfc/rfc9700
- Authlib HTTP client (create_authorization_url / fetch_token) and OIDC token:
  https://docs.authlib.org/en/stable/oauth2/client/http/index.html

No ID/access/refresh token is logged or persisted by this adapter; the token
response is consumed in memory and discarded by the application layer.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import urlencode, urlsplit

import httpx
from authlib.integrations.httpx_client import OAuth2Client
from authlib.oidc.core import CodeIDToken
from joserfc import jwt
from joserfc.jwk import KeySet

from english_learning_api.shared.exception.exceptions import (
    InfrastructureException,
    UnauthorizedException,
)
from english_learning_api.shared.settings.identity import IdentitySetting

# Only asymmetric signatures: never accept ``none`` or HMAC (OIDC Core §2).
_ALLOWED_ALGORITHMS = (
    "RS256",
    "RS384",
    "RS512",
    "PS256",
    "PS384",
    "PS512",
    "ES256",
    "ES384",
    "ES512",
    "EdDSA",
)


class AuthlibOidcClient:
    """Configured managed-OIDC client; discovery + JWKS validated at startup."""

    def __init__(
        self,
        settings: IdentitySetting,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        settings.validate_configuration()
        self._settings = settings
        self._transport = transport
        self._http = httpx.Client(transport=transport, timeout=10.0)
        metadata = self._load_metadata()
        self._authorization_endpoint = _require_endpoint(
            metadata.get("authorization_endpoint"), "authorization_endpoint"
        )
        self._token_endpoint = _require_endpoint(
            metadata.get("token_endpoint"), "token_endpoint"
        )
        self._jwks_uri = _require_endpoint(metadata.get("jwks_uri"), "jwks_uri")

    def _load_metadata(self) -> dict[str, Any]:
        try:
            response = self._http.get(self._settings.discovery_url)
            response.raise_for_status()
            metadata = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise InfrastructureException(
                "could not load OIDC discovery metadata"
            ) from exc
        if not isinstance(metadata, dict):
            raise UnauthorizedException("invalid OIDC discovery metadata")
        discovered = metadata.get("issuer")
        if discovered != self._settings.issuer:
            # RFC 9700 §2.6 / OIDC Core §3.1.3.7: must match exactly.
            raise UnauthorizedException("OIDC metadata issuer mismatch")
        return metadata

    def _new_client(self, state: str | None = None) -> OAuth2Client:
        return OAuth2Client(
            client_id=self._settings.client_id,
            client_secret=self._settings.client_secret,
            scope=self._settings.scopes,
            redirect_uri=self._settings.redirect_uri,
            code_challenge_method="S256",
            state=state,
            transport=self._transport,
        )

    def create_authorization_url(
        self, state: str, nonce: str, code_verifier: str
    ) -> str:
        client = self._new_client()
        url, returned_state = client.create_authorization_url(
            self._authorization_endpoint,
            state=state,
            nonce=nonce,  # OIDC Core §2 / §3.1.2.1 — per-login, unmodified.
            code_verifier=code_verifier,  # RFC 9700 §2.1.1 — S256 challenge.
        )
        if returned_state != state:
            raise UnauthorizedException("state was not bound to the request")
        parts = urlsplit(url)
        query = dict(
            part.split("=", 1) for part in parts.query.split("&") if "=" in part
        )
        if query.get("code_challenge_method") != "S256" or not query.get("code_challenge"):
            raise UnauthorizedException("S256 PKCE challenge missing")
        return url

    def exchange_code(
        self, code: str, state: str, code_verifier: str
    ) -> dict[str, object]:
        """Exchange a single-use code; Authlib re-checks ``state`` here too."""
        client = self._new_client(state=state)
        authorization_response = (
            f"{self._settings.redirect_uri}?{urlencode({'code': code, 'state': state})}"
        )
        try:
            token = client.fetch_token(
                self._token_endpoint,
                authorization_response=authorization_response,
                code_verifier=code_verifier,
            )
        except Exception as exc:  # Authlib raises OAuthError variants
            raise UnauthorizedException("authorization code exchange failed") from exc
        if not isinstance(token, dict):
            raise UnauthorizedException("invalid token response")
        return token

    def validate_id_token(self, id_token: str, nonce: str) -> tuple[str, str]:
        """Return ``(issuer, subject)`` only after full OIDC claim validation."""
        try:
            response = self._http.get(self._jwks_uri)
            response.raise_for_status()
            keys = KeySet.import_key_set(response.json())
            raw = jwt.decode(id_token, keys, algorithms=list(_ALLOWED_ALGORITHMS))
            claims = CodeIDToken(
                raw.claims,
                raw.header,
                options={
                    "iss": {"value": self._settings.issuer, "essential": True},
                    "aud": {"value": self._settings.client_id, "essential": True},
                    "exp": {"essential": True},
                    "iat": {"essential": True},
                    "sub": {"essential": True},
                },
                params={
                    "nonce": nonce,
                    "client_id": self._settings.client_id,
                },
            )
            claims.validate(leeway=self._settings.clock_skew_seconds)
        except Exception as exc:
            # Do not echo claim/token content — it may contain sensitive data.
            raise UnauthorizedException("ID token validation failed") from exc
        return str(claims["iss"]), str(claims["sub"])


def _require_endpoint(value: object, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise UnauthorizedException(f"OIDC metadata missing {name}")
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise UnauthorizedException(f"OIDC metadata {name} is not absolute")
    if parts.scheme == "http" and (parts.hostname or "").lower() not in (
        "127.0.0.1",
        "localhost",
        "::1",
    ):
        raise UnauthorizedException(f"OIDC metadata {name} must use https")
    return value
