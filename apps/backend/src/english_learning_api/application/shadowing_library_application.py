"""Application boundary for S09 #86 owner-scoped library writes and reads.

All identifiers are validated here before they reach the adapter. The owner is
a :class:`LibraryOwner` built only from a verified principal by the API layer;
no request body or query field can select an account.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timezone

from english_learning_api.domain.shadowing_library import (
    MAX_LIST_LIMIT,
    InvalidLibraryInputError,
    LibraryOwner,
    LineProgress,
    ProgressSummary,
    SavedVideo,
    ShadowingLibraryStore,
    VideoNotSavedError,
    canonical_video_id,
    valid_line_id,
)
from english_learning_api.shared.exception import (
    NotFoundException,
    ValidationException,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ApplicationShadowingLibrary:
    """Use cases for saved videos and explicitly practiced transcript lines."""

    def __init__(
        self,
        store: ShadowingLibraryStore,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = store
        self._now = now or _utc_now

    @staticmethod
    def _video_id(value: str) -> str:
        try:
            return canonical_video_id(value)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc

    @staticmethod
    def _line_id(value: str) -> str:
        try:
            return valid_line_id(value)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc

    def save_video(
        self, video_id: str, owner: LibraryOwner
    ) -> tuple[SavedVideo, bool]:
        """Save a canonical video for this owner; retries are harmless."""
        canonical = self._video_id(video_id)
        return self._store.save_video(owner, canonical, self._now())

    def list_videos(
        self, owner: LibraryOwner, limit: int = MAX_LIST_LIMIT
    ) -> tuple[tuple[SavedVideo, ...], Mapping[str, ProgressSummary]]:
        """Return a bounded owner-scoped list with real progress summaries."""
        if not isinstance(limit, int) or not 1 <= limit <= MAX_LIST_LIMIT:
            raise ValidationException(
                f"limit must be between 1 and {MAX_LIST_LIMIT}"
            )
        return self._store.list_videos(owner, limit)

    def get_progress(self, video_id: str, owner: LibraryOwner) -> ProgressSummary | None:
        """Return this owner's stored progress for one video, or ``None``."""
        return self._store.get_progress(owner, self._video_id(video_id))

    def record_line(
        self,
        video_id: str,
        sentence_id: str,
        owner: LibraryOwner,
        session_id: str | None = None,
        sequence: int | None = None,
    ) -> tuple[LineProgress, bool]:
        """Persist one explicitly selected line of an already saved video.

        ``session_id``/``sequence`` are additive click-intent tokens. They let
        the store order two overlapping requests by the client's click order
        instead of their arrival order; both are optional for legacy clients.
        """
        canonical = self._video_id(video_id)
        line = self._line_id(sentence_id)
        try:
            return self._store.record_line(
                owner, canonical, line, self._now(), session_id, sequence
            )
        except VideoNotSavedError as exc:
            raise NotFoundException("video is not saved for this account") from exc
        except InvalidLibraryInputError as exc:
            raise ValidationException(str(exc)) from exc
