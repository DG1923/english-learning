from __future__ import annotations

from pydantic import BaseModel, Field


class TranslateIn(BaseModel):
    text: str
    source: str = "en"
    target: str = "vi"
    video_id: str | None = None
    sentence_id: str | None = None


class TranslateOut(BaseModel):
    vi: str = Field(..., description="Vietnamese translation")