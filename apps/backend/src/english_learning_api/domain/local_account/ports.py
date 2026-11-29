"""#95 — ports for local credentials and the reused opaque session store."""
from __future__ import annotations

from typing import Protocol


class PasswordHasherPort(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, encoded: str) -> bool: ...

    def needs_rehash(self, encoded: str) -> bool: ...


class LocalAccountStorePort(Protocol):
    def register(
        self, owner_id: str, username_norm: str, password_hash: str, now: int
    ) -> None: ...

    def authenticate(self, username_norm: str) -> tuple[str, str] | None: ...

    def update_password_hash(self, owner_id: str, password_hash: str) -> None: ...
