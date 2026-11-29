"""#100 — guarded, owner-scoped private Courses upload and job-read API.

The owner is always the verified #72 principal; no form field or query
parameter can select an account. Routes are registered only when the
default-off Courses flag is enabled. Extraction is not wired here: a valid
upload returns ``queued`` with bytes already staged for a later worker.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile

from english_learning_api.api.helpers.courses_ingestion_deps import (
    verified_course_owner,
)
from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,
    verify_same_origin,
)
from english_learning_api.api.models.courses_ingestion import (
    IngestionCreateOut,
    IngestionJobOut,
)
from english_learning_api.application.courses_ingestion_application import (
    ApplicationCoursesIngestion,
    IngestionJob,
)
from english_learning_api.shared.exception import (
    UnauthorizedException,
    ValidationException,
)

router = APIRouter(prefix='/api/v1/courses', tags=['courses-ingestion'])
ALLOWED_SUFFIXES = frozenset({'.pdf', '.pptx'})


def _application(request: Request) -> ApplicationCoursesIngestion:
    application = getattr(request.app.state, 'courses_ingestion_application', None)
    if application is None:
        raise UnauthorizedException('courses ingestion is not configured')
    return application


def _z(value: datetime) -> str:
    return value.isoformat().replace('+00:00', 'Z')


def _job_out(job: IngestionJob) -> IngestionJobOut:
    return IngestionJobOut(
        job_id=job.job_id,
        state=job.state,
        attempts=job.attempts,
        created_at=_z(job.created_at),
        updated_at=_z(job.updated_at),
        failure_reason=job.failure_reason,
        item_count=job.item_count,
    )


def _check_filename(filename: str | None) -> None:
    """Reject an unsupported container before any byte is staged."""
    suffix = Path(filename or '').suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise ValidationException('file must have a .pdf or .pptx suffix')


@router.post('/ingestions', response_model=IngestionCreateOut)
async def submit(
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    client_request_id: str = Form(...),
    title: str | None = Form(default=None),
    principal: Any = Depends(get_current_principal),
    _origin: None = Depends(verify_same_origin),
) -> IngestionCreateOut:
    """Admit one synthetic document; an exact replay keeps the same job id."""
    _check_filename(file.filename)
    raw = await file.read()
    job, created = _application(request).submit(
        verified_course_owner(principal), raw, client_request_id, title
    )
    response.status_code = 201 if created else 200
    return IngestionCreateOut(
        job_id=job.job_id, state=job.state, replayed=not created
    )


@router.get('/ingestions/{job_id}', response_model=IngestionJobOut)
def read_job(
    job_id: str,
    request: Request,
    principal: Any = Depends(get_current_principal),
) -> IngestionJobOut:
    """Return this owner's job status; another owner's id is a 404."""
    job = _application(request).get_job(verified_course_owner(principal), job_id)
    return _job_out(job)


@router.post('/ingestions/{job_id}/retry', response_model=IngestionJobOut)
def retry_job(
    job_id: str,
    request: Request,
    principal: Any = Depends(get_current_principal),
    _origin: None = Depends(verify_same_origin),
) -> IngestionJobOut:
    """Requeue one bounded failure for this owner; the job id never changes."""
    job = _application(request).retry(verified_course_owner(principal), job_id)
    return _job_out(job)
