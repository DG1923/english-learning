"""Narrow ports for S04 #35 review progress.

The durable SQLAlchemy/SQLite adapter now exists in its own module
(``infra/db/review_store.py``) and is deliberately NOT wired into shared
settings, bootstrap, dependencies or routing while #72 writes those files.
The requirements below are the contract that adapter implements.
"""
from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol, runtime_checkable

from english_learning_api.domain.review.models import (
    Rating,
    ReviewCommitResult,
    ReviewReceipt,
    VerifiedOwner,
)


class ReviewError(Exception):
    """Base class for every failure in the review domain."""


class InvalidOwnerError(ReviewError):
    """Owner was not an explicitly injected verified ``VerifiedOwner``."""


class InvalidReviewInputError(ReviewError):
    """Review input, clock or bounded-list query is invalid."""


class ReviewNotFoundError(ReviewError):
    """No review exists for this owner and word (non-disclosing, maps to 404)."""


class IdempotencyConflictError(ReviewError):
    """Owner/key already committed with a different word_id or rating (409)."""


class ReviewStoreError(ReviewError):
    """Durable store failure; the future adapter maps backend errors to this."""


@runtime_checkable
class UtcClock(Protocol):
    """Injected authoritative clock. Never read a client or wall-clock time.

    Implementations must return a timezone-aware ``datetime`` whose UTC offset
    is zero. The domain rejects naive or non-UTC values.
    """

    def now_utc(self) -> datetime:
        """Return the current server UTC instant."""
        ...


@runtime_checkable
class ReviewStore(Protocol):
    """Owner-scoped durable port for review receipts and current progress.

    Every method takes an explicit ``VerifiedOwner``. The adapter MUST scope
    every lookup and write to ``owner.owner_id``, MUST NOT perform a global
    idempotency-key lookup, and MUST NOT disclose whether another owner used a
    key (no cross-owner 403 or existence signal; owner-scoped misses are
    reported as ``None`` / ``ReviewNotFoundError``).

    **Concurrency / transaction requirements for the future adapter:**

    * ``commit`` MUST be one ATOMIC transaction backed by a UNIQUE constraint
      on ``(owner_id, idempotency_key)``. Check-then-insert without locking is
      not acceptable: two interleaved requests with the same key must converge.
    * Same owner/key/payload -> exactly one insert wins; the loser MUST receive
      the stored receipt unchanged with outcome ``replayed`` (no second write,
      no recomputed ``due_at``, no duplicate current row).
    * Same owner/key but different ``word_id`` or ``rating`` -> the losing
      request MUST raise ``IdempotencyConflictError``; committed state unchanged.
    * The same UUID under two different owners is two independent keys; each
      owner's first request MUST commit independently.
    * ``get_current`` and ``list_current`` read the stored receipt; they MUST
      NOT recompute ``due_at`` from the clock. Reload stability is a requirement.
    * ``get_receipt`` is an INTERNAL, private read scoped strictly by
      ``(verified owner ID, canonical idempotency UUID)``. It resolves the
      original receipt for an exact replay when a catalog ID can no longer be
      read. It MUST NOT query by key alone, MUST NOT be a public endpoint, and
      MUST NOT disclose another owner's receipt or even key existence (a miss
      returns ``None`` for every foreign owner). Normal writes stay insert-first.

    **Retention (chosen for this adapter):**

    * Receipts are retained ALONGSIDE review history for the lifetime of the
      account, with an append-only row per distinct key. There is NO TTL job,
      no eviction clock and therefore no TTL race: an arbitrarily old exact
      replay remains a read of the original receipt and cannot silently mutate
      committed state. The 24-hour figure in S04 #61 is a floor, not a deadline.
    * This adapter exposes no delete API and implements no account deletion.
      If a future owner-authorized account-deletion flow is approved, it must
      preserve idempotency safety (e.g. tombstones of
      ``(owner_id, idempotency_key)`` until owner IDs are proven never
      reassigned); that is out of scope here.
    * Adapter errors MUST be translated to ``ReviewStoreError`` before leaving
      ``infra``; no SQL, driver or SDK exception reaches the domain.
    """

    def get_current(self, owner: VerifiedOwner, word_id: str) -> ReviewReceipt | None:
        """Return the owner's stored receipt for ``word_id``, or ``None``.

        Args:
            owner: Explicitly injected verified owner.
            word_id: Opaque stable catalog word ID.

        Returns:
            The unchanged stored receipt, or ``None`` for an owner-scoped miss.
        """
        ...

    def get_receipt(self, owner: VerifiedOwner, idempotency_key: str) -> ReviewReceipt | None:
        """Return the owner's original receipt for a canonical key, or ``None``.

        Args:
            owner: Explicitly injected verified owner; the read is owner-scoped.
            idempotency_key: Client UUID v4 key; canonicalized before lookup.

        Returns:
            The original stored receipt, or ``None`` for this owner and key.
        """
        ...

    def list_current(
        self, owner: VerifiedOwner, word_ids: Sequence[str], limit: int
    ) -> tuple[tuple[ReviewReceipt, ...], int]:
        """Return ``(reviewed_receipts, total_reviewed)`` for one owner.

        Unreviewed requested words are omitted. Results follow request order.

        Args:
            owner: Explicitly injected verified owner.
            word_ids: Opaque stable catalog word IDs to look up.
            limit: Maximum number of receipts to return.
        """
        ...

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
        """Atomically commit one review or replay its original receipt.

        Args:
            owner: Explicitly injected verified owner; part of the unique key.
            word_id: Opaque stable catalog word ID.
            rating: ``again`` or ``got_it``.
            idempotency_key: Client-generated UUID v4 key; the adapter
                canonicalizes it before storage and lookup.
            reviewed_at: Server UTC review time from the injected clock.
            due_at: Server UTC next-due time already computed by the domain.

        Returns:
            ``committed`` with the new receipt, or ``replayed`` with the exact
            original receipt for an identical retry.

        Raises:
            IdempotencyConflictError: Same owner/key, different word_id/rating.
            ReviewStoreError: The durable backend failed.
        """
        ...
