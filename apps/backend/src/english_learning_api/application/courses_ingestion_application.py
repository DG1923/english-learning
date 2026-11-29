"""Application boundary for the private #100 Courses upload/job-read slice.

The owner is a :class:`CourseOwner` built only from a verified principal by the
API layer; no form field or query parameter can select an account. Admission
stages bytes and leaves the job ``queued``; the separately wired worker performs
extraction, and this application only admits, reads and retries jobs.
"""
from __future__ import annotations

import hashlib

from english_learning_api.domain.courses import (
    AdmissionBusyError,
    CourseOwner,
    IngestionJob,
    IngestionStore,
    IngestionStoreError,
    InvalidCourseInputError,
    RETRYABLE_STATES,
    valid_client_request_id,
    valid_job_id,
    valid_title,
)
from english_learning_api.shared.exception import (
    ConflictException,
    InfrastructureException,
    NotFoundException,
    ValidationException,
)
from english_learning_api.shared.settings.courses import CoursesSetting


class ApplicationCoursesIngestion:
    """Admit one bounded upload and read one owner-scoped job."""

    def __init__(self, store: IngestionStore, settings: CoursesSetting) -> None:
        self._store = store
        self._settings = settings

    def submit(
        self,
        owner: CourseOwner,
        raw: bytes,
        client_request_id: str,
        title: str | None = None,
    ) -> tuple[IngestionJob, bool]:
        """Admit a document for later extraction; an exact replay is harmless.

        Args:
            owner: The verified owner, never a caller-supplied value.
            raw: Synthetic document bytes staged before the response.
            client_request_id: Opaque idempotency key recorded on the job.
            title: Optional bounded display title.

        Returns:
            The admitted job and whether this call created it.

        Raises:
            ValidationException: The payload or an input field is invalid.
            ConflictException: Bounded staging is full; retry is safe.
            InfrastructureException: The durable store failed.
        """
        if not isinstance(raw, bytes) or not raw:
            raise ValidationException('file must not be empty')
        if len(raw) > self._settings.max_doc_bytes:
            raise ValidationException(f'too_large:{len(raw)}')
        try:
            request_id = valid_client_request_id(client_request_id)
            clean_title = valid_title(title)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc
        content_sha256 = hashlib.sha256(raw).hexdigest()
        try:
            return self._store.create(
                owner, raw, content_sha256, request_id, clean_title
            )
        except AdmissionBusyError as exc:
            raise ConflictException(str(exc)) from exc
        except InvalidCourseInputError as exc:
            raise ValidationException(str(exc)) from exc
        except IngestionStoreError as exc:
            raise InfrastructureException(str(exc)) from exc

    def get_job(self, owner: CourseOwner, job_id: str) -> IngestionJob:
        """Return one owner-scoped job; another owner's id is indistinguishable
        from a missing id.

        Raises:
            ValidationException: The job id is not in its stable form.
            NotFoundException: This owner has no such job.
        """
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc
        job = self._store.get(owner, normalized)
        if job is None:
            raise NotFoundException('ingestion job not found')
        return job

    def retry(self, owner: CourseOwner, job_id: str) -> IngestionJob:
        """Requeue a bounded failure on the same job; completed jobs are immutable.

        Raises:
            ValidationException: The job id is not in its stable form.
            NotFoundException: This owner has no such job.
            ConflictException: The job cannot be retried right now.
        """
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise ValidationException(str(exc)) from exc
        existing = self._store.get(owner, normalized)
        if existing is None:
            raise NotFoundException('ingestion job not found')
        if existing.state not in RETRYABLE_STATES:
            raise ConflictException('job is not retryable')
        job = self._store.retry(owner, normalized)
        if job is None:
            raise ConflictException('attempts_exhausted')
        return job
