from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field

from english_learning_api.shared.base_model import BaseModel

ExamTag = Literal["TOEIC", "IELTS"]
CefrLevel = Literal["B1", "B2"]

VALID_EXAMS: tuple[ExamTag, ...] = ("TOEIC", "IELTS")
VALID_CEFR_LEVELS: tuple[CefrLevel, ...] = ("B1", "B2")
CURATED_TAG_LABEL = "curated_practice"
SORT_ORDER_SPEC = "cefr_level,word,word_id"
CURATED_TAG_POLICY = (
    "Practice tags (exam, CEFR) are curated study labels only. "
    "They are not official TOEIC or IELTS word lists and do not claim "
    "certified CEFR placement or exam score equivalence."
)


class CatalogProvenance(BaseModel):
    """Traceable provenance metadata for a curated vocabulary card.

    Attributes:
        source_id: Stable catalog release identifier.
        source_name: Human-readable origin label.
        source_type: Provenance classification (e.g. ``original_curated``).
        license: Content license identifier.
        record_ref: Deterministic record reference inside the source.
        verified_by: Role or process that verified the record.
    """

    model_config = ConfigDict(frozen=True)

    source_id: str = Field(min_length=1)
    source_name: str = Field(min_length=1)
    source_type: str = Field(min_length=1)
    license: str = Field(min_length=1)
    record_ref: str = Field(min_length=1)
    verified_by: str = Field(min_length=1)


class CatalogAudioRef(BaseModel):
    """Playable audio reference metadata for a catalog card.

    Attributes:
        url: Relative or absolute API path to fetch the audio stream.
        mime_type: Media type returned by the audio endpoint.
        duration_ms: Approximate audio clip duration in milliseconds.
        source: Provenance of the pronunciation audio asset.
    """

    model_config = ConfigDict(frozen=True)

    url: str = Field(min_length=1)
    mime_type: str = Field(min_length=1)
    duration_ms: int = Field(gt=0)
    source: str = Field(min_length=1)


class CatalogCard(BaseModel):
    """Immutable curated vocabulary catalog card.

    Attributes:
        word_id: Stable, URL-safe, deterministic identifier.
        word: Target vocabulary headword or phrase.
        part_of_speech: Grammatical category.
        phonetic: IPA transcription hint.
        meaning: Concise learner-facing definition.
        example: Original example sentence using the word.
        topic: Curated topic slug.
        exam_tags: Independent curated exam practice tags.
        cefr_level: Independent curated CEFR practice level.
        tag_label: Explicit curated-practice classification label.
        audio: Playable audio reference object.
        provenance: Traceable source and license metadata.
    """

    model_config = ConfigDict(frozen=True)

    word_id: str = Field(min_length=1)
    word: str = Field(min_length=1)
    part_of_speech: str = Field(min_length=1)
    phonetic: str = Field(min_length=1)
    meaning: str = Field(min_length=1)
    example: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    exam_tags: tuple[ExamTag, ...] = Field(min_length=1)
    cefr_level: CefrLevel
    tag_label: str = CURATED_TAG_LABEL
    audio: CatalogAudioRef
    provenance: CatalogProvenance


class CatalogQuery(BaseModel):
    """Validated catalog search and pagination parameters.

    Attributes:
        exam: Optional exam filter (``TOEIC`` or ``IELTS``).
        cefr: Optional CEFR filter (``B1`` or ``B2``).
        topic: Optional topic slug filter.
        q: Optional case-insensitive text search query.
        limit: Bounded page size.
        offset: Non-negative zero-based offset.
    """

    model_config = ConfigDict(frozen=True)

    exam: ExamTag | None = None
    cefr: CefrLevel | None = None
    topic: str | None = None
    q: str | None = None
    limit: int = Field(default=10, gt=0)
    offset: int = Field(default=0, ge=0)


class CatalogPage(BaseModel):
    """Paginated vocabulary catalog query result.

    Attributes:
        items: Ordered slice of catalog cards for the requested page.
        total: Total matching cards across all pages.
        limit: Applied bounded page size.
        offset: Applied zero-based offset.
        has_more: True when additional items follow this page.
        next_offset: Next offset to request, or ``None`` on the final/empty page.
        is_empty: True when ``items`` is empty.
        empty_reason: Machine-readable reason when ``is_empty`` is True.
        exam: Applied exam filter, if any.
        cefr: Applied CEFR filter, if any.
        topic: Applied topic filter, if any.
        q: Applied search query, if any.
        sort_by: Deterministic sort order specification.
        max_limit: Configured upper bound for ``limit``.
        tag_policy: Non-equivalence disclaimer for curated practice tags.
    """

    model_config = ConfigDict(frozen=True)

    items: tuple[CatalogCard, ...]
    total: int = Field(ge=0)
    limit: int = Field(gt=0)
    offset: int = Field(ge=0)
    has_more: bool
    next_offset: int | None = None
    is_empty: bool
    empty_reason: str | None = None
    exam: ExamTag | None = None
    cefr: CefrLevel | None = None
    topic: str | None = None
    q: str | None = None
    sort_by: str = SORT_ORDER_SPEC
    max_limit: int = Field(gt=0)
    tag_policy: str = CURATED_TAG_POLICY


class CatalogAudioAsset(BaseModel):
    """Synthesized or curated binary audio response payload.

    Attributes:
        word_id: Target catalog card identifier.
        mime_type: Audio media type.
        content: Raw encoded audio bytes.
    """

    model_config = ConfigDict(frozen=True)

    word_id: str
    mime_type: str
    content: bytes
