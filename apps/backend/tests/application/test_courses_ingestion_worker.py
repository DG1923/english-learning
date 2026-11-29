"""#100 C1 — synthetic worker claims, retry, restart recovery and fencing.

No Alembic, no real parser dependency, no network: the store is built against
an isolated SQLite file via local schema setup and the parser port is injected.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from english_learning_api.application.courses_ingestion_worker_application import (
    ApplicationCoursesIngestionWorker,
)
from english_learning_api.domain.courses import (
    CourseOwner,
    ExtractionError,
    StaleLeaseError,
)
from english_learning_api.infra.db import get_session_factory, reset_db_engine_for_tests
from english_learning_api.infra.db.courses_ingestion_store import (
    SqliteCoursesIngestionStore,
)
from english_learning_api.shared.exception import ConflictException
from english_learning_api.shared.settings.courses import CoursesSetting

OWNER_A = CourseOwner(owner_id='own_c1_a')
OWNER_B = CourseOwner(owner_id='own_c1_b')
PDF_A = b'SYNTH-FIXTURE-PDF\nShadow one.\nShadow two.\n'
PPTX_A = b'SYNTH-FIXTURE-PPTX\nSlide one.\nSlide two.\n'
EXPECTED = ('Shadow one.', 'Shadow two.')


class Clock:
    def __init__(self) -> None:
        self.value = datetime(2026, 11, 29, tzinfo=timezone.utc)

    def now(self) -> datetime:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += timedelta(seconds=seconds)


class MarkerParser:
    """Dependency-free parser over the #97 byte markers."""

    def __init__(self, fail_reason: str | None = None) -> None:
        self.calls = 0
        self.fail_reason = fail_reason

    def extract(self, raw: bytes) -> tuple[str, ...]:
        self.calls += 1
        if self.fail_reason is not None:
            raise ExtractionError(self.fail_reason)
        lines = raw.decode('utf-8').splitlines()
        return tuple(line for line in lines[1:] if line)


@dataclass
class Rig:
    store: SqliteCoursesIngestionStore
    settings: CoursesSetting
    clock: Clock
    staging: Path

    def worker(
        self,
        worker_id: str,
        parser: MarkerParser | None = None,
    ) -> ApplicationCoursesIngestionWorker:
        return ApplicationCoursesIngestionWorker(
            store=self.store,
            parser=parser or MarkerParser(),
            worker_id=worker_id,
            settings=self.settings,
            now=self.clock.now,
        )

    def submit(
        self, owner: CourseOwner, raw: bytes, request_id: str
    ) -> tuple[str, str]:
        sha = hashlib.sha256(raw).hexdigest()
        job, _ = self.store.create(owner, raw, sha, request_id, None)
        return job.job_id, sha

    def staged(self, owner: CourseOwner, job_id: str) -> Path:
        return self.staging / owner.owner_id / f'{job_id}.bin'


@pytest.fixture
def rig(tmp_path) -> Rig:
    db_path = tmp_path / 'worker.db'
    reset_db_engine_for_tests(f'sqlite:///{db_path}')
    staging = tmp_path / 'staging'
    settings = CoursesSetting(staging_dir=str(staging), lease_seconds=10.0)
    store = SqliteCoursesIngestionStore(
        session_factory=get_session_factory(),
        staging_root=staging,
        max_doc_bytes=settings.max_doc_bytes,
        max_staged_per_owner=settings.max_staged_per_owner,
        max_attempts=settings.max_attempts,
        lease_seconds=settings.lease_seconds,
    )
    return Rig(store=store, settings=settings, clock=Clock(), staging=staging)


def test_bounded_claim_and_no_duplicate_output(rig: Rig) -> None:
    """A worker processes one job at a time and never writes items twice."""
    first, _ = rig.submit(OWNER_A, PDF_A, 'req-1')
    second, _ = rig.submit(OWNER_A, PPTX_A, 'req-2')
    nested: list[str] = []

    class ReentrantParser(MarkerParser):
        def extract(self, raw: bytes) -> tuple[str, ...]:
            nested.append(worker.run_once().outcome)
            return super().extract(raw)

    worker = rig.worker('w1', ReentrantParser())
    outcome = worker.run_once()
    assert nested == ['busy']
    assert outcome.job_id == first and outcome.outcome == 'completed'
    assert outcome.item_count == 2
    following = worker.run_once()
    assert following.job_id == second and following.outcome == 'completed'
    assert worker.run_once().outcome == 'idle'
    assert rig.store.items(OWNER_A, first) == EXPECTED
    assert rig.store.items(OWNER_A, second) == ('Slide one.', 'Slide two.')
    assert rig.store.get(OWNER_A, first).state == 'completed'  # type: ignore[union-attr]


