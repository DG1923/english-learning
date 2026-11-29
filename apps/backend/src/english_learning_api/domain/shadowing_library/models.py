"""Immutable value objects for S09 #86 saved videos and line progress.

The owner is always injected from a verified #72 principal; a caller-supplied
``owner_id`` never reaches this package. Video IDs are canonical 11-character
YouTube IDs so URL variants cannot create two records for one video.
"""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import ConfigDict, Field, field_validator

from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.shared.base_model import BaseModel

MAX_LIST_LIMIT = 50
LINE_ID_RE = re.compile(r"^[1-9][0-9]{0,5}$")


class LibraryError(Exception):
    """Base class for every failure in the shadowing library domain."""


class InvalidLibraryInputError(LibraryError):
    """A video ID or line ID is not in its canonical stable form."""


class LibraryStoreError(LibraryError):
    """A durable store failure, translated before leaving ``infra``."""


class VideoNotSavedError(LibraryError):
    """The owner has no saved video for this canonical ID (non-disclosing)."""


def canonical_video_id(value: str) -> str:
    """Return a canonical 11-character YouTube video ID or fail closed.

    The browser normalizes pasted URLs with the existing ``parseYouTubeId``;
    this server-side check guarantees that a request cannot write a URL,
    a short/long ID or a look-alike as a second record for one video.
    """
    if not isinstance(value, str) or YOUTUBE_ID_RE.fullmatch(value) is None:
        raise ValueError("video_id must be a canonical 11-character YouTube id")
    return value


def valid_line_id(value: str) -> str:
    """Return an opaque 1-based transcript line position or fail closed."""
    if not isinstance(value, str) or LINE_ID_RE.fullmatch(value) is None:
        raise ValueError("sentence_id must be a positive 1-based line number")
    return value


class LibraryOwner(BaseModel):
    """Server-verified owner; never derived from a request field."""

    model_config = ConfigDict(frozen=True)

    owner_id: str = Field(min_length=1)

    @field_validator("owner_id")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("owner_id must be non-blank")
        return value


class SavedVideo(BaseModel):
    """An owner's saved video identity. No title, level or duration is claimed."""

    model_config = ConfigDict(frozen=True)

    video_id: str
    saved_at: datetime

    @field_validator("video_id")
    @classmethod
    def _canonical(cls, value: str) -> str:
        return canonical_video_id(value)


class LineProgress(BaseModel):
    """One explicitly practiced transcript line for a saved video."""

    model_config = ConfigDict(frozen=True)

    video_id: str
    sentence_id: str
    updated_at: datetime

    @field_validator("video_id")
    @classmethod
    def _canonical(cls, value: str) -> str:
        return canonical_video_id(value)

    @field_validator("sentence_id")
    @classmethod
    def _line(cls, value: str) -> str:
        return valid_line_id(value)


class ProgressSummary(BaseModel):
    """Real, bounded summary derived only from persisted line rows."""

    model_config = ConfigDict(frozen=True)

    video_id: str
    lines_practiced: int = Field(ge=0)
    last_line_id: str | None = None

    @field_validator("video_id")
    @classmethod
    def _canonical(cls, value: str) -> str:
        return canonical_video_id(value)
