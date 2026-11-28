from __future__ import annotations

import pytest

from english_learning_api.domain.vocabulary_catalog import (
    CURATED_TAG_LABEL,
    CURATED_TAG_POLICY,
    CatalogAudioAsset,
    CatalogAudioRef,
    CatalogCard,
    CatalogCardNotFoundError,
    CatalogDataIntegrityError,
    CatalogProvenance,
    CatalogQuery,
    InvalidCatalogFilterError,
    InvalidPaginationError,
    VocabularyCatalogInput,
    VocabularyCatalogService,
)
from english_learning_api.domain.vocabulary_catalog.helpers import (
    filter_and_paginate_cards,
)
from english_learning_api.shared.settings.vocabulary_catalog import (
    VocabularyCatalogSetting,
)


def _card(
    word_id: str,
    word: str,
    *,
    exam_tags: tuple[str, ...],
    cefr_level: str,
    topic: str = "workplace",
    tag_label: str = CURATED_TAG_LABEL,
    source_id: str = "s04-curated-sample-v1",
    audio_url: str | None = None,
) -> CatalogCard:
    return CatalogCard(
        word_id=word_id,
        word=word,
        part_of_speech="noun",
        phonetic="/test/",
        meaning=f"Meaning of {word}.",
        example=f"Example sentence with {word}.",
        topic=topic,
        exam_tags=exam_tags,  # type: ignore[arg-type]
        cefr_level=cefr_level,  # type: ignore[arg-type]
        tag_label=tag_label,
        audio=CatalogAudioRef(
            url=f"/api/v1/vocabulary/catalog/{word_id}/audio"
            if audio_url is None
            else audio_url,
            mime_type="audio/wav",
            duration_ms=1900,
            source="edge_tts:en-US-AriaNeural",
        ),
        provenance=CatalogProvenance(
            source_id=source_id,
            source_name="Test Curated Catalog",
            source_type="original_curated",
            license="internal-authored-no-public-license",
            record_ref=f"catalog:s04:v1:{word_id}",
            verified_by="tester",
        ),
    )


class FakeRepo:
    def __init__(self, cards: tuple[CatalogCard, ...]) -> None:
        self._cards = cards
        self._by_id = {c.word_id: c for c in cards}

    def query_cards(self, query: CatalogQuery) -> tuple[tuple[CatalogCard, ...], int]:
        return filter_and_paginate_cards(self._cards, query)

    def get_card(self, word_id: str) -> CatalogCard | None:
        return self._by_id.get(word_id)


class FakeAudioProvider:
    def get_audio(self, card: CatalogCard) -> CatalogAudioAsset:
        return CatalogAudioAsset(
            word_id=card.word_id,
            mime_type=card.audio.mime_type,
            content=b"RIFF\x00\x00\x00\x00WAVEfake",
        )


def _sample_service(cards: tuple[CatalogCard, ...] | None = None) -> VocabularyCatalogService:
    default_cards = (
        _card("s04-b2-negotiate", "negotiate", exam_tags=("TOEIC",), cefr_level="B2"),
        _card("s04-b1-agenda", "agenda", exam_tags=("TOEIC",), cefr_level="B1"),
        _card("s04-b1-habitat", "habitat", exam_tags=("IELTS",), cefr_level="B1", topic="environment"),
        _card("s04-b2-coherent", "coherent", exam_tags=("IELTS",), cefr_level="B2", topic="academic"),
        _card("s04-b1-deadline", "deadline", exam_tags=("IELTS", "TOEIC"), cefr_level="B1"),
    )
    return VocabularyCatalogService(
        repository=FakeRepo(cards if cards is not None else default_cards),
        audio_provider=FakeAudioProvider(),
        settings=VocabularyCatalogSetting(default_limit=3, max_limit=10, max_offset=100),
    )


