"""S04 #35/#62 review API helpers: domain shape boundary and owner guard."""
from __future__ import annotations

from fastapi import Request

from english_learning_api.domain.identity.models import Principal
from english_learning_api.domain.review import (
    CALLER_OWNER_FIELDS,
    MAX_PROGRESS_LOOKUP_LIMIT,
    IdempotencyConflictError,
    ReviewSubmissionInput,
    VerifiedOwner,
)
from english_learning_api.shared.exception import ValidationException

ReviewBody = ReviewSubmissionInput
ProgressLimit = MAX_PROGRESS_LOOKUP_LIMIT
ConflictError = IdempotencyConflictError

__all__ = [
    "ConflictError",
    "ProgressLimit",
    "ReviewBody",
    "reject_caller_owner_fields",
    "verified_owner",
]


def verified_owner(principal: Principal) -> VerifiedOwner:
    """The only owner accepted by the review API: the verified #72 principal."""
    return VerifiedOwner(owner_id=principal.owner_id)


async def reject_caller_owner_fields(request: Request) -> None:
    """Deterministic 422 before any other body validation or write."""
    try:
        raw = await request.json()
    except Exception:
        return  # malformed JSON is handled by normal request validation
    if isinstance(raw, dict) and set(CALLER_OWNER_FIELDS) & set(raw):
        raise ValidationException("request body must not contain owner identity fields")
