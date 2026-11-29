"""Independent durable ``ReviewStore`` adapter for S04 #35.

Own table and adapter module: no shared DB base model, bootstrap, settings,
dependency wiring, router or account-deletion code is edited. Tests create
``ReviewReceiptRow`` explicitly on their own isolated SQLite file.

Boundaries:
* Owner is always an injected ``VerifiedOwner``; raw strings are rejected.
* ``word_id`` is opaque here. Catalog-reference validation belongs to the
  future application boundary (#72/#35), not to this adapter.
* Receipts are append-only and retained alongside review history: no TTL and
  no delete API, so an old exact replay cannot race an eviction. ``get_receipt``
  is an internal owner+canonical-key read, never a global key lookup.
"""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Mapped, Session, mapped_column, sessionmaker

from english_learning_api.domain.review import (
    IdempotencyConflictError,
    InvalidOwnerError,
    InvalidReviewInputError,
    Rating,
    ReviewCommitResult,
    ReviewReceipt,
    ReviewStoreError,
    VerifiedOwner,
    canonical_uuid4,
)
from english_learning_api.infra.db.models import Base

__all__ = ["ReviewReceiptRow", "SqliteReviewStore"]


class ReviewReceiptRow(Base):
    """Append-only receipt row; uniqueness is the idempotency guarantee."""

    __tablename__ = "review_receipts"
    __table_args__ = (
        UniqueConstraint(
            "owner_id", "idempotency_key", name="uq_review_owner_idempotency_key"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(128), nullable=False)
    word_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rating: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(36), nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


def _from_storage(value: datetime) -> datetime:
    """SQLite drops tzinfo; restore authoritative UTC on read."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _row_to_receipt(row: ReviewReceiptRow) -> ReviewReceipt:
    """Project a row to the immutable domain receipt with original dates."""
    return ReviewReceipt(
        word_id=row.word_id,
        rating=row.rating,  # type: ignore[arg-type]
        reviewed_at=_from_storage(row.reviewed_at),
        due_at=_from_storage(row.due_at),
        idempotency_key=row.idempotency_key,
    )


class SqliteReviewStore:
    """SQLAlchemy/SQLite adapter implementing the narrow ``ReviewStore`` Port.

    ``commit`` inserts first and relies on the composite UNIQUE constraint, so
    interleaved exact duplicates converge without a check-then-insert race.
    The loser reads the original receipt and either replays it or conflicts.

    Attributes:
        _session_factory: Repo-convention sessionmaker bound to the caller's engine.
    """

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_current(self, owner: VerifiedOwner, word_id: str) -> ReviewReceipt | None:
        """Return this owner's latest stored receipt for ``word_id``, or ``None``."""
        self._require_owner(owner)
        try:
            with self._session_factory() as session:
                row = session.scalar(
                    select(ReviewReceiptRow)
                    .where(ReviewReceiptRow.owner_id == owner.owner_id)
                    .where(ReviewReceiptRow.word_id == word_id)
                    .order_by(ReviewReceiptRow.id.desc())
                    .limit(1)
                )
                return None if row is None else _row_to_receipt(row)
        except SQLAlchemyError as exc:
            raise ReviewStoreError(f"failed to read review progress: {exc}") from exc

    def get_receipt(self, owner: VerifiedOwner, idempotency_key: str) -> ReviewReceipt | None:
        """Return the original receipt for ``(owner, canonical key)`` or ``None``."""
        self._require_owner(owner)
        key = self._canonical_key(idempotency_key)
        try:
            with self._session_factory() as session:
                row = session.scalar(
                    select(ReviewReceiptRow)
                    .where(ReviewReceiptRow.owner_id == owner.owner_id)
                    .where(ReviewReceiptRow.idempotency_key == key)
                    .order_by(ReviewReceiptRow.id.desc())
                    .limit(1)
                )
                return None if row is None else _row_to_receipt(row)
        except SQLAlchemyError as exc:
            raise ReviewStoreError(f"failed to read review receipt: {exc}") from exc

    def list_current(
        self, owner: VerifiedOwner, word_ids: Sequence[str], limit: int
    ) -> tuple[tuple[ReviewReceipt, ...], int]:
        """Return ``(latest_receipts, total_reviewed)`` in request order."""
        self._require_owner(owner)
        ordered_ids = tuple(dict.fromkeys(word_ids))
        if not ordered_ids:
            return (), 0
        try:
            with self._session_factory() as session:
                rows = session.scalars(
                    select(ReviewReceiptRow)
                    .where(ReviewReceiptRow.owner_id == owner.owner_id)
                    .where(ReviewReceiptRow.word_id.in_(ordered_ids))
                    .order_by(ReviewReceiptRow.id.desc())
                ).all()
        except SQLAlchemyError as exc:
            raise ReviewStoreError(f"failed to list review progress: {exc}") from exc

        latest: dict[str, ReviewReceipt] = {}
        for row in rows:
            if row.word_id not in latest:
                latest[row.word_id] = _row_to_receipt(row)
        items = tuple(latest[word_id] for word_id in ordered_ids if word_id in latest)
        return items[:limit], len(items)

    def commit(
        self,
        *,
        owner: VerifiedOwner,
        word_id: str,
        rating: Rating,
        idempotency_key: str,
        reviewed_at: datetime,
        due_at: datetime,
    ) -> ReviewCommitResult:
        """Atomically insert a receipt or replay/conflict on the composite key."""
        self._require_owner(owner)
        key = self._canonical_key(idempotency_key)
        stored_reviewed_at = self._require_utc(reviewed_at)
        stored_due_at = self._require_utc(due_at)
        try:
            with self._session_factory() as session:
                row = ReviewReceiptRow(
                    owner_id=owner.owner_id,
                    word_id=word_id,
                    rating=rating,
                    idempotency_key=key,
                    reviewed_at=stored_reviewed_at,
                    due_at=stored_due_at,
                )
                session.add(row)
                try:
                    session.commit()
                except IntegrityError:
                    session.rollback()
                    existing = session.scalar(
                        select(ReviewReceiptRow).where(
                            ReviewReceiptRow.owner_id == owner.owner_id,
                            ReviewReceiptRow.idempotency_key == key,
                        )
                    )
                    if existing is None:
                        raise ReviewStoreError("unique conflict without a committed receipt")
                    receipt = _row_to_receipt(existing)
                    if (receipt.word_id, receipt.rating) != (word_id, rating):
                        raise IdempotencyConflictError(
                            "idempotency_key already used with different payload"
                        )
                    return ReviewCommitResult(outcome="replayed", receipt=receipt)
                return ReviewCommitResult(outcome="committed", receipt=_row_to_receipt(row))
        except IdempotencyConflictError:
            raise
        except SQLAlchemyError as exc:
            raise ReviewStoreError(f"failed to commit review: {exc}") from exc

    @staticmethod
    def _require_owner(owner: VerifiedOwner) -> None:
        """Fail closed on raw or unverified identity values."""
        if not isinstance(owner, VerifiedOwner):
            raise InvalidOwnerError("owner must be a verified VerifiedOwner")

    @staticmethod
    def _canonical_key(value: str) -> str:
        """Canonicalize the UUID v4 key exactly as the domain validator does."""
        try:
            return canonical_uuid4(value)
        except ValueError as exc:
            raise InvalidReviewInputError(str(exc)) from exc

    @staticmethod
    def _require_utc(value: datetime) -> datetime:
        """Normalize a server-supplied aware timestamp to UTC before storage."""
        if value.tzinfo is None or value.utcoffset() is None:
            raise InvalidReviewInputError("review timestamps must be timezone-aware UTC")
        return value.astimezone(timezone.utc)
