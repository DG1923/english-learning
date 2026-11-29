"""S04 #35 review domain service: owner-scoped commit and current reads."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta

from pydantic import ConfigDict

from english_learning_api.domain.review.models import (
    MAX_PROGRESS_LOOKUP_LIMIT,
    REVIEW_INTERVALS,
    ProgressPage,
    ProgressRecord,
    ReviewCommitResult,
    ReviewReceipt,
    ReviewSubmissionInput,
    VerifiedOwner,
)
from english_learning_api.domain.review.ports import (
    InvalidOwnerError,
    InvalidReviewInputError,
    ReviewNotFoundError,
    ReviewStore,
    UtcClock,
)
from english_learning_api.shared.base_model import BaseModel


class ReviewService(BaseModel):
    """Commit reviews and read current progress for an injected verified owner.

    The service never derives an owner from request text and never reads the
    wall clock or a client clock. The owner argument is required on every
    operation; a raw string is rejected even if it looks like a browser ID.

    Attributes:
        store: Narrow owner-scoped durable Port, injected at composition time.
        clock: Authoritative UTC clock Port, injected at composition time.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    store: ReviewStore
    clock: UtcClock

    def process(
        self, inputs: ReviewSubmissionInput, *, owner: VerifiedOwner
    ) -> ReviewCommitResult:
        """Commit one review, or replay the exact receipt for an identical key.

        Args:
            inputs: Validated submission body (no owner field).
            owner: Explicitly injected server-verified owner.

        Returns:
            Committed result, or replayed result with the original timestamps.

        Raises:
            InvalidOwnerError: ``owner`` is not a verified ``VerifiedOwner``.
            InvalidReviewInputError: The injected clock is not aware UTC.
        """
        self._require_owner(owner)
        reviewed_at = self._utc_now()
        due_at = reviewed_at + REVIEW_INTERVALS[inputs.rating]
        return self.store.commit(
            owner=owner,
            word_id=inputs.word_id,
            rating=inputs.rating,
            idempotency_key=inputs.idempotency_key,
            reviewed_at=reviewed_at,
            due_at=due_at,
        )

    def get_progress(self, owner: VerifiedOwner, word_id: str) -> ProgressRecord:
        """Return current owner-scoped progress for one stable catalog word.

        Args:
            owner: Explicitly injected server-verified owner.
            word_id: Opaque stable catalog word ID.

        Returns:
            The stored progress, projected to the four contract response fields.

        Raises:
            InvalidOwnerError: ``owner`` is not a verified ``VerifiedOwner``.
            InvalidReviewInputError: ``word_id`` is blank.
            ReviewNotFoundError: This owner has not reviewed the word.
        """
        self._require_owner(owner)
        normalized_id = self._require_word_id(word_id)
        receipt = self.store.get_current(owner, normalized_id)
        if receipt is None:
            raise ReviewNotFoundError("no review found")
        return self._to_progress(receipt)

    def list_progress(
        self,
        owner: VerifiedOwner,
        *,
        word_ids: Sequence[str],
        limit: int = MAX_PROGRESS_LOOKUP_LIMIT,
    ) -> ProgressPage:
        """Return bounded current progress for the injected owner only.

        Args:
            owner: Explicitly injected server-verified owner.
            word_ids: Opaque stable catalog word IDs to look up.
            limit: Bounded page size, between 1 and 50.

        Returns:
            Reviewed words in request order; unreviewed words are omitted.

        Raises:
            InvalidOwnerError: ``owner`` is not a verified ``VerifiedOwner``.
            InvalidReviewInputError: A word ID is blank or ``limit`` is out of bounds.
        """
        self._require_owner(owner)
        normalized_ids = tuple(self._require_word_id(word_id) for word_id in word_ids)
        if limit < 1 or limit > MAX_PROGRESS_LOOKUP_LIMIT:
            raise InvalidReviewInputError(
                f"limit must be between 1 and {MAX_PROGRESS_LOOKUP_LIMIT}"
            )
        receipts, total = self.store.list_current(owner, normalized_ids, limit)
        return ProgressPage(
            items=tuple(self._to_progress(receipt) for receipt in receipts),
            total=total,
            limit=limit,
        )

    @staticmethod
    def _require_owner(owner: VerifiedOwner) -> None:
        """Fail closed unless the owner is an explicitly verified value object."""
        if not isinstance(owner, VerifiedOwner):
            raise InvalidOwnerError("owner must be a verified VerifiedOwner")

    @staticmethod
    def _require_word_id(word_id: str) -> str:
        """Reject blank word IDs before any owner-scoped store lookup."""
        if not isinstance(word_id, str) or not word_id.strip():
            raise InvalidReviewInputError("word_id must be non-blank")
        return word_id

    def _utc_now(self) -> datetime:
        """Return an injected, timezone-aware UTC instant."""
        now: datetime = self.clock.now_utc()
        if now.tzinfo is None or now.utcoffset() != timedelta(0):
            raise InvalidReviewInputError("clock must return timezone-aware UTC")
        return now

    @staticmethod
    def _to_progress(receipt: ReviewReceipt) -> ProgressRecord:
        """Project a stored receipt to the four owner-scoped read fields."""
        return ProgressRecord(
            word_id=receipt.word_id,
            rating=receipt.rating,
            reviewed_at=receipt.reviewed_at,
            due_at=receipt.due_at,
        )
