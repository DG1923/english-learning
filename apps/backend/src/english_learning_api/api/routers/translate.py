from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from english_learning_api.application.application_translate import TranslateError

router = APIRouter(tags=["translate"])


class TranslateIn(BaseModel):
    text: str
    source: str = "en"
    target: str = "vi"
    video_id: str | None = None
    sentence_id: str | None = None


class TranslateOut(BaseModel):
    vi: str = Field(..., description="Vietnamese translation")


@router.post("/translate", response_model=TranslateOut)
def post_translate(request: Request, body: TranslateIn) -> TranslateOut:
    try:
        vi = request.app.state.application_translate.translate(
            body.text,
            source=body.source,
            target=body.target,
            video_id=body.video_id,
            sentence_id=body.sentence_id,
        )
    except TranslateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 — never 500 on provider failures
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return TranslateOut(vi=vi)
