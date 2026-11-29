"""Immutable value objects for S04 #35 owner-scoped review progress.

The owner is never a request field: :class:`VerifiedOwner` is constructed only
from a server-verified credential by the future #72 dependency. ``word_id`` is
an opaque stable catalog ID (see ``infra/db/catalog_seed.py``); existence in the
catalog is checked by the application layer, not by this domain module.
"""
from __future__ import annotations

import uuid
from collections.abc import Mapping
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from english_learning_api.shared.base_model import BaseModel

Rating = Literal["again", "got_it"]

VALID_RATINGS: tuple[Rating, ...] = ("again", "got_it")

# Initial documented defaults for #35 (S04 #61 §5.1). These are fixed
# intervals, not adaptive scheduling; D2 remains open in the contract.
_REVIEW_INTERVALS: dict[Rating, timedelta] = {
    "again": timedelta(minutes=10),
    "got_it": timedelta(days=3),
}
REVIEW_INTERVALS: Mapping[Rating, timedelta] = MappingProxyType(_REVIEW_INTERVALS)

# Bounded progress-list ceiling from S04 #61 §4.3.
MAX_PROGRESS_LOOKUP_LIMIT = 50

CALLER_OWNER_FIELDS: tuple[str, ...] = ("user_id", "owner", "subject", "account_id")


def canonical_uuid4(value: str) -> str:
    """Return the canonical lowercase hyphenated form of a UUID v4 string.

    Uppercase, compact (hyphenless), braced and ``urn:uuid:`` spellings of the
    same UUID all map to one key. The domain validator and the durable adapter
    share this function so two spellings cannot create duplicate receipts for
    one logical idempotency key.

    Args:
        value: Client-supplied UUID v4 spelling.

    Returns:
        Canonical ``str(uuid.UUID(value))`` form.

    Raises:
        ValueError: The value is not a UUID, or is not version 4.
    """
    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValueError("idempotency_key must be a UUID v4 string") from exc
    if parsed.version != 4:
        raise ValueError("idempotency_key must be a UUID v4 string")
    return str(parsed)


class VerifiedOwner(BaseModel):
    """Server-verified owner identity; never derived from request text.

    Only the composition root for a verified application credential (#72) may
    construct this value. Browser IDs, app dev routes, fixtures and body fields
    such as ``user_id`` are NOT trusted principals and must not be passed here.

    Attributes:
        owner_id: Opaque server-owned internal owner ID from a verified principal.
    """

    model_config = ConfigDict(frozen=True)

    owner_id: str = Field(min_length=1)

    @field_validator("owner_id")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("owner_id must be non-blank")
        return value


class ReviewSubmissionInput(BaseModel):
    """Review submission body; deliberately has no owner field.

    Extra fields are forbidden so a caller-supplied ``user_id``, ``owner``,
    ``subject`` or ``account_id`` fails closed instead of being silently
    discarded (S04 #61 §1.1 / §3.6).

    Attributes:
        word_id: Opaque stable catalog word ID.
        rating: One of the two documented ratings, ``again`` or ``got_it``.
        idempotency_key: Client-generated UUID v4 key, canonicalized on validation.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    word_id: str = Field(min_length=1)
    rating: Rating
    idempotency_key: str = Field(min_length=1)

    @field_validator("word_id")
    @classmethod
    def _reject_blank_word_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("word_id must be non-blank")
        return value

    @field_validator("idempotency_key")
    @classmethod
    def _require_uuid_v4(cls, value: str) -> str:
        """Store the canonical key, not the caller's raw spelling."""
        return canonical_uuid4(value)


class ReviewReceipt(BaseModel):
    """Committed review record with original server timestamps.

    A replay returns this exact receipt; ``reviewed_at`` and ``due_at`` are
    never recomputed from a later clock reading (S04 #61 §3.3).

    Attributes:
        word_id: Opaque stable catalog word ID.
        rating: Rating committed with this key.
        reviewed_at: Server-assigned UTC review time.
        due_at: Server-assigned UTC next-due time.
        idempotency_key: Key this receipt was committed under.
    """

    model_config = ConfigDict(frozen=True)

    word_id: str = Field(min_length=1)
    rating: Rating
    reviewed_at: datetime
    due_at: datetime
    idempotency_key: str = Field(min_length=1)


class ReviewCommitResult(BaseModel):
    """Outcome of one review commit attempt.

    Attributes:
        outcome: ``committed`` for the first write, ``replayed`` for an exact
            idempotent retry that produced no new write.
        receipt: The stored receipt, unchanged on replay.
    """

    model_config = ConfigDict(frozen=True)

    outcome: Literal["committed", "replayed"]
    receipt: ReviewReceipt


class ProgressRecord(BaseModel):
    """Owner-scoped current progress for one stable catalog word.

    Attributes:
        word_id: Opaque stable catalog word ID.
        rating: Most recently committed rating for this owner and word.
        reviewed_at: Original server-assigned UTC review time.
        due_at: Stored UTC next-due time; stable across reload.
    """

    model_config = ConfigDict(frozen=True)

    word_id: str = Field(min_length=1)
    rating: Rating
    reviewed_at: datetime
    due_at: datetime


class ProgressPage(BaseModel):
    """Bounded list of owner-scoped current progress records.

    Attributes:
        items: Progress records for reviewed requested words, in request order.
        total: Number of reviewed requested words before applying ``limit``.
        limit: Applied bounded limit.
    """

    model_config = ConfigDict(frozen=True)

    items: tuple[ProgressRecord, ...]
    total: int = Field(ge=0)
    limit: int = Field(gt=0)
