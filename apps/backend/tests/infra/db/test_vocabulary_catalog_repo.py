from __future__ import annotations

import re

import pytest

from english_learning_api.domain.vocabulary_catalog import CatalogQuery
from english_learning_api.domain.vocabulary_catalog.helpers import (
    filter_and_paginate_cards,
)
from english_learning_api.infra.db import reset_db_engine_for_tests
from english_learning_api.infra.db.catalog_seed import (
    CURATED_CATALOG_CARDS,
    SEED_VERSION,
    ensure_catalog_seeded,
)
from english_learning_api.infra.db.crud.vocabulary_catalog import (
    SqliteVocabularyCatalogRepository,
)
from english_learning_api.infra.db.models import CatalogWordRow


def test_curated_seed_data_has_complete_provenance_and_quadrants() -> None:
    assert len(CURATED_CATALOG_CARDS) == 24
    ids = [c.word_id for c in CURATED_CATALOG_CARDS]
    assert len(set(ids)) == 24
    for card in CURATED_CATALOG_CARDS:
        assert re.match(r"^s04-b[12]-[a-z0-9-]+$", card.word_id)
        assert card.meaning.strip()
        assert card.example.strip()
        assert card.tag_label == "curated_practice"
        assert card.provenance.source_id == SEED_VERSION
        assert card.provenance.source_type == "original_curated"
        assert card.provenance.license == "internal-authored-no-public-license"
        assert card.audio.url == f"/api/v1/vocabulary/catalog/{card.word_id}/audio"
        assert card.audio.source == "edge_tts:en-US-AriaNeural"
        assert card.audio.duration_ms > 360

    for exam in ("TOEIC", "IELTS"):
        for cefr in ("B1", "B2"):
            matches = [
                c
                for c in CURATED_CATALOG_CARDS
                if exam in c.exam_tags and c.cefr_level == cefr
            ]
            assert len(matches) >= 5, f"expected >=5 cards for {exam}+{cefr}"


def test_ensure_catalog_seeded_is_idempotent_and_upgrades_stale_audio_source() -> None:
    factory = reset_db_engine_for_tests()
    with factory() as session:
        assert ensure_catalog_seeded(session) == 24
        assert ensure_catalog_seeded(session) == 0

        # Simulate legacy placeholder provenance from prior branch state.
        row = session.get(CatalogWordRow, "s04-b1-flexible")
        assert row is not None
        row.audio_source = "curated_local_wav"
        row.audio_duration_ms = 360
        row.provenance_json = row.provenance_json.replace(
            "internal-authored-no-public-license",
            "repo-original-cc0",
        )
        session.commit()

        assert ensure_catalog_seeded(session) == 0
        refreshed = session.get(CatalogWordRow, "s04-b1-flexible")
        assert refreshed is not None
        assert refreshed.audio_source == "edge_tts:en-US-AriaNeural"
        assert refreshed.audio_duration_ms == 1900
        assert "internal-authored-no-public-license" in refreshed.provenance_json
        assert "repo-original-cc0" not in refreshed.provenance_json


@pytest.mark.parametrize(
    "query",
    [
        CatalogQuery(limit=10, offset=0),
        CatalogQuery(exam="TOEIC", limit=20, offset=0),
        CatalogQuery(exam="IELTS", limit=20, offset=0),
        CatalogQuery(cefr="B1", limit=20, offset=0),
        CatalogQuery(cefr="B2", limit=20, offset=0),
        CatalogQuery(exam="TOEIC", cefr="B1", limit=3, offset=2),
        CatalogQuery(exam="IELTS", cefr="B2", limit=4, offset=3),
        CatalogQuery(topic="finance", limit=10, offset=0),
        CatalogQuery(q="meeting", limit=10, offset=0),
        CatalogQuery(q="%", limit=10, offset=0),
        CatalogQuery(q="no-match-anywhere", limit=10, offset=0),
    ],
)
def test_sqlite_repository_matches_domain_reference_filtering(query: CatalogQuery) -> None:
    factory = reset_db_engine_for_tests()
    with factory() as session:
        ensure_catalog_seeded(session)
        repo = SqliteVocabularyCatalogRepository(session)
        sql_items, sql_total = repo.query_cards(query)

    ref_items, ref_total = filter_and_paginate_cards(CURATED_CATALOG_CARDS, query)
    assert sql_total == ref_total
    assert [c.word_id for c in sql_items] == [c.word_id for c in ref_items]
    assert sql_items == ref_items
