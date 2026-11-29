"""Courses C1 — immutable ingestion value objects and typed failures.

The owner is always injected from a verified #72 principal; no request field
can select an account. A job's natural key is ``(owner_id, content_sha256)``,
so a replayed upload converges on one row without a check-then-insert race.
"""
from __future__ import annotations

import re
from datetime import datetime

from pydantic import ConfigDict, Field, field_validator

from english_learning_api.shared.base_model import BaseModel

JOB_ID_RE = re.compile(r'^[0-9a-f]{32}$')
OWNER_ID_RE = re.compile(r'^[A-Za-z0-9_-]{1,64}$')
CLIENT_REQUEST_ID_RE = re.compile(r'^[A-Za-z0-9._:-]{1,64}$')
MAX_TITLE_CHARS = 200
JOB_STATES = frozenset({'queued', 'processing', 'completed', 'failed', 'cancelled'})


class CoursesError(Exception):
    """Base class for every failure in the courses domain."""


class InvalidCourseInputError(CoursesError):
    """Input is not in the accepted stable form."""


class IngestionStoreError(CoursesError):
    """A durable store failure, translated before leaving ``infra``."""


class AdmissionBusyError(CoursesError):
    """The bounded staging area cannot admit another document."""


def valid_job_id(value: str) -> str:
    """Return an opaque 32-hex job id or fail closed.

    The id is also used as a staging filename, so a caller-supplied path or
    traversal string must never reach the filesystem.
    """
    if not isinstance(value, str) or JOB_ID_RE.fullmatch(value) is None:
        raise ValueError('job_id must be 32 lowercase hex characters')
    return value


def valid_client_request_id(value: str) -> str:
    """Return an opaque idempotency key or fail closed."""
    if not isinstance(value, str) or CLIENT_REQUEST_ID_RE.fullmatch(value) is None:
        raise ValueError('client_request_id must be 1-64 opaque id characters')
    return value


def valid_title(value: str | None) -> str | None:
    """Return a bounded optional title or fail closed."""
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > MAX_TITLE_CHARS:
        raise ValueError(f'title must be at most {MAX_TITLE_CHARS} characters')
    return value


class CourseOwner(BaseModel):
    """Server-verified owner; never derived from a request field."""

    model_config = ConfigDict(frozen=True)

    owner_id: str = Field(min_length=1, max_length=64)

    @field_validator('owner_id')
    @classmethod
    def _path_safe(cls, value: str) -> str:
        if OWNER_ID_RE.fullmatch(value) is None:
            raise ValueError('owner_id must be an opaque path-safe identifier')
        return value


class IngestionJob(BaseModel):
    """Owner-scoped job status. No raw bytes, path or document is exposed."""

    model_config = ConfigDict(frozen=True)

    job_id: str
    state: str
    attempts: int = Field(ge=0)
    created_at: datetime
    updated_at: datetime
    failure_reason: str | None = None
    item_count: int = Field(ge=0, default=0)

    @field_validator('job_id')
    @classmethod
    def _job(cls, value: str) -> str:
        return valid_job_id(value)

    @field_validator('state')
    @classmethod
    def _state(cls, value: str) -> str:
        if value not in JOB_STATES:
            raise ValueError(f'unknown ingestion state {value!r}')
        return value
