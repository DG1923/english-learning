from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request, Response

from english_learning_api.api.models.vocabulary_catalog import (
    CatalogAppliedFiltersOut,
    CatalogAudioOut,
    CatalogCardDetailOut,
    CatalogCardOut,
    CatalogPageOut,
    CatalogProvenanceOut,
)

router = APIRouter(prefix="/api/v1", tags=["vocabulary-catalog"])


def _to_card_out(card: Any) -> CatalogCardOut:
    return CatalogCardOut(
        word_id=card.word_id,
        word=card.word,
        part_of_speech=card.part_of_speech,
        phonetic=card.phonetic,
        meaning=card.meaning,
        example=card.example,
        topic=card.topic,
        exam_tags=list(card.exam_tags),
        cefr_level=card.cefr_level,
        tag_label=card.tag_label,
        audio_ref=card.audio.url,
        audio=CatalogAudioOut(
            url=card.audio.url,
            mime_type=card.audio.mime_type,
            duration_ms=card.audio.duration_ms,
            source=card.audio.source,
        ),
        provenance=CatalogProvenanceOut(
            source_id=card.provenance.source_id,
            source_name=card.provenance.source_name,
            source_type=card.provenance.source_type,
            license=card.provenance.license,
            record_ref=card.provenance.record_ref,
            verified_by=card.provenance.verified_by,
        ),
    )


@router.get("/vocabulary/catalog", response_model=CatalogPageOut)
def list_vocabulary_catalog(
    request: Request,
    exam: str | None = Query(
        default=None,
        description="Optional independent exam practice tag filter: TOEIC or IELTS.",
    ),
    cefr: str | None = Query(
        default=None,
        description="Optional independent CEFR practice level filter: B1 or B2.",
    ),
    topic: str | None = Query(
        default=None,
        description="Optional curated topic slug filter.",
    ),
    q: str | None = Query(
        default=None,
        description="Optional case-insensitive substring query across word, meaning, and example.",
    ),
    limit: int | None = Query(
        default=None,
        description="Bounded page size (1..50; defaults to configured default_limit).",
    ),
    offset: int = Query(
        default=0,
        description="Zero-based pagination offset (0..10000).",
    ),
) -> CatalogPageOut:
    page = request.app.state.application_vocabulary_catalog.list_cards(
        exam=exam,
        cefr=cefr,
        topic=topic,
        q=q,
        limit=limit,
        offset=offset,
    )
    items = [_to_card_out(card) for card in page.items]
    return CatalogPageOut(
        items=items,
        total=page.total,
        limit=page.limit,
        offset=page.offset,
        returned=len(items),
        has_more=page.has_more,
        next_offset=page.next_offset,
        is_empty=page.is_empty,
        empty_reason=page.empty_reason,
        applied_filters=CatalogAppliedFiltersOut(
            exam=page.exam,
            cefr=page.cefr,
            topic=page.topic,
            q=page.q,
        ),
        sort_by=page.sort_by,
        max_limit=page.max_limit,
        tag_policy=page.tag_policy,
    )


@router.get("/vocabulary/catalog/{word_id}", response_model=CatalogCardDetailOut)
def read_vocabulary_catalog_card(
    request: Request,
    word_id: str,
) -> CatalogCardDetailOut:
    app_catalog = request.app.state.application_vocabulary_catalog
    card = app_catalog.get_card(word_id)
    return CatalogCardDetailOut(
        card=_to_card_out(card),
        tag_policy=app_catalog.tag_policy,
    )


@router.api_route(
    "/vocabulary/catalog/{word_id}/audio",
    methods=["GET", "HEAD"],
)
def read_vocabulary_catalog_audio(
    request: Request,
    word_id: str,
) -> Response:
    asset = request.app.state.application_vocabulary_catalog.get_audio(word_id)
    headers = {
        "Content-Length": str(len(asset.content)),
        "Cache-Control": "public, max-age=3600",
    }
    if request.method == "HEAD":
        return Response(status_code=200, media_type=asset.mime_type, headers=headers)
    return Response(
        content=asset.content,
        status_code=200,
        media_type=asset.mime_type,
        headers=headers,
    )
