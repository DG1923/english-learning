"""#100 response shapes: job identity and status only, never raw bytes."""
from __future__ import annotations

from english_learning_api.shared.base_model import BaseModel


class IngestionCreateOut(BaseModel):
    """Admission result; ``replayed`` marks an exact duplicate upload."""

    job_id: str
    state: str
    replayed: bool = False


class IngestionJobOut(BaseModel):
    """Bounded, owner-scoped job status with no document or staging path."""

    job_id: str
    state: str
    attempts: int
    created_at: str
    updated_at: str
    failure_reason: str | None = None
    item_count: int = 0
