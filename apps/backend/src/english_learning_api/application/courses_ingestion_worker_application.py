"""Application boundary for the private #100 ingestion worker.

One application instance owns at most one active claim. A pass claims a
fenced queued job, reads its hash-verified staged bytes, extracts ordered text
through an injected :class:`DocumentParser`, and commits items with completion
in one store transaction. Typed parse failures keep the bytes for a bounded
retry; lost bytes fail closed. The worker is never started by this module —
lifecycle wiring and a real parser remain separate integration steps.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone

from english_learning_api.domain.courses import (
    CourseOwner,
    DocumentParser,
    ExtractionError,
    IngestionClaim,
    IngestionJob,
    IngestionStore,
    IngestionStoreError,
    RecoveryResult,
    STAGING_MISSING_REASON,
    StagingMissingError,
    StaleLeaseError,
    WorkerOutcome,
)
from english_learning_api.shared.exception import (
    ConflictException,
    InfrastructureException,
)
from english_learning_api.shared.settings.courses import CoursesSetting


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ApplicationCoursesIngestionWorker:
    """Bounded, restart-safe processing of already staged private uploads."""

    def __init__(
        self,
        store: IngestionStore,
        parser: DocumentParser,
        worker_id: str,
        settings: CoursesSetting,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._store = store
        self._parser = parser
        self._worker_id = worker_id
        self._settings = settings
        self._now = now or _utc_now
        self._active: IngestionClaim | None = None

    def claim(self) -> IngestionClaim | None:
        """Claim one queued job; a second claim on this worker is refused."""
        if self._active is not None:
            return None
        claim = self._store.claim(self._worker_id, self._now())
        if claim is not None:
            self._active = claim
        return claim

    def recover(self) -> RecoveryResult:
        """Requeue expired leases from intact bytes after a worker restart."""
        return self._store.recover(self._now())

    def run_once(self) -> WorkerOutcome:
        """Process at most one claimed job and release the in-memory guard."""
        claim = self.claim()
        if claim is None:
            self._store.delete_terminal_staging()
            outcome = 'busy' if self._active is not None else 'idle'
            return WorkerOutcome(outcome=outcome)
        item_count = 0
        try:
            raw = self._store.read_staged(
                claim.owner, claim.job_id, claim.content_sha256
            )
            items = self._parser.extract(raw)
            if not items:
                raise ExtractionError('extraction_empty')
            if len(items) > self._settings.max_items_per_job:
                raise ExtractionError('too_many_items')
            job = self._store.finish(claim, items, self._now())
            item_count = job.item_count
            outcome = 'completed'
        except ExtractionError as exc:
            self._store.fail(claim, exc.reason, self._now())
            outcome = exc.reason
        except StagingMissingError:
            self._store.fail(claim, STAGING_MISSING_REASON, self._now())
            outcome = STAGING_MISSING_REASON
        except StaleLeaseError:
            outcome = 'stale_lease'
        except IngestionStoreError as exc:
            raise InfrastructureException(str(exc)) from exc
        finally:
            self._active = None
            self._store.delete_terminal_staging()
        return WorkerOutcome(
            outcome=outcome,
            job_id=claim.job_id,
            attempts=claim.attempts,
            item_count=item_count,
        )

    def retry(self, owner: CourseOwner, job_id: str) -> IngestionJob:
        """Requeue a bounded failure; the job id never changes."""
        job = self._store.retry(owner, job_id)
        if job is None:
            raise ConflictException('attempts_exhausted')
        return job
