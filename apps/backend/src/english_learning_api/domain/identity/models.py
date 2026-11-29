"""#72 — framework-free identity value objects.

The tuple ``(issuer, subject)`` is the only accepted proof of identity. A
``Principal`` is the single reusable request principal for #23 and #35; it
carries a stable, server-owned ``owner_id`` that is never taken from a request
body or a caller-selected field.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    """Verified caller, bound to a never-reassigned internal owner."""

    owner_id: str
    issuer: str
    subject: str


@dataclass(frozen=True)
class SessionIdentity:
    """What the server persists for an opaque session (no provider tokens)."""

    owner_id: str
    issuer: str
    subject: str


@dataclass(frozen=True)
class PendingLogin:
    """Server-side, single-use state for one authorization attempt."""

    handle: str
    state: str
    nonce: str
    code_verifier: str
    created_at: int
    expires_at: int
