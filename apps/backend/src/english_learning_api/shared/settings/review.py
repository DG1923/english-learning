"""S04 #35/#62 — runtime flag for the authenticated review API.

Default off: the write/read surface is disabled until the operator opts in,
which is the rollback switch for this feature. Identity remains a separate,
independently gated prerequisite (#72); with identity disabled the review
routes are still fail-closed through the principal dependency.
"""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class ReviewSetting(BaseSettings):
    """Feature flag for the owner-scoped review endpoints.

    Override via env with ``REVIEW_ENABLED=true``. All fields have defaults.

    Attributes:
        enabled: Register the review API routes when true; omit them otherwise.
    """

    model_config = SettingsConfigDict(
        env_prefix="REVIEW_",
        frozen=True,
        extra="ignore",
    )

    enabled: bool = False
