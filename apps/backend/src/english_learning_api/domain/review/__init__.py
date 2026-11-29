"""S04 #35 review domain: verified owner, immutable contract and narrow port.

No HTTP route, auth dependency, DB adapter or shared wiring lives here. The
future #72 integration constructs ``VerifiedOwner`` from a verified credential
and injects a durable ``ReviewStore`` plus an authoritative ``UtcClock``.
"""
from __future__ import annotations

from english_learning_api.domain.review.clock import SystemUtcClock
from english_learning_api.domain.review.models import (
    CALLER_OWNER_FIELDS,
    MAX_PROGRESS_LOOKUP_LIMIT,
    REVIEW_INTERVALS,
    VALID_RATINGS,
    ProgressPage,
    ProgressRecord,
    Rating,
    ReviewCommitResult,
    ReviewReceipt,
    ReviewSubmissionInput,
    VerifiedOwner,
    canonical_uuid4,
)
from english_learning_api.domain.review.ports import (
    IdempotencyConflictError,
    InvalidOwnerError,
    InvalidReviewInputError,
    ReviewError,
    ReviewNotFoundError,
    ReviewStore,
    ReviewStoreError,
    UtcClock,
)
from english_learning_api.domain.review.service import ReviewService

__all__ = [
    "CALLER_OWNER_FIELDS",
    "MAX_PROGRESS_LOOKUP_LIMIT",
    "REVIEW_INTERVALS",
    "VALID_RATINGS",
    "IdempotencyConflictError",
    "InvalidOwnerError",
    "InvalidReviewInputError",
    "ProgressPage",
    "ProgressRecord",
    "Rating",
    "ReviewCommitResult",
    "ReviewError",
    "ReviewNotFoundError",
    "ReviewReceipt",
    "ReviewService",
    "ReviewStore",
    "ReviewStoreError",
    "ReviewSubmissionInput",
    "SystemUtcClock",
    "UtcClock",
    "VerifiedOwner",
    "canonical_uuid4",
]
