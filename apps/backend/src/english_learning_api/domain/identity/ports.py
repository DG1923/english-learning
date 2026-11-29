"""#72 — ports for the shared identity boundary (dependency inversion)."""
from __future__ import annotations

from typing import Protocol

from english_learning_api.domain.identity.models import (
    PendingLogin,
    Principal,
    SessionIdentity,
)


class OidcClientPort(Protocol):
    """Configured OIDC relying-party operations (no provider SDK leak)."""

    def create_authorization_url(
        self, state: str, nonce: str, code_verifier: str
    ) -> str: ...

    def exchange_code(
        self, code: str, state: str, code_verifier: str
    ) -> dict[str, object]: ...

    def validate_id_token(self, id_token: str, nonce: str) -> tuple[str, str]: ...


class IdentityStorePort(Protocol):
    """Opaque server-side sessions, single-use pending logins, stable owners."""

    def create_pending(
        self, handle: str, state: str, nonce: str, verifier: str, ttl: int, now: int
    ) -> None: ...

    def consume_pending(self, handle: str, now: int) -> PendingLogin: ...

    def resolve_owner(self, issuer: str, subject: str) -> str: ...

    def create_session(
        self, owner_id: str, issuer: str, subject: str, ttl: int, now: int
    ) -> str: ...

    def get_session(self, token: str, now: int) -> Principal | None: ...

    def revoke_session(self, token: str, now: int) -> bool: ...

    def rotate_session(self, token: str, now: int, ttl: int) -> str | None: ...

    def identity_of(self, token: str, now: int) -> SessionIdentity | None: ...
