"""Repo-mapped durable adapter for private Courses ingestion jobs.

Follows the S09 #86 owner-scoped store boundary: the owner is an injected
verified value, every lookup is scoped by ``owner_id``, and a UNIQUE natural
key makes duplicate uploads converge without a check-then-insert race. Bytes
are staged atomically under ``<staging_root>/<owner>/<job_id>.bin`` before the
job is visible; no raw document is written to SQLite.

There is no Alembic revision in this slice: the table is registered on the
shared declarative Base so isolated tests build it with local ``create_all``.
Durable production migration is a separate integration step.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from english_learning_api.domain.courses import (
    AdmissionBusyError,
    CourseOwner,
    CoursesError,
    IngestionJob,
    IngestionStoreError,
    InvalidCourseInputError,
    valid_job_id,
)
from english_learning_api.infra.db.models import Base

__all__ = ['CoursesIngestionJobRow', 'SqliteCoursesIngestionStore']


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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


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
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._staging_root = Path(staging_root)
        self._max_doc_bytes = max_doc_bytes
        self._max_staged_per_owner = max_staged_per_owner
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

    def _unstage(self, owner: CourseOwner, job_id: str) -> None:
        directory = self._staging_dir(owner)
        (directory / f'{job_id}.bin').unlink(missing_ok=True)
        (directory / f'{job_id}.tmp').unlink(missing_ok=True)

    @staticmethod
    def _require_owner(owner: CourseOwner) -> None:
        if not isinstance(owner, CourseOwner):
            raise InvalidCourseInputError('owner must be a verified CourseOwner')
