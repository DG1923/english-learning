"""#72 — orchestration for the shared application identity.

No provider tokens are retained after the callback: only the verified
``(issuer, subject)`` pair, the stable internal owner and an opaque session
handle survive. Caller-supplied owner fields are never read here.
"""
from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

from english_learning_api.domain.identity.models import Principal
from english_learning_api.domain.identity.ports import IdentityStorePort, OidcClientPort
from english_learning_api.domain.local_account.models import LOCAL_ISSUER
from english_learning_api.shared.exception.exceptions import UnauthorizedException
from english_learning_api.shared.settings.identity import IdentitySetting


@dataclass(frozen=True)
class LoginRedirect:
    authorization_url: str
    pending_handle: str


@dataclass(frozen=True)
class LoginResult:
    session_token: str
    principal: Principal


class IdentityApplication:
    """Use case facade shared by the HTTP layer and future #23/#35 callers."""

    def __init__(
        self,
        settings: IdentitySetting,
        store: IdentityStorePort,
        oidc_client: OidcClientPort | None = None,
    ) -> None:
        self.settings = settings
        self._store = store
        self._oidc = oidc_client
        settings.validate_configuration()

    @property
    def enabled(self) -> bool:
        return self.settings.enabled

    def begin_login(self) -> LoginRedirect:
        if not self.enabled or self._oidc is None:
            raise UnauthorizedException("identity is not configured")
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48)
        handle = secrets.token_urlsafe(32)
        now = int(time.time())
        self._store.create_pending(
            handle, state, nonce, verifier, self.settings.pending_ttl_seconds, now
        )
        url = self._oidc.create_authorization_url(state, nonce, verifier)
        return LoginRedirect(authorization_url=url, pending_handle=handle)

    def complete_login(self, handle: str, code: str, state: str) -> LoginResult:
        """Exchange one single-use login transaction for a server session."""
        if not self.enabled or self._oidc is None:
            raise UnauthorizedException("identity is not configured")
        if not handle or not code or not state:
            raise UnauthorizedException("incomplete authentication response")
        now = int(time.time())
        pending = self._store.consume_pending(handle, now)
        if not secrets.compare_digest(state, pending.state):
            raise UnauthorizedException("invalid login state")
        token = self._oidc.exchange_code(code, state, pending.code_verifier)
        id_token = token.get("id_token")
        if not isinstance(id_token, str) or not id_token:
            raise UnauthorizedException("identity provider returned no ID token")
        issuer, subject = self._oidc.validate_id_token(id_token, pending.nonce)
        owner_id = self._store.resolve_owner(issuer, subject)
        session_token = self._store.create_session(
            owner_id,
            issuer,
            subject,
            self.settings.session_ttl_seconds,
            now,
        )
        return LoginResult(
            session_token=session_token,
            principal=Principal(owner_id=owner_id, issuer=issuer, subject=subject),
        )

    def current_principal(self, session_token: str | None) -> Principal:
        if not (self.enabled or self.settings.local_enabled):
            raise UnauthorizedException("identity is not configured")
        if not session_token:
            raise UnauthorizedException("no application session")
        principal = self._store.get_session(session_token, int(time.time()))
        if principal is None:
            raise UnauthorizedException("invalid or expired application session")
        provider_enabled = self.settings.local_enabled if principal.issuer == LOCAL_ISSUER else self.enabled
        if not provider_enabled:
            raise UnauthorizedException("session provider is disabled")
        return principal

    def logout(self, session_token: str | None) -> None:
        if session_token:
            self._store.revoke_session(session_token, int(time.time()))

    def rotate_session(self, session_token: str | None) -> str:
        if not self.enabled or not session_token:
            raise UnauthorizedException("no application session to rotate")
        rotated = self._store.rotate_session(
            session_token, int(time.time()), self.settings.session_ttl_seconds
        )
        if rotated is None:
            raise UnauthorizedException("invalid or expired application session")
        return rotated
