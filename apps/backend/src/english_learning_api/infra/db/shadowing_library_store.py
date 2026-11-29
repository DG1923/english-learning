"""Independent durable adapter for S09 #86.

Follows the S04 #35 review-store boundary: owner is an injected verified
value, every lookup and write is scoped by ``owner_id``, and natural-key
inserts rely on UNIQUE constraints so retries converge without a
check-then-insert race. An exact retry refreshes that row's timestamp so the
Resume cursor follows the newest purposeful selection; a stale request cannot
rewind it. No audio, transcript text or caller owner is stored.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import (
    ColumnElement,
    DateTime,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
    and_,
    or_,
    select,
    text,
    update,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from english_learning_api.domain.shadowing_library import (
    InvalidLibraryInputError,
    LibraryOwner,
    LibraryStoreError,
    LineProgress,
    ProgressSummary,
    SavedVideo,
    VideoNotSavedError,
    canonical_video_id,
    valid_line_id,
)
from english_learning_api.infra.db.models import Base

__all__ = ["SavedVideoRow", "ShadowingLineProgressRow", "SqliteShadowingLibraryStore"]


class SavedVideoRow(Base):
    """One canonical video per verified owner.

    The four ``cursor_*`` columns are an additive, single-row Resume pointer.
    Keeping the pointer beside the saved video (rather than deriving it from
    line-row timestamps) lets one guarded UPDATE decide intent order atomically
    and keeps an inverted-arrival retry from rewinding Resume.
    """

    __tablename__ = "shadowing_saved_videos"
    __table_args__ = (
        UniqueConstraint("owner_id", "video_id", name="uq_shadowing_saved_owner_video"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False)
    video_id: Mapped[str] = mapped_column(String(11), nullable=False)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cursor_line_id: Mapped[str | None] = mapped_column(String(16), nullable=True)
    cursor_session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    cursor_sequence: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cursor_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ShadowingLineProgressRow(Base):
    """Practiced transcript lines, referentially tied to an owner's saved video."""

    __tablename__ = "shadowing_line_progress"
    __table_args__ = (
        UniqueConstraint(
            "owner_id", "video_id", "sentence_id", name="uq_shadowing_line_owner_video_line"
        ),
        ForeignKeyConstraint(
            ["owner_id", "video_id"],
            ["shadowing_saved_videos.owner_id", "shadowing_saved_videos.video_id"],
            ondelete="CASCADE",
            name="fk_shadowing_line_saved_video",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False)
    video_id: Mapped[str] = mapped_column(String(11), nullable=False)
    sentence_id: Mapped[str] = mapped_column(String(16), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _from_storage(value: datetime) -> datetime:
    """SQLite drops tzinfo; restore authoritative UTC on read."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _saved(row: SavedVideoRow) -> SavedVideo:
    return SavedVideo(video_id=row.video_id, saved_at=_from_storage(row.saved_at))


def _line(row: ShadowingLineProgressRow) -> LineProgress:
    return LineProgress(
        video_id=row.video_id,
        sentence_id=row.sentence_id,
        updated_at=_from_storage(row.updated_at),
    )


def _summary(
    video_id: str,
    rows: list[ShadowingLineProgressRow],
    cursor_line_id: str | None = None,
) -> ProgressSummary:
    # Distinct rows are the real practiced-line count. The cursor follows the
    # newest purposeful selection, not insert order: revisiting an already
    # counted line must become Resume's target. A stored cursor is authoritative;
    # the timestamp fallback only serves rows written before the additive
    # cursor columns existed.
    if cursor_line_id is not None:
        last_line_id = cursor_line_id
    elif rows:
        newest = max(rows, key=lambda row: (row.updated_at, row.id))
        last_line_id = newest.sentence_id
    else:
        last_line_id = None
    return ProgressSummary(
        video_id=video_id,
        lines_practiced=len(rows),
        last_line_id=last_line_id,
    )


class SqliteShadowingLibraryStore:
    """SQLAlchemy/SQLite adapter implementing ``ShadowingLibraryStore``."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @contextmanager
    def _session(self) -> Iterator[Session]:
        """Yield this adapter's session with SQLite FK checks enabled.

        The pragma is set on the checked-out connection before any statement,
        so the declared composite FK (and its cascade) is enforced at runtime.
        This is scoped to this store only; the shared engine and other features
        keep their existing behavior.
        """
        with self._session_factory() as session:
            if session.get_bind().dialect.name == "sqlite":
                session.connection().exec_driver_sql("PRAGMA foreign_keys=ON")
            yield session

    def save_video(
        self, owner: LibraryOwner, video_id: str, saved_at: datetime
    ) -> tuple[SavedVideo, bool]:
        self._require_owner(owner)
        canonical = self._canonical(video_id)
        try:
            with self._session() as session:
                row = SavedVideoRow(
                    owner_id=owner.owner_id,
                    video_id=canonical,
                    saved_at=saved_at.astimezone(timezone.utc),
                )
                session.add(row)
                try:
                    session.commit()
                except IntegrityError:
                    session.rollback()
                    existing = session.scalar(
                        select(SavedVideoRow).where(
                            SavedVideoRow.owner_id == owner.owner_id,
                            SavedVideoRow.video_id == canonical,
                        )
                    )
                    if existing is None:
                        raise LibraryStoreError(
                            "unique conflict without a committed saved video"
                        )
                    return _saved(existing), False
                return _saved(row), True
        except LibraryStoreError:
            raise
        except SQLAlchemyError as exc:
            raise LibraryStoreError(f"failed to save video: {exc}") from exc

    def list_videos(
        self, owner: LibraryOwner, limit: int
    ) -> tuple[tuple[SavedVideo, ...], Mapping[str, ProgressSummary]]:
        self._require_owner(owner)
        try:
            with self._session() as session:
                rows = session.scalars(
                    select(SavedVideoRow)
                    .where(SavedVideoRow.owner_id == owner.owner_id)
                    .order_by(SavedVideoRow.saved_at.desc(), SavedVideoRow.id.desc())
                    .limit(limit)
                ).all()
                videos = tuple(_saved(row) for row in rows)
                if not videos:
                    return (), {}
                ids = [video.video_id for video in videos]
                cursors = {row.video_id: row.cursor_line_id for row in rows}
                line_rows = session.scalars(
                    select(ShadowingLineProgressRow)
                    .where(ShadowingLineProgressRow.owner_id == owner.owner_id)
                    .where(ShadowingLineProgressRow.video_id.in_(ids))
                    .order_by(ShadowingLineProgressRow.id.asc())
                ).all()
                grouped: dict[str, list[ShadowingLineProgressRow]] = defaultdict(list)
                for line_row in line_rows:
                    grouped[line_row.video_id].append(line_row)
                summaries = {
                    video_id: _summary(
                        video_id, grouped[video_id], cursors.get(video_id)
                    )
                    for video_id in ids
                    if grouped.get(video_id)
                }
                return videos, summaries
        except SQLAlchemyError as exc:
            raise LibraryStoreError(f"failed to list saved videos: {exc}") from exc

    def record_line(
        self,
        owner: LibraryOwner,
        video_id: str,
        sentence_id: str,
        updated_at: datetime,
        session_id: str | None = None,
        sequence: int | None = None,
    ) -> tuple[LineProgress, bool]:
        self._require_owner(owner)
        canonical = self._canonical(video_id)
        line = self._line_id(sentence_id)
        practiced_at = updated_at.astimezone(timezone.utc)
        # A partial token pair cannot express intent; treat it as legacy.
        if session_id is None or sequence is None:
            session_id, sequence = None, None
        line_key = (
            ShadowingLineProgressRow.owner_id == owner.owner_id,
            ShadowingLineProgressRow.video_id == canonical,
            ShadowingLineProgressRow.sentence_id == line,
        )
        try:
            with self._session() as session:
                parent = session.scalar(
                    select(SavedVideoRow).where(
                        SavedVideoRow.owner_id == owner.owner_id,
                        SavedVideoRow.video_id == canonical,
                    )
                )
                if parent is None:
                    raise VideoNotSavedError("video is not saved for this owner")
                row = ShadowingLineProgressRow(
                    owner_id=owner.owner_id,
                    video_id=canonical,
                    sentence_id=line,
                    updated_at=practiced_at,
                )
                session.add(row)
                try:
                    session.commit()
                    created = True
                    stored = row
                except IntegrityError:
                    session.rollback()
                    # An exact retry still refreshes the row's timestamp, but
                    # distinct-line accounting and Resume are decided below.
                    session.execute(
                        update(ShadowingLineProgressRow)
                        .where(*line_key)
                        .where(ShadowingLineProgressRow.updated_at < practiced_at)
                        .values(updated_at=practiced_at)
                    )
                    session.commit()
                    existing = session.scalar(
                        select(ShadowingLineProgressRow).where(*line_key)
                    )
                    if existing is None:
                        raise LibraryStoreError(
                            "unique conflict without a committed line progress row"
                        )
                    created, stored = False, existing
                self._advance_cursor(
                    session,
                    owner.owner_id,
                    canonical,
                    line,
                    practiced_at,
                    session_id,
                    sequence,
                )
                session.commit()
                return _line(stored), created
        except (LibraryStoreError, VideoNotSavedError):
            raise
        except SQLAlchemyError as exc:
            raise LibraryStoreError(f"failed to record line progress: {exc}") from exc

    @staticmethod
    def _advance_cursor(
        session: Session,
        owner_id: str,
        video_id: str,
        line: str,
        practiced_at: datetime,
        session_id: str | None,
        sequence: int | None,
    ) -> None:
        """Atomically advance Resume only when this write is not stale.

        Within one page-load session the client's monotonically increasing
        sequence is the authority, so a delayed earlier click cannot rewind the
        cursor even though it arrives later. Across sessions (reload, another
        device) or for legacy callers there is no shared click clock; arrival
        order is the honest deterministic tie-break, and an older arrival
        cannot rewind a newer one. The single guarded UPDATE is safe under
        concurrent writes.
        """
        scope = (
            SavedVideoRow.owner_id == owner_id,
            SavedVideoRow.video_id == video_id,
        )
        conditions: list[ColumnElement[bool]] = [SavedVideoRow.cursor_line_id.is_(None)]
        if session_id is not None and sequence is not None:
            conditions.append(
                and_(
                    SavedVideoRow.cursor_session_id == session_id,
                    SavedVideoRow.cursor_sequence.is_not(None),
                    SavedVideoRow.cursor_sequence < sequence,
                )
            )
            conditions.append(
                and_(
                    or_(
                        SavedVideoRow.cursor_session_id.is_(None),
                        SavedVideoRow.cursor_session_id != session_id,
                    ),
                    or_(
                        SavedVideoRow.cursor_at.is_(None),
                        SavedVideoRow.cursor_at <= practiced_at,
                    ),
                )
            )
        else:
            conditions.append(
                or_(
                    SavedVideoRow.cursor_at.is_(None),
                    SavedVideoRow.cursor_at <= practiced_at,
                )
            )
        session.execute(
            update(SavedVideoRow)
            .where(*scope)
            .where(or_(*conditions))
            .values(
                cursor_line_id=line,
                cursor_session_id=session_id,
                cursor_sequence=sequence,
                cursor_at=practiced_at,
            )
        )

    def get_progress(
        self, owner: LibraryOwner, video_id: str
    ) -> ProgressSummary | None:
        self._require_owner(owner)
        canonical = self._canonical(video_id)
        try:
            with self._session() as session:
                parent = session.scalar(
                    select(SavedVideoRow).where(
                        SavedVideoRow.owner_id == owner.owner_id,
                        SavedVideoRow.video_id == canonical,
                    )
                )
                if parent is None:
                    return None
                rows = session.scalars(
                    select(ShadowingLineProgressRow)
                    .where(ShadowingLineProgressRow.owner_id == owner.owner_id)
                    .where(ShadowingLineProgressRow.video_id == canonical)
                    .order_by(ShadowingLineProgressRow.id.asc())
                ).all()
                if not rows:
                    return ProgressSummary(
                        video_id=canonical, lines_practiced=0, last_line_id=None
                    )
                return _summary(canonical, list(rows), parent.cursor_line_id)
        except SQLAlchemyError as exc:
            raise LibraryStoreError(f"failed to read line progress: {exc}") from exc

    def line_ids(self, owner: LibraryOwner, video_id: str) -> tuple[str, ...]:
        self._require_owner(owner)
        canonical = self._canonical(video_id)
        try:
            with self._session() as session:
                rows = session.scalars(
                    select(ShadowingLineProgressRow.sentence_id)
                    .where(ShadowingLineProgressRow.owner_id == owner.owner_id)
                    .where(ShadowingLineProgressRow.video_id == canonical)
                    .order_by(ShadowingLineProgressRow.id.asc())
                ).all()
                return tuple(rows)
        except SQLAlchemyError as exc:
            raise LibraryStoreError(f"failed to list practiced lines: {exc}") from exc

    @staticmethod
    def _require_owner(owner: LibraryOwner) -> None:
        if not isinstance(owner, LibraryOwner):
            raise InvalidLibraryInputError("owner must be a verified LibraryOwner")

    @staticmethod
    def _canonical(value: str) -> str:
        try:
            return canonical_video_id(value)
        except ValueError as exc:
            raise InvalidLibraryInputError(str(exc)) from exc

    @staticmethod
    def _line_id(value: str) -> str:
        try:
            return valid_line_id(value)
        except ValueError as exc:
            raise InvalidLibraryInputError(str(exc)) from exc
