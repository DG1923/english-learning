from __future__ import annotations

from pydantic import BaseModel


class SentenceOut(BaseModel):
    id: str
    en: str
    vi: str | None = None
    startMs: int
    endMs: int


class TranscriptOut(BaseModel):
    video_id: str
    sentences: list[SentenceOut]