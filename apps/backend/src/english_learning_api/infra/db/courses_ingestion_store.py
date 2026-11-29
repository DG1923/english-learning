"""Repo-mapped durable adapter for private Courses ingestion jobs.

Follows the S09 #86 owner-scoped store boundary: the owner is an injected
verified value, every lookup is scoped by ``owner_id``, and a UNIQUE natural
key makes duplicate uploads converge without a check-then-insert race. Bytes
are staged atomically under ``<staging_root>/<owner>/<job_id>.bin`` before the
job is visible; no raw document is written to SQLite.

Job steps are fenced by a lease token: a stale lease cannot finish, fail or
requeue a job. Items are committed with the completion transition in one
transaction, so a partial extraction never becomes visible. There is no Alembic
revision in this slice: the tables are registered on the shared declarative
Base so isolated tests build them with local ``create_all``. Durable production
migration is a separate integration step.
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKeyConstraint,
    Integer,
    String,
    Text,
    UniqueConstraint,
    delete,
    or_,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from english_learning_api.domain.courses import (
    AdmissionBusyError,
    CourseOwner,
    CoursesError,
    IngestionClaim,
    IngestionJob,
    IngestionStoreError,
    InvalidCourseInputError,
    RecoveryResult,
    RETRYABLE_STATES,
    STALE_LEASE_REASON,
    STAGING_MISSING_REASON,
    TERMINAL_STATES,
    StagingMissingError,
    StaleLeaseError,
    valid_job_id,
)
from english_learning_api.infra.db.models import Base

__all__ = [
    'CoursesIngestionItemRow',
    'CoursesIngestionJobRow',
    'SqliteCoursesIngestionStore',
]


class CoursesIngestionJobRow(Base):
    """One admitted job per verified owner and content hash."""

    __tablename__ = 'courses_ingestion_jobs'
    __table_args__ = (
        UniqueConstraint(
            'owner_id', 'content_sha256', name='uq_courses_ingestion_owner_sha'
        ),
    )

    job_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    client_request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    item_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lease_token: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Epoch seconds keep lease comparison identical on SQLite and PostgreSQL.
    lease_expires_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CoursesIngestionItemRow(Base):
    """Ordered extracted text slices, tied to one job with cascade delete."""

    __tablename__ = 'courses_ingestion_items'
    __table_args__ = (
        ForeignKeyConstraint(
            ['job_id'],
            ['courses_ingestion_jobs.job_id'],
            ondelete='CASCADE',
            name='fk_courses_ingestion_item_job',
        ),
    )

    job_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _from_storage(value: datetime) -> datetime:
    """SQLite drops tzinfo; restore authoritative UTC on read."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _job(row: CoursesIngestionJobRow) -> IngestionJob:
    return IngestionJob(
        job_id=row.job_id,
        state=row.state,
        attempts=row.attempts,
        created_at=_from_storage(row.created_at),
        updated_at=_from_storage(row.updated_at),
        failure_reason=row.failure_reason,
        item_count=row.item_count,
    )


