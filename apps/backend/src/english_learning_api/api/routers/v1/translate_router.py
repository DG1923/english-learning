from __future__ import annotations

from fastapi import APIRouter, Request

from english_learning_api.api.models.translate import TranslateIn, TranslateOut

router = APIRouter(prefix="/api/v1", tags=["translate"])


@router.post("/translate", response_model=TranslateOut)
def post_translate(request: Request, body: TranslateIn) -> TranslateOut:
    vi = request.app.state.application_translate.translate(
        body.text,
        source=body.source,
        target=body.target,
        video_id=body.video_id,
        sentence_id=body.sentence_id,
    )
    return TranslateOut(vi=vi)
