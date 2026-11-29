"""#95 — local register/login/sign-out orchestration.

The owner id is minted here from a CSPRNG; it is never taken from request
text. Sessions are issued through the reused #72 opaque session store and
carry ``issuer='local'`` so downstream ``get_current_owner_id`` is unchanged.
"""
from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

from english_learning_api.domain.identity.models import Principal
from english_learning_api.domain.identity.ports import IdentityStorePort
from english_learning_api.domain.local_account.models import (
    LOCAL_ISSUER,
    validate_password,
    validate_username,
)
from english_learning_api.domain.local_account.ports import (
    LocalAccountStorePort,
    PasswordHasherPort,
)
from english_learning_api.shared.exception.exceptions import UnauthorizedException
from english_learning_api.shared.settings.identity import IdentitySetting


@dataclass(frozen=True)
class LocalAuthResult:
    owner_id: str
    session_token: str
    principal: Principal


class LocalAccountApplication:
    def __init__(
        self,
        settings: IdentitySetting,
        accounts: LocalAccountStorePort,
        hasher: PasswordHasherPort,
        sessions: IdentityStorePort,
    ) -> None:
        self.settings = settings
        self.accounts = accounts
        self.hasher = hasher
        self.sessions = sessions
        settings.validate_configuration()

    @property
    def enabled(self) -> bool:
        return self.settings.local_enabled

    def _require_enabled(self) -> None:
        if not self.enabled:
            raise UnauthorizedException("local accounts are not configured")

    def _issue_session(self, owner_id: str, username_norm: str, now: int) -> LocalAuthResult:
        token = self.sessions.create_session(
            owner_id,
            LOCAL_ISSUER,
            username_norm,
            self.settings.session_ttl_seconds,
            now,
        )
        return LocalAuthResult(
            owner_id=owner_id,
            session_token=token,
            principal=Principal(owner_id=owner_id, issuer=LOCAL_ISSUER, subject=username_norm),
        )

    def register(self, username: str, password: str) -> LocalAuthResult:
        self._require_enabled()
        username_norm = validate_username(username)
        secret = validate_password(password)
        now = int(time.time())
        owner_id = "own_" + secrets.token_hex(16)
        self.accounts.register(owner_id, username_norm, self.hasher.hash(secret), now)
        return self._issue_session(owner_id, username_norm, now)

    def login(self, username: str, password: str) -> LocalAuthResult:
        self._require_enabled()
        username_norm = validate_username(username)
        secret = validate_password(password)
        found = self.accounts.authenticate(username_norm)
        if found is None or not self.hasher.verify(secret, found[1]):
            raise UnauthorizedException("invalid local credentials")
        owner_id, encoded = found
        if self.hasher.needs_rehash(encoded):
            self.accounts.update_password_hash(owner_id, self.hasher.hash(secret))
        return self._issue_session(owner_id, username_norm, int(time.time()))

    def sign_out(self, session_token: str | None) -> None:
        self._require_enabled()
        if session_token:
            self.sessions.revoke_session(session_token, int(time.time()))
