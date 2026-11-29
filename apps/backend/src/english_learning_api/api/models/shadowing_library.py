"""S09 #86 response shapes. No title, level or duration is asserted."""
from __future__ import annotations

import re

from pydantic import field_validator, model_validator

from english_learning_api.shared.base_model import BaseModel

# Additive, opaque client token: a per-page-load session id plus a monotonically
# increasing click sequence. Never a wall clock, never an owner selector.
SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
MAX_SEQUENCE = 1_000_000


class LineProgressIn(BaseModel):
    """Optional click-order intent for a line PUT; ``{}`` stays fully valid."""

    session_id: str | None = None
    sequence: int | None = None

    @field_validator("session_id")
    @classmethod
    def _opaque_session(cls, value: str | None) -> str | None:
        if value is not None and SESSION_ID_RE.fullmatch(value) is None:
            raise ValueError(
                "session_id must be 8-64 opaque url-safe characters"
            )
        return value

    @field_validator("sequence")
    @classmethod
    def _bounded_sequence(cls, value: int | None) -> int | None:
        if value is not None and not 0 <= value <= MAX_SEQUENCE:
            raise ValueError(f"sequence must be between 0 and {MAX_SEQUENCE}")
        return value

    @model_validator(mode="after")
    def _paired(self) -> LineProgressIn:
        if (self.session_id is None) != (self.sequence is None):
            raise ValueError("session_id and sequence must be supplied together")
        return self


class SavedVideoOut(BaseModel):
    video_id: str
    saved: bool = True
    replayed: bool = False
    lines_practiced: int = 0
    last_line_id: str | None = None


class SavedVideoItemOut(BaseModel):
    video_id: str
    saved_at: str
    lines_practiced: int
    last_line_id: str | None = None


class SavedVideoPageOut(BaseModel):
    items: list[SavedVideoItemOut]
    total: int


class ProgressOut(BaseModel):
    video_id: str
    lines_practiced: int
    last_line_id: str | None = None


class LineProgressOut(BaseModel):
    video_id: str
    sentence_id: str
    saved: bool = True
    replayed: bool = False
