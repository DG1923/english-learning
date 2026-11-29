"""S04 #35/#62 — guarded, owner-scoped review API.

Mounted only when the review runtime flag is enabled. Identity and same-origin
checks come from the merged #72 helpers; the owner is always the verified
principal, never a body field or query parameter.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,
    verify_same_origin,
)
from english_learning_api.api.helpers.review_deps import (
    ConflictError,
    ProgressLimit,
    ReviewBody,
    reject_caller_owner_fields,
    verified_owner,
)
from english_learning_api.api.models.review import (
    ProgressOut,
    ProgressPageOut,
    ReviewReceiptOut,
)
from english_learning_api.shared.exception import UnauthorizedException

router = APIRouter(prefix="/api/v1/vocabulary/review", tags=["vocabulary-review"])


def _z(value: datetime) -> str:
    """Format an aware UTC instant with the contract's ``Z`` suffix."""
    return value.isoformat().replace("+00:00", "Z")


def _progress_out(record: Any) -> ProgressOut:
    return ProgressOut(
        word_id=record.word_id,
        rating=record.rating,
        reviewed_at=_z(record.reviewed_at),
        due_at=_z(record.due_at),
    )


def _application(request: Request) -> Any:
    application = getattr(request.app.state, "review_application", None)
    if application is None:
        raise UnauthorizedException("review is not configured")
    return application


@router.post("", response_model=ReviewReceiptOut)
async def submit_review(
    payload: ReviewBody,
    response: Response,
    request: Request,
    principal: Any = Depends(get_current_principal),
    _origin: None = Depends(verify_same_origin),
    _owner_guard: None = Depends(reject_caller_owner_fields),
) -> ReviewReceiptOut:
    """Commit one review (201) or replay an exact retry unchanged (200)."""
    try:
        result = _application(request).submit(payload, owner=verified_owner(principal))
    except ConflictError as exc:
        # No shared 409 exception exists yet; keep the mapping local to this router.
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    response.status_code = 201 if result.outcome == "committed" else 200
    receipt = result.receipt
    return ReviewReceiptOut(
        saved=True,
        idempotency_key=receipt.idempotency_key,
        word_id=receipt.word_id,
        rating=receipt.rating,
        reviewed_at=_z(receipt.reviewed_at),
        due_at=_z(receipt.due_at),
    )


@router.get("", response_model=ProgressPageOut)
def list_progress(
    request: Request,
    word_ids: str = Query(
        default="", description="Comma-separated stable catalog word IDs."
    ),
    limit: int = Query(
        default=ProgressLimit,
        ge=1,
        le=ProgressLimit,
        description="Bounded page size (1..50).",
    ),
    principal: Any = Depends(get_current_principal),
) -> ProgressPageOut:
    """Return this owner's progress for the requested words only."""
    ids = tuple(word.strip() for word in word_ids.split(",") if word.strip())
    page = _application(request).list_progress(
        word_ids=ids, owner=verified_owner(principal), limit=limit
    )
    return ProgressPageOut(items=[_progress_out(item) for item in page.items], total=page.total)


@router.get("/{word_id}", response_model=ProgressOut)
def get_progress(
    word_id: str,
    request: Request,
    principal: Any = Depends(get_current_principal),
) -> ProgressOut:
    """Return the owner's stored progress for one stable catalog word."""
    record = _application(request).get_progress(word_id, owner=verified_owner(principal))
    return _progress_out(record)
