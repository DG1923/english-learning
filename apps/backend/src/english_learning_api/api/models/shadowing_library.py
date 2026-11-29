"""S09 #86 response shapes. No title, level or duration is asserted."""
from __future__ import annotations

from english_learning_api.shared.base_model import BaseModel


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
