"""S09 #86 — guarded, owner-scoped shadowing library API.

The owner is always the verified #72 principal; there is no body or query
field that can select an account. State-changing requests require the same
origin check used by the review router.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Body, Depends, Query, Request, Response

from english_learning_api.api.helpers.identity_deps import (
    get_current_principal,
    verify_same_origin,
)
from english_learning_api.api.helpers.shadowing_library_deps import (
    LIBRARY_LIMIT,
    verified_library_owner,
)
from english_learning_api.api.models.shadowing_library import (
    LineProgressIn,
    LineProgressOut,
    ProgressOut,
    SavedVideoItemOut,
    SavedVideoOut,
    SavedVideoPageOut,
)
from english_learning_api.application.shadowing_library_application import (
    ApplicationShadowingLibrary,
)
from english_learning_api.shared.exception import (
    NotFoundException,
    UnauthorizedException,
)

router = APIRouter(prefix="/api/v1/shadowing", tags=["shadowing-library"])


def _application(request: Request) -> ApplicationShadowingLibrary:
    application = getattr(request.app.state, "shadowing_library_application", None)
    if application is None:
        raise UnauthorizedException("shadowing library is not configured")
    return application


def _z(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


@router.put("/saved-videos/{video_id}", response_model=SavedVideoOut)
def save_video(
    video_id: str,
    response: Response,
    request: Request,
    principal: Any = Depends(get_current_principal),
    _origin: None = Depends(verify_same_origin),
) -> SavedVideoOut:
    """Save one canonical YouTube video; an exact retry is harmless."""
    record, created = _application(request).save_video(video_id, verified_library_owner(principal))
    response.status_code = 201 if created else 200
    return SavedVideoOut(video_id=record.video_id, replayed=not created)


@router.get("/saved-videos", response_model=SavedVideoPageOut)
def list_videos(
    request: Request,
    limit: int = Query(default=LIBRARY_LIMIT, ge=1, le=LIBRARY_LIMIT),
    principal: Any = Depends(get_current_principal),
) -> SavedVideoPageOut:
    """Return this owner's saved videos with real practiced-line summaries."""
    videos, summaries = _application(request).list_videos(verified_library_owner(principal), limit)
    return SavedVideoPageOut(
        items=[
            SavedVideoItemOut(
                video_id=video.video_id,
                saved_at=_z(video.saved_at),
                lines_practiced=summaries[video.video_id].lines_practiced
                if video.video_id in summaries
                else 0,
                last_line_id=summaries[video.video_id].last_line_id
                if video.video_id in summaries
                else None,
            )
            for video in videos
        ],
        total=len(videos),
    )


@router.get("/saved-videos/{video_id}/progress", response_model=ProgressOut)
def get_progress(
    video_id: str,
    request: Request,
    principal: Any = Depends(get_current_principal),
) -> ProgressOut:
    """Return this owner's real progress for one saved video."""
    summary = _application(request).get_progress(video_id, verified_library_owner(principal))
    if summary is None:
        raise NotFoundException("video is not saved for this account")
    return ProgressOut(
        video_id=summary.video_id,
        lines_practiced=summary.lines_practiced,
        last_line_id=summary.last_line_id,
    )


@router.put(
    "/saved-videos/{video_id}/lines/{sentence_id}", response_model=LineProgressOut
)
def record_line(
    video_id: str,
    sentence_id: str,
    response: Response,
    request: Request,
    principal: Any = Depends(get_current_principal),
    _origin: None = Depends(verify_same_origin),
    body: LineProgressIn = Body(default_factory=LineProgressIn),
) -> LineProgressOut:
    """Record one explicitly selected transcript line, idempotently.

    The additive ``session_id``/``sequence`` body fields carry click intent;
    an empty body keeps the legacy arrival-ordered behavior for old clients.
    """
    record, created = _application(request).record_line(
        video_id,
        sentence_id,
        verified_library_owner(principal),
        body.session_id,
        body.sequence,
    )
    response.status_code = 201 if created else 200
    return LineProgressOut(
        video_id=record.video_id,
        sentence_id=record.sentence_id,
        replayed=not created,
    )
