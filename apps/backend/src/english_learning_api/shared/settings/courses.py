"""#100 — runtime flag and bounds for the private Courses ingestion slice.

Default off: the upload/job-read routes are not registered until an operator
sets ``COURSES_ENABLED=true``. Identity remains an independent prerequisite;
with identity disabled these routes are still fail-closed through the verified
principal dependency. No durable retention period is chosen here.
"""
from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CoursesSetting(BaseSettings):
    """Feature flag and hard bounds for private course uploads.

    Override via env with the ``COURSES_`` prefix, e.g.
    ``COURSES_ENABLED=true``. All fields have defaults.

    Attributes:
        enabled: Register the ingestion API routes when true; omit them otherwise.
        staging_dir: Owner-scoped scratch root for bytes staged before the
            ``queued`` response. Tests point this at an isolated temp directory.
        max_doc_bytes: Per-document byte cap; larger payloads are rejected.
        max_staged_per_owner: Cap on unconsumed staged files per verified owner.
        max_attempts: Bounded processing attempts per job, including retries.
        lease_seconds: Lease lifetime for a claimed job before recovery may
            requeue it from intact staged bytes.
        max_items_per_job: Cap on persisted text slices from one document.
        parser_mode: ``synthetic`` (marker-only, default) or ``real`` (pinned
            pypdf/python-pptx adapters). No OCR or model call in either mode.
        poll_seconds: Bounded idle wait between worker passes when enabled.
    """

    model_config = SettingsConfigDict(
        env_prefix='COURSES_',
        frozen=True,
        extra='ignore',
    )

    enabled: bool = False
    staging_dir: str = './courses_staging'
    max_doc_bytes: int = Field(default=4096, gt=0, le=1_000_000)
    max_staged_per_owner: int = Field(default=2, gt=0, le=20)
    max_attempts: int = Field(default=2, gt=0, le=10)
    lease_seconds: float = Field(default=60.0, gt=0.0, le=3600.0)
    max_items_per_job: int = Field(default=200, gt=0, le=1000)
    parser_mode: Literal['synthetic', 'real'] = 'synthetic'
    poll_seconds: float = Field(default=1.0, gt=0.0, le=60.0)
