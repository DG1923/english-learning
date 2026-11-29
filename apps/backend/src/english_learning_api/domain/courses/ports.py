"""Narrow durable port for private Courses ingestion jobs.

Every method takes an explicitly injected :class:`CourseOwner`. The adapter
MUST scope reads and writes to ``owner.owner_id``, MUST converge on one row
for a repeated natural key, and MUST keep staged bytes bounded and private.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import CourseOwner, IngestionJob


@runtime_checkable
class IngestionStore(Protocol):
    """Owner-scoped durable storage and bounded scratch staging."""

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


__all__ = ['IngestionStore']
