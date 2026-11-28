from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from english_learning_api.api.models.transcripts import SentenceOut, TranscriptOut
from english_learning_api.application.ytdlp_application import (
    NoEnglishSubtitlesError,
    TranscriptProviderError,
    VideoUnavailableError,
    YOUTUBE_ID_RE,
)

router = APIRouter(prefix="/api/v1", tags=["transcripts"])


def _error_response(status_code: int, *, detail: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail, "code": code},
    )


@router.get("/videos/{video_id}/transcript", response_model=TranscriptOut)
def read_transcript(request: Request, video_id: str) -> TranscriptOut | JSONResponse:
    if not YOUTUBE_ID_RE.match(video_id):
        return _error_response(
            422,
            detail="invalid YouTube video_id",
            code="INVALID_VIDEO_ID",
        )

    try:
        sentences = request.app.state.application_ytdlp.get_transcript(video_id)
    except VideoUnavailableError:
        return _error_response(
            404,
            detail="This YouTube video is unavailable or inaccessible.",
            code="VIDEO_UNAVAILABLE",
        )
    except NoEnglishSubtitlesError:
        return _error_response(
            404,
            detail="No usable English captions were found for this video.",
            code="NO_ENGLISH_CAPTIONS",
        )
    except ValueError as exc:
        return _error_response(
            422,
            detail=str(exc),
            code="INVALID_VIDEO_ID",
        )
    except (TranscriptProviderError, RuntimeError):
        return _error_response(
            502,
            detail="Could not fetch captions from YouTube right now. Please try again later.",
            code="TRANSCRIPT_PROVIDER_ERROR",
        )

    return TranscriptOut(
        video_id=video_id,
        sentences=[
            SentenceOut(
                id=str(index + 1),
                en=sentence.en,
                vi=sentence.vi,
                startMs=sentence.start_ms,
                endMs=sentence.end_ms,
            )
            for index, sentence in enumerate(sentences)
        ],
    )