def test_independent_exam_filter_does_not_constrain_cefr() -> None:
    svc = _sample_service()
    page = svc.process(VocabularyCatalogInput(exam="toeic", limit=10))
    assert page.exam == "TOEIC"
    assert page.cefr is None
    assert {c.cefr_level for c in page.items} == {"B1", "B2"}
    assert [c.word_id for c in page.items] == [
        "s04-b1-agenda",
        "s04-b1-deadline",
        "s04-b2-negotiate",
    ]


def test_independent_cefr_filter_does_not_constrain_exam() -> None:
    svc = _sample_service()
    page = svc.process(VocabularyCatalogInput(cefr="b1", limit=10))
    assert page.cefr == "B1"
    assert page.exam is None
    assert [c.word_id for c in page.items] == [
        "s04-b1-agenda",
        "s04-b1-deadline",
        "s04-b1-habitat",
    ]


def test_combined_filters_and_pagination_boundaries() -> None:
    svc = _sample_service()
    first = svc.process(VocabularyCatalogInput(exam="TOEIC", cefr="B1", limit=1, offset=0))
    second = svc.process(VocabularyCatalogInput(exam="TOEIC", cefr="B1", limit=1, offset=1))
    past = svc.process(VocabularyCatalogInput(exam="TOEIC", cefr="B1", limit=1, offset=5))

    assert first.total == 2
    assert [c.word_id for c in first.items] == ["s04-b1-agenda"]
    assert first.has_more is True
    assert first.next_offset == 1
    assert first.is_empty is False
    assert first.tag_policy == CURATED_TAG_POLICY

    assert [c.word_id for c in second.items] == ["s04-b1-deadline"]
    assert second.has_more is False
    assert second.next_offset is None

    assert past.items == ()
    assert past.is_empty is True
    assert past.empty_reason == "offset_past_end"


def test_no_matches_returns_explicit_empty_collection() -> None:
    svc = _sample_service()
    page = svc.process(VocabularyCatalogInput(q="nonexistent-term"))
    assert page.items == ()
    assert page.total == 0
    assert page.has_more is False
    assert page.next_offset is None
    assert page.is_empty is True
    assert page.empty_reason == "no_matching_cards"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"exam": "TOEFL"},
        {"exam": ""},
        {"cefr": "A1"},
        {"cefr": "C2"},
        {"topic": "bad topic!"},
        {"q": "x" * 65},
    ],
)
def test_invalid_filters_raise_domain_error(kwargs: dict) -> None:
    svc = _sample_service()
    with pytest.raises(InvalidCatalogFilterError):
        svc.process(VocabularyCatalogInput(**kwargs))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"limit": 0},
        {"limit": -1},
        {"limit": 11},
        {"offset": -1},
        {"offset": 101},
    ],
)
def test_unbounded_or_invalid_pagination_raises_domain_error(kwargs: dict) -> None:
    svc = _sample_service()
    with pytest.raises(InvalidPaginationError):
        svc.process(VocabularyCatalogInput(**kwargs))


def test_provenance_invariant_rejects_unlabeled_or_unsourced_cards() -> None:
    bad_tag = _sample_service(
        (_card("s04-b1-bad", "bad", exam_tags=("TOEIC",), cefr_level="B1", tag_label="official"),)
    )
    with pytest.raises(CatalogDataIntegrityError):
        bad_tag.process(VocabularyCatalogInput())

    bad_source = _sample_service(
        (_card("s04-b1-nosrc", "nosrc", exam_tags=("TOEIC",), cefr_level="B1", source_id=" "),)
    )
    with pytest.raises(CatalogDataIntegrityError):
        bad_source.process(VocabularyCatalogInput())


def test_get_card_and_audio_validation_and_not_found() -> None:
    svc = _sample_service()
    card = svc.get_card("s04-b1-agenda")
    assert card.word == "agenda"
    asset = svc.get_audio("s04-b1-agenda")
    assert asset.mime_type == "audio/wav"
    assert asset.content.startswith(b"RIFF")

    with pytest.raises(InvalidCatalogFilterError):
        svc.get_card("INVALID ID")
    with pytest.raises(CatalogCardNotFoundError):
        svc.get_card("s04-b1-missing")
