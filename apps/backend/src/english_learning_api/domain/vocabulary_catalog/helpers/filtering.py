from __future__ import annotations

import re
from collections.abc import Sequence

from english_learning_api.domain.vocabulary_catalog.models import (
    CURATED_TAG_LABEL,
    VALID_CEFR_LEVELS,
    VALID_EXAMS,
    CatalogCard,
    CatalogQuery,
    CefrLevel,
    ExamTag,
)
from english_learning_api.domain.vocabulary_catalog.ports import (
    CatalogDataIntegrityError,
    InvalidCatalogFilterError,
    InvalidPaginationError,
)
from english_learning_api.shared.settings.vocabulary_catalog import (
    VocabularyCatalogSetting,
)

_WORD_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}[a-z0-9]$")
_TOPIC_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,30}[a-z0-9]?$")


def validate_word_id(raw_word_id: str) -> str:
    """Validate and normalize a catalog ``word_id`` slug."""
    cleaned = raw_word_id.strip()
    if not cleaned or not _WORD_ID_RE.match(cleaned):
        raise InvalidCatalogFilterError(
            "word_id must be 3-64 lowercase ASCII slug characters ([a-z0-9_-])"
        )
    return cleaned


def validate_exam_filter(raw_exam: str | None) -> ExamTag | None:
    """Validate independent ``exam`` filter (``TOEIC`` or ``IELTS``)."""
    if raw_exam is None:
        return None
    normalized = raw_exam.strip().upper()
    if normalized not in VALID_EXAMS:
        raise InvalidCatalogFilterError(
            f"invalid exam filter {raw_exam!r}; expected one of: {', '.join(VALID_EXAMS)}"
        )
    return normalized  # type: ignore[return-value]


def validate_cefr_filter(raw_cefr: str | None) -> CefrLevel | None:
    """Validate independent ``cefr`` filter (``B1`` or ``B2``)."""
    if raw_cefr is None:
        return None
    normalized = raw_cefr.strip().upper()
    if normalized not in VALID_CEFR_LEVELS:
        raise InvalidCatalogFilterError(
            f"invalid cefr filter {raw_cefr!r}; expected one of: {', '.join(VALID_CEFR_LEVELS)}"
        )
    return normalized  # type: ignore[return-value]


def validate_topic_filter(raw_topic: str | None) -> str | None:
    """Validate optional topic slug filter."""
    if raw_topic is None:
        return None
    normalized = raw_topic.strip().lower()
    if not normalized or not _TOPIC_RE.match(normalized):
        raise InvalidCatalogFilterError(
            "invalid topic filter; expected 1-32 lowercase slug characters ([a-z0-9_-])"
        )
    return normalized


def validate_search_query(raw_q: str | None, *, max_chars: int) -> str | None:
    """Validate optional substring search query."""
    if raw_q is None:
        return None
    normalized = " ".join(raw_q.split())
    if not normalized:
        return None
    if len(normalized) > max_chars:
        raise InvalidCatalogFilterError(
            f"search query q exceeds max_chars={max_chars}"
        )
    return normalized


def validate_query(
    *,
    exam: str | None = None,
    cefr: str | None = None,
    topic: str | None = None,
    q: str | None = None,
    limit: int | None = None,
    offset: int = 0,
    settings: VocabularyCatalogSetting | None = None,
) -> CatalogQuery:
    """Normalize and validate all catalog query and pagination inputs."""
    cfg = settings or VocabularyCatalogSetting()
    resolved_limit = cfg.default_limit if limit is None else limit
    if isinstance(resolved_limit, bool) or not isinstance(resolved_limit, int):
        raise InvalidPaginationError("limit must be an integer")
    if resolved_limit < 1 or resolved_limit > cfg.max_limit:
        raise InvalidPaginationError(
            f"limit must be between 1 and {cfg.max_limit}, got {resolved_limit}"
        )
    if isinstance(offset, bool) or not isinstance(offset, int):
        raise InvalidPaginationError("offset must be an integer")
    if offset < 0 or offset > cfg.max_offset:
        raise InvalidPaginationError(
            f"offset must be between 0 and {cfg.max_offset}, got {offset}"
        )

    return CatalogQuery(
        exam=validate_exam_filter(exam),
        cefr=validate_cefr_filter(cefr),
        topic=validate_topic_filter(topic),
        q=validate_search_query(q, max_chars=cfg.max_query_chars),
        limit=resolved_limit,
        offset=offset,
    )


def validate_card_provenance(card: CatalogCard) -> None:
    """Ensure a catalog card satisfies required provenance and curated-tag invariants."""
    if card.tag_label != CURATED_TAG_LABEL:
        raise CatalogDataIntegrityError(
            f"card {card.word_id!r} must carry curated tag_label={CURATED_TAG_LABEL!r}"
        )
    if not card.provenance.source_id.strip() or not card.provenance.license.strip():
        raise CatalogDataIntegrityError(
            f"card {card.word_id!r} is missing traceable provenance metadata"
        )
    if not card.audio.url.strip():
        raise CatalogDataIntegrityError(
            f"card {card.word_id!r} is missing an audio reference"
        )


def card_sort_key(card: CatalogCard) -> tuple[str, str, str]:
    """Deterministic ordering key matching ``cefr_level,word,word_id``."""
    return (card.cefr_level, card.word.lower(), card.word_id)


def filter_and_paginate_cards(
    cards: Sequence[CatalogCard],
    query: CatalogQuery,
) -> tuple[tuple[CatalogCard, ...], int]:
    """Pure in-memory reference implementation of independent filtering and pagination."""
    needle = query.q.lower() if query.q else None
    matched = [
        card
        for card in cards
        if (query.exam is None or query.exam in card.exam_tags)
        and (query.cefr is None or card.cefr_level == query.cefr)
        and (query.topic is None or card.topic == query.topic)
        and (
            needle is None
            or needle in card.word.lower()
            or needle in card.meaning.lower()
            or needle in card.example.lower()
        )
    ]
    matched.sort(key=card_sort_key)
    total = len(matched)
    page = tuple(matched[query.offset : query.offset + query.limit])
    return page, total
