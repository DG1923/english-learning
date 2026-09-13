from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from english_learning_api.application.application_ytdlp import (
    NoEnglishSubtitlesError,
    YOUTUBE_ID_RE,
)

router = APIRouter(tags=["transcripts"])


class SentenceOut(BaseModel):
    id: str
    en: str
    vi: str | None = None
    startMs: int
    endMs: int


class TranscriptOut(BaseModel):
    video_id: str
    sentences: list[SentenceOut]


@router.get("/videos/{video_id}/transcript", response_model=TranscriptOut)
def read_transcript(request: Request, video_id: str) -> TranscriptOut:
    if not YOUTUBE_ID_RE.match(video_id):
        raise HTTPException(status_code=422, detail="invalid YouTube video_id")

    try:
        sentences = request.app.state.application_ytdlp.get_transcript(video_id)
    except NoEnglishSubtitlesError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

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