def test_restart_recovers_lease_without_reupload_or_duplicate(rig: Rig) -> None:
    """A fresh worker resumes an expired lease from the same staged bytes."""
    job_id, sha = rig.submit(OWNER_B, PDF_A, 'req-restart')
    parser = MarkerParser()
    first = rig.worker('w1', parser)
    claim = first.claim()
    assert claim is not None and claim.job_id == job_id
    assert rig.store.get(OWNER_B, job_id).state == 'processing'  # type: ignore[union-attr]

    rig.clock.advance(rig.settings.lease_seconds + 1)
    second = rig.worker('w2', parser)
    recovered = second.recover()
    assert recovered.requeued == (job_id,) and recovered.failed_staging == ()
    result = second.run_once()
    assert result.outcome == 'completed' and result.job_id == job_id
    assert parser.calls == 1  # extraction happened once, after restart
    assert rig.store.items(OWNER_B, job_id) == EXPECTED
    assert sha == hashlib.sha256(PDF_A).hexdigest()  # no re-upload or parser swap
    assert not rig.staged(OWNER_B, job_id).exists()


def test_staging_missing_and_hash_mismatch_fail_closed(rig: Rig) -> None:
    """Lost or altered scratch bytes never produce an extraction."""
    lost, _ = rig.submit(OWNER_A, PDF_A, 'req-lost')
    altered, _ = rig.submit(OWNER_B, PDF_A, 'req-altered')
    worker = rig.worker('w1')
    assert worker.claim().job_id == lost  # type: ignore[union-attr]
    # A second worker can claim the other queued job; recovery sees both leases.
    assert rig.store.claim('w2', rig.clock.now()).job_id == altered  # type: ignore[union-attr]
    rig.staged(OWNER_A, lost).unlink()
    rig.staged(OWNER_B, altered).write_bytes(b'tampered')

    rig.clock.advance(rig.settings.lease_seconds + 1)
    recovered = rig.worker('w2').recover()
    assert set(recovered.failed_staging) == {lost, altered}
    assert recovered.requeued == ()
    assert rig.store.get(OWNER_A, lost).failure_reason == 'staging_missing'  # type: ignore[union-attr]
    assert rig.worker('w3').run_once().outcome == 'idle'
    assert rig.store.items(OWNER_A, lost) == ()
    assert rig.store.items(OWNER_B, altered) == ()


def test_bounded_retry_and_terminal_staging_cleanup(rig: Rig) -> None:
    """A retry reuses staged bytes; the attempt cap makes failure terminal."""
    job_id, _ = rig.submit(OWNER_A, PDF_A, 'req-retry')
    parser = MarkerParser(fail_reason='invalid_format')
    worker = rig.worker('w1', parser)

    assert worker.run_once().outcome == 'invalid_format'
    assert rig.staged(OWNER_A, job_id).exists()  # retryable: bytes retained
    assert worker.retry(OWNER_A, job_id).state == 'queued'
    assert worker.run_once().outcome == 'invalid_format'
    assert not rig.staged(OWNER_A, job_id).exists()  # terminal: bytes removed
    assert parser.calls == rig.settings.max_attempts
    with pytest.raises(ConflictException):
        worker.retry(OWNER_A, job_id)
    assert rig.store.get(OWNER_A, job_id).state == 'failed'  # type: ignore[union-attr]
    assert rig.store.items(OWNER_A, job_id) == ()


def test_owner_scope_is_enforced_on_every_path(rig: Rig) -> None:
    """Identical content for two owners yields two private item sets."""
    job_a, _ = rig.submit(OWNER_A, PDF_A, 'req-a')
    job_b, _ = rig.submit(OWNER_B, PDF_A, 'req-b')
    worker = rig.worker('w1')
    assert worker.run_once().job_id == job_a
    assert worker.run_once().job_id == job_b
    assert rig.store.items(OWNER_A, job_a) == EXPECTED
    assert rig.store.items(OWNER_B, job_b) == EXPECTED
    assert rig.store.items(OWNER_A, job_b) == ()
    assert rig.store.items(OWNER_B, job_a) == ()
    assert rig.store.get(OWNER_B, job_a) is None
    assert rig.store.retry(OWNER_B, job_a) is None
    assert rig.staged(OWNER_A, job_b).exists() is False


def test_stale_lease_cannot_write(rig: Rig) -> None:
    """A fenced-out claim cannot finish or fail a requeued job."""
    job_id, _ = rig.submit(OWNER_A, PDF_A, 'req-fence')
    first = rig.worker('w1')
    stale = first.claim()
    assert stale is not None
    rig.clock.advance(rig.settings.lease_seconds + 1)
    assert rig.worker('w2').recover().requeued == (job_id,)
    with pytest.raises(StaleLeaseError):
        rig.store.finish(stale, ('stale',), rig.clock.now())
    with pytest.raises(StaleLeaseError):
        rig.store.fail(stale, 'invalid_format', rig.clock.now())
    # A fresh worker takes a different lease and can still complete the job.
    final = rig.worker('w3')
    result = final.run_once()
    assert result.outcome == 'completed' and result.job_id == job_id
    assert rig.store.items(OWNER_A, job_id) == EXPECTED
