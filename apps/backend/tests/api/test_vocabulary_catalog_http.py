from __future__ import annotations

import io
import json
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from english_learning_api.api.main import create_app
from english_learning_api.infra.db import reset_db_engine_for_tests


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def test_easy_first_page_returns_curated_catalog_items() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())

    resp = client.get("/api/v1/vocabulary/catalog")
    assert resp.status_code == 200
    body = resp.json()

    assert body["total"] == 24
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert body["returned"] == 10
    assert body["has_more"] is True
    assert body["next_offset"] == 10
    assert body["is_empty"] is False
    assert body["empty_reason"] is None
    assert body["sort_by"] == "cefr_level,word,word_id"
    assert "curated" in body["tag_policy"].lower()
    assert "official" in body["tag_policy"].lower()

    first = body["items"][0]
    assert first["word_id"]
    assert first["meaning"]
    assert first["example"]
    assert first["audio_ref"] == first["audio"]["url"]
    assert first["tag_label"] == "curated_practice"
    assert first["provenance"]["source_type"] == "original_curated"


def test_medium_independent_and_combined_filters() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())

    toeic_only = client.get("/api/v1/vocabulary/catalog", params={"exam": "TOEIC", "limit": 50}).json()
    b1_only = client.get("/api/v1/vocabulary/catalog", params={"cefr": "B1", "limit": 50}).json()
    toeic_b1 = client.get(
        "/api/v1/vocabulary/catalog",
        params={"exam": "TOEIC", "cefr": "B1", "limit": 50},
    ).json()
    ielts_b2 = client.get(
        "/api/v1/vocabulary/catalog",
        params={"exam": "IELTS", "cefr": "B2", "limit": 50},
    ).json()

    assert {item["cefr_level"] for item in toeic_only["items"]} == {"B1", "B2"}
    assert all("TOEIC" in item["exam_tags"] for item in toeic_only["items"])

    b1_exams = {tag for item in b1_only["items"] for tag in item["exam_tags"]}
    assert b1_exams == {"TOEIC", "IELTS"}
    assert all(item["cefr_level"] == "B1" for item in b1_only["items"])

    assert toeic_b1["total"] == 7
    assert all(
        "TOEIC" in item["exam_tags"] and item["cefr_level"] == "B1"
        for item in toeic_b1["items"]
    )
    assert ielts_b2["total"] == 7
    assert all(
        "IELTS" in item["exam_tags"] and item["cefr_level"] == "B2"
        for item in ielts_b2["items"]
    )


def test_hard_page_boundaries_deterministic_across_two_runs() -> None:
    def collect_all_ids() -> list[str]:
        reset_db_engine_for_tests()
        client = TestClient(create_app())
        collected: list[str] = []
        offset = 0
        while True:
            resp = client.get(
                "/api/v1/vocabulary/catalog",
                params={"limit": 5, "offset": offset},
            )
            assert resp.status_code == 200
            data = resp.json()
            ids = [item["word_id"] for item in data["items"]]
            collected.extend(ids)
            if not data["has_more"]:
                assert data["next_offset"] is None
                break
            assert data["next_offset"] == offset + len(ids)
            offset = data["next_offset"]
        return collected

    run_one = collect_all_ids()
    run_two = collect_all_ids()

    assert len(run_one) == 24
    assert len(set(run_one)) == 24
    assert run_one == run_two


@pytest.mark.parametrize(
    "params",
    [
        {"exam": "TOEFL"},
        {"exam": ""},
        {"cefr": "C1"},
        {"cefr": "A2"},
        {"limit": 0},
        {"limit": -1},
        {"limit": 51},
        {"limit": 1000},
        {"offset": -1},
        {"offset": 10001},
        {"topic": "bad topic!"},
    ],
)
def test_edge_invalid_filters_and_unbounded_limits_return_422(params: dict) -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    resp = client.get("/api/v1/vocabulary/catalog", params=params)
    assert resp.status_code == 422


def test_edge_no_matches_returns_empty_collection_and_404_missing_card() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())

    empty_resp = client.get(
        "/api/v1/vocabulary/catalog",
        params={"exam": "TOEIC", "cefr": "B1", "q": "no-such-vocab-term"},
    )
    assert empty_resp.status_code == 200
    body = empty_resp.json()
    assert body["items"] == []
    assert body["total"] == 0
    assert body["returned"] == 0
    assert body["has_more"] is False
    assert body["next_offset"] is None
    assert body["is_empty"] is True
    assert body["empty_reason"] == "no_matching_cards"

    missing_card = client.get("/api/v1/vocabulary/catalog/s04-b1-does-not-exist")
    assert missing_card.status_code == 404

    missing_audio = client.get("/api/v1/vocabulary/catalog/s04-b1-does-not-exist/audio")
    assert missing_audio.status_code == 404

    bad_id = client.get("/api/v1/vocabulary/catalog/BAD_ID!/audio")
    assert bad_id.status_code == 422


def test_audio_references_resolve_to_valid_wav_on_get_and_head() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())

    page = client.get("/api/v1/vocabulary/catalog", params={"limit": 24}).json()
    assert len(page["items"]) == 24

    for item in page["items"]:
        audio_url = item["audio_ref"]
        head_resp = client.head(audio_url)
        assert head_resp.status_code == 200
        assert head_resp.headers["content-type"].startswith("audio/wav")

        get_resp = client.get(audio_url)
        assert get_resp.status_code == 200
        assert get_resp.headers["content-type"].startswith("audio/wav")
        assert len(get_resp.content) > 44
        with wave.open(io.BytesIO(get_resp.content), "rb") as wf:
            assert wf.getnframes() > 0


def test_card_detail_and_golden_fixture_contract_match_live_api() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())

    fixture_path = (
        _repo_root()
        / "docs"
        / "contracts"
        / "fixtures"
        / "s04-vocabulary-catalog.fixture.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))

    sample_req = fixture["sample_page_request"]
    live_page = client.get(sample_req["path"], params=sample_req["query"])
    assert live_page.status_code == 200
    assert live_page.json() == fixture["sample_page_response"]

    empty_resp = client.get(
        "/api/v1/vocabulary/catalog",
        params={"exam": "TOEIC", "cefr": "B1", "q": "no-such-vocab-term"},
    )
    assert empty_resp.status_code == 200
    assert empty_resp.json() == fixture["sample_empty_response"]

    detail_resp = client.get(
        f"/api/v1/vocabulary/catalog/{fixture['review_handoff_fixture']['catalog_word_id']}"
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["card"] == fixture["sample_page_response"]["items"][0]


def test_rollback_feature_flag_disables_catalog_routes(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_db_engine_for_tests()
    monkeypatch.setenv("VOCABULARY_CATALOG__ENABLED", "false")
    client = TestClient(create_app())

    resp = client.get("/api/v1/vocabulary/catalog")
    assert resp.status_code == 404
