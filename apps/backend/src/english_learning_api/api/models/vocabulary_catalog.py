from __future__ import annotations

from pydantic import BaseModel, Field


class CatalogProvenanceOut(BaseModel):
    source_id: str
    source_name: str
    source_type: str
    license: str
    record_ref: str
    verified_by: str


class CatalogAudioOut(BaseModel):
    url: str
    mime_type: str
    duration_ms: int
    source: str


class CatalogCardOut(BaseModel):
    word_id: str
    word: str
    part_of_speech: str
    phonetic: str
    meaning: str
    example: str
    topic: str
    exam_tags: list[str]
    cefr_level: str
    tag_label: str
    audio_ref: str
    audio: CatalogAudioOut
    provenance: CatalogProvenanceOut


class CatalogAppliedFiltersOut(BaseModel):
    exam: str | None = None
    cefr: str | None = None
    topic: str | None = None
    q: str | None = None


class CatalogPageOut(BaseModel):
    items: list[CatalogCardOut]
    total: int = Field(ge=0)
    limit: int = Field(gt=0)
    offset: int = Field(ge=0)
    returned: int = Field(ge=0)
    has_more: bool
    next_offset: int | None = None
    is_empty: bool
    empty_reason: str | None = None
    applied_filters: CatalogAppliedFiltersOut
    sort_by: str
    max_limit: int = Field(gt=0)
    tag_policy: str


class CatalogCardDetailOut(BaseModel):
    card: CatalogCardOut
    tag_policy: str
