"""Narrow durable port for S09 #86 saved videos and line progress.

Every method takes an explicitly injected :class:`LibraryOwner`. The adapter
MUST scope each read and write to ``owner.owner_id``, MUST NOT expose another
owner's rows and MUST converge on one row for repeated natural-key writes.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Protocol, runtime_checkable

from .models import LibraryOwner, LineProgress, ProgressSummary, SavedVideo


@runtime_checkable
class ShadowingLibraryStore(Protocol):
    """Owner-scoped durable storage for the shadowing library slice."""

    def save_video(
        self, owner: LibraryOwner, video_id: str, saved_at: datetime
    ) -> tuple[SavedVideo, bool]:
        """Insert one saved video; a retry returns the original with ``False``."""
        ...

    def list_videos(
        self, owner: LibraryOwner, limit: int
    ) -> tuple[tuple[SavedVideo, ...], Mapping[str, ProgressSummary]]:
        """Return this owner's saved videos and their real progress summaries."""
        ...

    def record_line(
        self,
        owner: LibraryOwner,
        video_id: str,
        sentence_id: str,
        updated_at: datetime,
        session_id: str | None = None,
        sequence: int | None = None,
    ) -> tuple[LineProgress, bool]:
        """Record one practiced line; a retry refreshes the newest-selection
        cursor without adding a row or accepting an older delayed timestamp.

        The optional ``session_id``/``sequence`` pair is per-page-load client
        intent order. Within a session a higher sequence wins even if it
        arrives first; across sessions (or for legacy callers) the store uses
        arrival order as its deterministic, honest tie-break."""
        ...

    def get_progress(
        self, owner: LibraryOwner, video_id: str
    ) -> ProgressSummary | None:
        """Return this owner's stored progress for one video, or ``None``."""
        ...

    def line_ids(
        self, owner: LibraryOwner, video_id: str
    ) -> tuple[str, ...]:
        """Return stored practiced line IDs for this owner's video, stable order."""
        ...


__all__ = ["ShadowingLibraryStore"]
