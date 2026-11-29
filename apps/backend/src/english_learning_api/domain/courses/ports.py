"""Narrow durable and parser ports for private Courses ingestion.

Every store method takes an explicitly injected :class:`CourseOwner` or a fenced
:class:`IngestionClaim`. The adapter MUST scope reads and writes to the owner,
MUST converge on one row for a repeated natural key, and MUST keep staged bytes
bounded and private. The parser is injected: production code never imports a
document-format library.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from .models import (
    CourseOwner,
    IngestionClaim,
    IngestionJob,
    RecoveryResult,
)


@runtime_checkable
class IngestionStore(Protocol):
    """Owner-scoped durable storage, bounded scratch and fenced job steps."""

    def create(
        self,
        owner: CourseOwner,
        raw: bytes,
        content_sha256: str,
        client_request_id: str,
        title: str | None,
    ) -> tuple[IngestionJob, bool]:
        """Atomically stage bytes and admit one job; a retry returns ``False``."""
        ...

    def get(self, owner: CourseOwner, job_id: str) -> IngestionJob | None:
        """Return this owner's job or ``None`` (non-disclosing)."""
        ...

    def claim(self, worker_id: str, now: datetime) -> IngestionClaim | None:
        """Claim the oldest admissible job under a lease; ``None`` when empty."""
        ...

    def read_staged(
        self, owner: CourseOwner, job_id: str, content_sha256: str
    ) -> bytes:
        """Read staged bytes only when the owner matches and the hash is intact."""
        ...

    def finish(
        self,
        claim: IngestionClaim,
        items: tuple[str, ...],
        now: datetime,
    ) -> IngestionJob:
        """Commit items and completion in one fenced transaction."""
        ...

    def fail(self, claim: IngestionClaim, reason: str, now: datetime) -> IngestionJob:
        """Mark a fenced claim failed with a stable, typed reason."""
        ...

    def recover(self, now: datetime) -> RecoveryResult:
        """Requeue expired leases with intact bytes; fail lost bytes closed."""
        ...

    def retry(self, owner: CourseOwner, job_id: str) -> IngestionJob | None:
        """Requeue a bounded failed/cancelled job; ``None`` when not retryable."""
        ...

    def items(self, owner: CourseOwner, job_id: str) -> tuple[str, ...]:
        """Return this owner's stored extraction items in stable order."""
        ...

    def delete_terminal_staging(self) -> int:
        """Delete bytes for jobs that can no longer run; return the count."""
        ...


@runtime_checkable
class DocumentParser(Protocol):
    """Extract ordered text slices from staged bytes. Implemented outside domain."""

    def extract(self, raw: bytes) -> tuple[str, ...]:
        """Return ordered, non-empty text slices; raise on a typed failure."""
        ...


__all__ = ['DocumentParser', 'IngestionStore']
