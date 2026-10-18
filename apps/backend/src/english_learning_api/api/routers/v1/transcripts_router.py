from __future__ import annotations

from fastapi import APIRouter, Request

from english_learning_api.api.models.transcripts import SentenceOut, TranscriptOut
from english_learning_api.application.application_ytdlp import (
    NoEnglishSubtitlesError,
    YOUTUBE_ID_RE,
)
from english_learning_api.shared.exception import (
    InfrastructureException,
    NotFoundException,
    ValidationException,
)

router = APIRouter(prefix="/api/v1", tags=["transcripts"])


@router.get("/videos/{video_id}/transcript", response_model=TranscriptOut)
def read_transcript(request: Request, video_id: str) -> TranscriptOut:
    if not YOUTUBE_ID_RE.match(video_id):
        raise ValidationException("invalid YouTube video_id")

    try:
        sentences = request.app.state.application_ytdlp.get_transcript(video_id)
    except NoEnglishSubtitlesError as exc:
        raise NotFoundException(str(exc)) from exc
    except ValueError as exc:
        raise ValidationException(str(exc)) from exc
    except RuntimeError as exc:
        raise InfrastructureException(str(exc)) from exc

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
