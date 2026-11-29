#!/usr/bin/env python3
"""
S04 #61 narrow verification: fixture-shape checks only.

These tests prove the fixture agrees with the contract document. They are NOT
runtime proof: no endpoint is called, no auth provider is implemented, and no
production behaviour is exercised. Run from the repo root:

    python apps/backend/tests/api/test_review_contract_fixture.py
    pytest apps/backend/tests/api/test_review_contract_fixture.py -v
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
FIXTURE_PATH = REPO_ROOT / "docs" / "contracts" / "fixtures" / "s04-review.fixture.json"
SEED_PATH = (
    REPO_ROOT
    / "apps"
    / "backend"
    / "src"
    / "english_learning_api"
    / "infra"
    / "db"
    / "catalog_seed.py"
)


def _load_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def test_fixture_exists() -> None:
    assert FIXTURE_PATH.exists(), f"Fixture not found: {FIXTURE_PATH}"
    assert SEED_PATH.exists(), f"Seed not found: {SEED_PATH}"


def test_fixture_json_valid() -> None:
    data = _load_fixture()
    assert data["contract_version"] == "1.0.0"
    assert data["owner_issue"] == 35
    assert data["contract_issue"] == 61
    assert data["catalog_dependency_issue"] == 33
    assert data["shared_auth_prerequisite_issue"] == 72


def test_fixture_word_ids_match_catalog_seed() -> None:
    """Fixture IDs are opaque to clients; the seed regex is a fixture detail."""
    data = _load_fixture()
    fixture_ids: list[str] = data["fixture_word_ids_verified_against_seed"]
    assert len(fixture_ids) >= 2
    assert "opaque stable catalog ID" in data["word_id_pattern_note"]

    seed_text = SEED_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"^s04-b[12]-[a-z0-9-]+$")
    for word_id in fixture_ids:
        assert pattern.match(word_id), f"word_id does not match fixture pattern: {word_id!r}"
        assert f'word_id="{word_id}"' in seed_text, (
            f"word_id {word_id!r} not found in catalog_seed.py"
        )


def test_fixture_ratings_valid() -> None:
    assert set(_load_fixture()["ratings"]) == {"again", "got_it"}


def test_sample_requests_never_carry_owner_fields() -> None:
    data = _load_fixture()
    forbidden = set(data["owner_field_rejection"]["forbidden_fields"])
    assert forbidden == {"user_id", "owner", "subject", "account_id"}
    for name, req in data["sample_requests"].items():
        overlap = forbidden & set(req.get("body", {}))
        assert not overlap, f"sample_request {name!r} carries owner field(s): {overlap}"


def test_sample_responses_cover_expected_statuses_without_cross_owner_403() -> None:
    data = _load_fixture()
    responses = data["sample_responses"]
    expected = {201, 200, 409, 404, 422, 401}
    assert {v["status"] for v in responses.values()} == expected
    assert "cross_owner_403" not in responses
    assert 403 not in {v["status"] for v in responses.values()}


def test_idempotency_is_composite_and_owner_scoped() -> None:
    data = _load_fixture()
    scope = data["idempotency_scope"]
    assert scope["key_pair"] == ["verified_owner", "idempotency_key"]
    assert "verified application credential/principal" in scope["owner_source"].lower()
    assert "request body" in scope["owner_source"].lower()
    assert scope["global_key_lookup"] is False

    scenarios = scope["scenarios"]
    assert "two independent 201" in scenarios["same_key_different_owner"]
    assert "403" not in scenarios["same_key_different_owner"]
    assert "404" in scenarios["future_owner_scoped_resource_lookup"]


def test_same_key_conflicts_and_concurrent_payloads_are_defined() -> None:
    scenarios = _load_fixture()["idempotency_scope"]["scenarios"]
    assert "409" in scenarios["same_key_different_payload_same_owner"]
    assert "409" in scenarios["concurrent_same_key_different_payload"]
    assert "200" in scenarios["concurrent_same_key_same_payload"]


def test_exact_retry_returns_prior_dates_without_update() -> None:
    responses = _load_fixture()["sample_responses"]
    created = responses["created_201"]["body"]
    replay = responses["idempotent_replay_200"]["body"]
    assert created == replay
    assert created["reviewed_at"].endswith("Z")
    assert created["due_at"].endswith("Z")
    assert "no update" in responses["idempotent_replay_200"]["note"].lower()


def test_unknown_word_does_not_echo_id() -> None:
    detail = _load_fixture()["sample_responses"]["unknown_word_404"]["body"]["detail"]
    assert "s04-b1" not in detail


def test_owner_field_rejection_is_one_deterministic_422() -> None:
    data = _load_fixture()
    rejection = data["owner_field_rejection"]
    assert "user_id" in rejection["request_body"]
    assert rejection["response"] == "owner_field_422"
    assert data["sample_responses"]["owner_field_422"]["status"] == 422
    assert "deterministic" in rejection["rule"]


def test_retention_is_a_proposal_not_a_committed_window() -> None:
    retention = _load_fixture()["idempotency_scope"]["retention_policy"]
    assert retention["status"].startswith("OPEN")
    assert retention["old_retry_must_not_mutate_state"] is True
    assert "24-hour" in retention["proposal"]


def test_scheduling_intervals_are_flagged_as_proposal() -> None:
    scheduling = _load_fixture()["scheduling_proposal"]
    assert "PROPOSAL" in scheduling["status"]
    assert scheduling["intervals"]["again"] == "+10 minutes from reviewed_at"
    assert scheduling["intervals"]["got_it"] == "+3 days from reviewed_at"
    assert "deferred" in scheduling["advanced_adaptive_scheduling"]


def test_progress_reads_are_owner_scoped_and_reload_stable() -> None:
    data = _load_fixture()
    reads = data["progress_reads"]
    assert "due dates stable across" in reads["motivation"]
    assert data["clock_rules"]["stable_across_reload"] is True

    for endpoint in (reads["single_word"], reads["bounded_list"]):
        assert endpoint["owner_selector_accepted"] is False
        assert endpoint["success_status"] == 200
    single_fields = reads["single_word"]["response_fields"]
    assert {"word_id", "rating", "reviewed_at", "due_at"} <= set(single_fields)
    assert reads["single_word"]["not_reviewed_status"] == 404
    assert reads["bounded_list"]["max_limit"] == 50
    assert "reload re-reads due_at" in reads["reload_acceptance"]


def test_clock_rules_server_utc_only() -> None:
    data = _load_fixture()
    clock = data["clock_rules"]
    assert "utc" in clock["authority"].lower()
    assert clock["client_time_accepted"] is False
    assert "server at commit time" in clock["due_at_assigned_by"]


def test_auth_prerequisite_72_has_no_cyclic_dependency() -> None:
    data = _load_fixture()
    status = data["block_status"]
    assert "planning only" in status["#72"]
    for ticket in ("#62", "#64"):
        assert "PARKED" in status[ticket]
        assert "not a unblocking authority" in status[ticket]
    assert "#72" in data["auth_infrastructure_audit"]["verdict"]
    assert any(d["id"] == "D3" and "#72" in d["assumption"] for d in data["open_decisions"])

    transport = data["credential_transport"]
    assert "verified application credential/principal" in transport["requirement"]
    assert "#72 has not selected" in transport["status"]
    assert transport["bearer_examples_are_illustrative"] is True
    assert transport["same_origin_secure_session_cookie_not_excluded"] is True


def test_fixture_is_not_runtime_proof() -> None:
    data = _load_fixture()
    assert "not runtime proof" in data["scope_note"]
    assert data["endpoint_enabled_in_production"] is False
    assert data["executor_authorized"] is False
    assert data["block_status"]["executor"] == "NOT authorized"


if __name__ == "__main__":
    tests = [
        test_fixture_exists,
        test_fixture_json_valid,
        test_fixture_word_ids_match_catalog_seed,
        test_fixture_ratings_valid,
        test_sample_requests_never_carry_owner_fields,
        test_sample_responses_cover_expected_statuses_without_cross_owner_403,
        test_idempotency_is_composite_and_owner_scoped,
        test_same_key_conflicts_and_concurrent_payloads_are_defined,
        test_exact_retry_returns_prior_dates_without_update,
        test_unknown_word_does_not_echo_id,
        test_owner_field_rejection_is_one_deterministic_422,
        test_retention_is_a_proposal_not_a_committed_window,
        test_scheduling_intervals_are_flagged_as_proposal,
        test_progress_reads_are_owner_scoped_and_reload_stable,
        test_clock_rules_server_utc_only,
        test_auth_prerequisite_72_has_no_cyclic_dependency,
        test_fixture_is_not_runtime_proof,
    ]
    failures = []
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
        except Exception as exc:
            print(f"  FAIL  {t.__name__}: {exc}")
            failures.append(t.__name__)

    print()
    if failures:
        print(f"FAILED ({len(failures)}/{len(tests)}): {failures}")
        sys.exit(1)
    print(f"OK — {len(tests)}/{len(tests)} checks passed.")
    sys.exit(0)
