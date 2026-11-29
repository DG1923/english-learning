"""S09 #86 — owner-scoped shadowing library domain.

No audio, transcript text, JWT or caller-supplied owner is part of this
subdomain. Only opaque canonical video IDs, transcript line positions and
server timestamps are modeled.
"""
from __future__ import annotations

from .models import (
    MAX_LIST_LIMIT,
    InvalidLibraryInputError,
    LibraryError,
    LibraryOwner,
    LibraryStoreError,
    LineProgress,
    ProgressSummary,
    SavedVideo,
    VideoNotSavedError,
    canonical_video_id,
    valid_line_id,
)
from .ports import ShadowingLibraryStore

__all__ = [
    "MAX_LIST_LIMIT",
    "InvalidLibraryInputError",
    "LibraryError",
    "LibraryOwner",
    "LibraryStoreError",
    "LineProgress",
    "ProgressSummary",
    "SavedVideo",
    "ShadowingLibraryStore",
    "VideoNotSavedError",
    "canonical_video_id",
    "valid_line_id",
]
