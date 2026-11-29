"""Wire response shapes for the S04 #61 review contract."""
from __future__ import annotations

from pydantic import BaseModel


class ReviewReceiptOut(BaseModel):
    """201/200 body for a review submission."""

    saved: bool = True
    idempotency_key: str
    word_id: str
    rating: str
    reviewed_at: str
    due_at: str


class ProgressOut(BaseModel):
    """Owner-scoped current progress for one stable word."""

    word_id: str
    rating: str
    reviewed_at: str
    due_at: str


class ProgressPageOut(BaseModel):
    """Bounded owner-scoped progress list."""

    items: list[ProgressOut]
    total: int