class SqliteCoursesIngestionStore:
    """SQLAlchemy adapter implementing ``IngestionStore`` with bounded scratch."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        staging_root: Path,
        max_doc_bytes: int,
        max_staged_per_owner: int,
        max_attempts: int,
        lease_seconds: float,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._staging_root = Path(staging_root)
        self._max_doc_bytes = max_doc_bytes
        self._max_staged_per_owner = max_staged_per_owner
        self._max_attempts = max_attempts
        self._lease_seconds = lease_seconds
        self._now = now or _utc_now

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with self._session_factory() as session:
            yield session

    def create(
        self,
        owner: CourseOwner,
        raw: bytes,
        content_sha256: str,
        client_request_id: str,
        title: str | None,
    ) -> tuple[IngestionJob, bool]:
        """Stage bytes and insert one queued job, converging on a replay.

        The UNIQUE(owner_id, content_sha256) constraint is the authority: a
        concurrent loser rolls back, removes its own scratch file and returns
        the committed winner instead of a second job.
        """
        self._require_owner(owner)
        scope = (
            CoursesIngestionJobRow.owner_id == owner.owner_id,
            CoursesIngestionJobRow.content_sha256 == content_sha256,
        )
        job_id = ''
        try:
            with self._session() as session:
                existing = session.scalar(select(CoursesIngestionJobRow).where(*scope))
                if existing is not None:
                    return _job(existing), False
                candidate = uuid4().hex
                self._stage(owner, candidate, raw)
                job_id = candidate
                now = self._now()
                row = CoursesIngestionJobRow(
                    job_id=job_id,
                    owner_id=owner.owner_id,
                    content_sha256=content_sha256,
                    client_request_id=client_request_id,
                    title=title,
                    state='queued',
                    attempts=0,
                    failure_reason=None,
                    item_count=0,
                    lease_token=None,
                    lease_expires_at=None,
                    created_at=now,
                    updated_at=now,
                )
                session.add(row)
                try:
                    session.commit()
                except IntegrityError:
                    session.rollback()
                    self._unstage(owner, job_id)
                    winner = session.scalar(select(CoursesIngestionJobRow).where(*scope))
                    if winner is None:
                        raise IngestionStoreError(
                            'unique conflict without a committed job'
                        )
                    return _job(winner), False
                return _job(row), True
        except CoursesError:
            if job_id:
                self._unstage(owner, job_id)
            raise
        except SQLAlchemyError as exc:
            if job_id:
                self._unstage(owner, job_id)
            raise IngestionStoreError(f'failed to create ingestion job: {exc}') from exc

    def get(self, owner: CourseOwner, job_id: str) -> IngestionJob | None:
        """Return this owner's job only; another owner's id reads as ``None``."""
        self._require_owner(owner)
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise InvalidCourseInputError(str(exc)) from exc
        try:
            with self._session() as session:
                row = session.scalar(
                    select(CoursesIngestionJobRow).where(
                        CoursesIngestionJobRow.job_id == normalized,
                        CoursesIngestionJobRow.owner_id == owner.owner_id,
                    )
                )
                return _job(row) if row is not None else None
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to read ingestion job: {exc}') from exc

    def claim(self, worker_id: str, now: datetime) -> IngestionClaim | None:
        """Claim the oldest admissible job under a fresh lease token."""
        now_ts = now.timestamp()
        try:
            with self._session() as session:
                row = session.scalar(
                    select(CoursesIngestionJobRow)
                    .where(
                        CoursesIngestionJobRow.state == 'queued',
                        or_(
                            CoursesIngestionJobRow.lease_token.is_(None),
                            CoursesIngestionJobRow.lease_expires_at <= now_ts,
                        ),
                    )
                    .order_by(
                        CoursesIngestionJobRow.created_at,
                        CoursesIngestionJobRow.job_id,
                    )
                )
                if row is None:
                    return None
                if row.attempts >= self._max_attempts:
                    session.execute(
                        update(CoursesIngestionJobRow)
                        .where(
                            CoursesIngestionJobRow.job_id == row.job_id,
                            CoursesIngestionJobRow.state == 'queued',
                        )
                        .values(
                            state='failed',
                            failure_reason='attempts_exhausted',
                            lease_token=None,
                            lease_expires_at=None,
                            updated_at=now,
                        )
                    )
                    session.commit()
                    return None
                attempts = row.attempts + 1
                token = f'{worker_id}:{attempts}'
                result = session.execute(
                    update(CoursesIngestionJobRow)
                    .where(
                        CoursesIngestionJobRow.job_id == row.job_id,
                        CoursesIngestionJobRow.state == 'queued',
                        or_(
                            CoursesIngestionJobRow.lease_token.is_(None),
                            CoursesIngestionJobRow.lease_expires_at <= now_ts,
                        ),
                    )
                    .values(
                        state='processing',
                        attempts=attempts,
                        lease_token=token,
                        lease_expires_at=now_ts + self._lease_seconds,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    session.rollback()
                    return None
                session.commit()
                return IngestionClaim(
                    job_id=row.job_id,
                    owner=CourseOwner(owner_id=row.owner_id),
                    content_sha256=row.content_sha256,
                    lease_token=token,
                    attempts=attempts,
                )
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to claim ingestion job: {exc}') from exc

    def read_staged(
        self, owner: CourseOwner, job_id: str, content_sha256: str
    ) -> bytes:
        """Read staged bytes only when the owner and recorded hash both match."""
        self._require_owner(owner)
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise InvalidCourseInputError(str(exc)) from exc
        path = self._staging_dir(owner) / f'{normalized}.bin'
        if not path.is_file():
            raise StagingMissingError(STAGING_MISSING_REASON)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != content_sha256:
            raise StagingMissingError(f'{STAGING_MISSING_REASON}:sha_mismatch')
        return raw

    def finish(
        self, claim: IngestionClaim, items: tuple[str, ...], now: datetime
    ) -> IngestionJob:
        """Commit all extraction items and completion in one fenced transaction."""
        try:
            with self._session() as session:
                self._verify_claim(session, claim)
                session.execute(
                    delete(CoursesIngestionItemRow).where(
                        CoursesIngestionItemRow.job_id == claim.job_id
                    )
                )
                for position, text in enumerate(items):
                    session.add(
                        CoursesIngestionItemRow(
                            job_id=claim.job_id, position=position, text=text
                        )
                    )
                # Flush children before locking the parent row: on PostgreSQL
                # the FK check needs a key-share lock on the job row, and doing
                # it after the guarded UPDATE can block on that row lock.
                session.flush()
                result = session.execute(
                    update(CoursesIngestionJobRow)
                    .where(
                        CoursesIngestionJobRow.job_id == claim.job_id,
                        CoursesIngestionJobRow.owner_id == claim.owner.owner_id,
                        CoursesIngestionJobRow.state == 'processing',
                        CoursesIngestionJobRow.lease_token == claim.lease_token,
                    )
                    .values(
                        state='completed',
                        item_count=len(items),
                        failure_reason=None,
                        lease_token=None,
                        lease_expires_at=None,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    session.rollback()
                    raise StaleLeaseError(STALE_LEASE_REASON)
                session.commit()
                return self._require_job(session, claim.owner.owner_id, claim.job_id)
        except (CoursesError, StaleLeaseError):
            raise
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to finish ingestion job: {exc}') from exc

    def fail(self, claim: IngestionClaim, reason: str, now: datetime) -> IngestionJob:
        """Mark a fenced claim failed with a stable reason and release its lease."""
        try:
            with self._session() as session:
                self._verify_claim(session, claim)
                result = session.execute(
                    update(CoursesIngestionJobRow)
                    .where(
                        CoursesIngestionJobRow.job_id == claim.job_id,
                        CoursesIngestionJobRow.owner_id == claim.owner.owner_id,
                        CoursesIngestionJobRow.state == 'processing',
                        CoursesIngestionJobRow.lease_token == claim.lease_token,
                    )
                    .values(
                        state='failed',
                        failure_reason=reason,
                        lease_token=None,
                        lease_expires_at=None,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    session.rollback()
                    raise StaleLeaseError(STALE_LEASE_REASON)
                session.commit()
                return self._require_job(session, claim.owner.owner_id, claim.job_id)
        except StaleLeaseError:
            raise
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to fail ingestion job: {exc}') from exc

    def recover(self, now: datetime) -> RecoveryResult:
        """Requeue expired leases with intact bytes; fail lost bytes closed."""
        now_ts = now.timestamp()
        requeued: list[str] = []
        failed_staging: list[str] = []
        try:
            with self._session() as session:
                rows = session.scalars(
                    select(CoursesIngestionJobRow).where(
                        CoursesIngestionJobRow.state == 'processing',
                        CoursesIngestionJobRow.lease_expires_at <= now_ts,
                    )
                ).all()
                for row in rows:
                    owner = CourseOwner(owner_id=row.owner_id)
                    try:
                        self.read_staged(
                            owner, row.job_id, row.content_sha256
                        )
                    except StagingMissingError:
                        session.execute(
                            update(CoursesIngestionJobRow)
                            .where(
                                CoursesIngestionJobRow.job_id == row.job_id,
                                CoursesIngestionJobRow.state == 'processing',
                            )
                            .values(
                                state='failed',
                                failure_reason=STAGING_MISSING_REASON,
                                lease_token=None,
                                lease_expires_at=None,
                                updated_at=now,
                            )
                        )
                        failed_staging.append(row.job_id)
                        continue
                    session.execute(
                        update(CoursesIngestionJobRow)
                        .where(
                            CoursesIngestionJobRow.job_id == row.job_id,
                            CoursesIngestionJobRow.state == 'processing',
                        )
                        .values(
                            state='queued',
                            lease_token=None,
                            lease_expires_at=None,
                            updated_at=now,
                        )
                    )
                    requeued.append(row.job_id)
                session.commit()
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to recover ingestion jobs: {exc}') from exc
        return RecoveryResult(
            requeued=tuple(requeued), failed_staging=tuple(failed_staging)
        )

    def retry(self, owner: CourseOwner, job_id: str) -> IngestionJob | None:
        """Requeue a bounded failed/cancelled job without a second row."""
        self._require_owner(owner)
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise InvalidCourseInputError(str(exc)) from exc
        try:
            with self._session() as session:
                result = session.execute(
                    update(CoursesIngestionJobRow)
                    .where(
                        CoursesIngestionJobRow.job_id == normalized,
                        CoursesIngestionJobRow.owner_id == owner.owner_id,
                        CoursesIngestionJobRow.state.in_(RETRYABLE_STATES),
                        CoursesIngestionJobRow.attempts < self._max_attempts,
                    )
                    .values(
                        state='queued',
                        failure_reason=None,
                        lease_token=None,
                        lease_expires_at=None,
                        updated_at=self._now(),
                    )
                )
                if result.rowcount != 1:
                    session.rollback()
                    return None
                session.commit()
                return self._require_job(session, owner.owner_id, normalized)
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to retry ingestion job: {exc}') from exc

    def items(self, owner: CourseOwner, job_id: str) -> tuple[str, ...]:
        """Return this owner's stored items; another owner's job reads empty."""
        self._require_owner(owner)
        try:
            normalized = valid_job_id(job_id)
        except ValueError as exc:
            raise InvalidCourseInputError(str(exc)) from exc
        try:
            with self._session() as session:
                job = session.scalar(
                    select(CoursesIngestionJobRow).where(
                        CoursesIngestionJobRow.job_id == normalized,
                        CoursesIngestionJobRow.owner_id == owner.owner_id,
                    )
                )
                if job is None:
                    return ()
                rows = session.scalars(
                    select(CoursesIngestionItemRow)
                    .where(CoursesIngestionItemRow.job_id == normalized)
                    .order_by(CoursesIngestionItemRow.position)
                ).all()
                return tuple(row.text for row in rows)
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to read ingestion items: {exc}') from exc

    def delete_terminal_staging(self) -> int:
        """Delete bytes for terminal jobs; retryable failures keep theirs."""
        removed = 0
        try:
            with self._session() as session:
                rows = session.execute(
                    select(
                        CoursesIngestionJobRow.job_id,
                        CoursesIngestionJobRow.owner_id,
                        CoursesIngestionJobRow.state,
                        CoursesIngestionJobRow.attempts,
                        CoursesIngestionJobRow.failure_reason,
                    )
                ).all()
            for job_id, owner_id, state, attempts, reason in rows:
                terminal = state in TERMINAL_STATES and (
                    state != 'failed'
                    or attempts >= self._max_attempts
                    or reason in {'attempts_exhausted', STAGING_MISSING_REASON}
                )
                if terminal:
                    removed += self._unstage(CourseOwner(owner_id=owner_id), job_id)
        except SQLAlchemyError as exc:
            raise IngestionStoreError(f'failed to clean staging: {exc}') from exc
        return removed

    @staticmethod
    def _require_job(
        session: Session, owner_id: str, job_id: str
    ) -> IngestionJob:
        row = session.scalar(
            select(CoursesIngestionJobRow).where(
                CoursesIngestionJobRow.job_id == job_id,
                CoursesIngestionJobRow.owner_id == owner_id,
            )
        )
        if row is None:
            raise IngestionStoreError('job disappeared after a fenced write')
        return _job(row)

    @staticmethod
    def _verify_claim(session: Session, claim: IngestionClaim) -> None:
        row = session.scalar(
            select(CoursesIngestionJobRow).where(
                CoursesIngestionJobRow.job_id == claim.job_id
            )
        )
        if (
            row is None
            or row.owner_id != claim.owner.owner_id
            or row.state != 'processing'
            or row.lease_token != claim.lease_token
        ):
            raise StaleLeaseError(STALE_LEASE_REASON)

    def _staging_dir(self, owner: CourseOwner) -> Path:
        path = self._staging_root / owner.owner_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _stage(self, owner: CourseOwner, job_id: str, raw: bytes) -> Path:
        """Write synthetic bytes atomically under an owner-scoped cap."""
        if len(raw) > self._max_doc_bytes:
            raise InvalidCourseInputError(f'too_large:{len(raw)}')
        directory = self._staging_dir(owner)
        staged = list(directory.glob('*.bin'))
        if job_id not in {path.stem for path in staged}:
            if len(staged) >= self._max_staged_per_owner:
                raise AdmissionBusyError('admission_busy:staging_full')
        path = directory / f'{job_id}.bin'
        temporary = directory / f'{job_id}.tmp'
        temporary.write_bytes(raw)
        temporary.replace(path)
        return path

    def _unstage(self, owner: CourseOwner, job_id: str) -> int:
        directory = self._staging_root / owner.owner_id
        removed = 0
        for suffix in ('.bin', '.tmp'):
            path = directory / f'{job_id}{suffix}'
            if path.exists():
                path.unlink()
                removed += 1
        return removed

    @staticmethod
    def _require_owner(owner: CourseOwner) -> None:
        if not isinstance(owner, CourseOwner):
            raise InvalidCourseInputError('owner must be a verified CourseOwner')
