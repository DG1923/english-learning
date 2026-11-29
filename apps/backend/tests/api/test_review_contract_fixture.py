#!/usr/bin/env python3
"""
S04 #61 narrow verification: prove fixture word_ids match catalog seed.
Run from repo root: python apps/backend/tests/api/test_review_contract_fixture.py
Or via pytest: pytest apps/backend/tests/api/test_review_contract_fixture.py -v
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# ------------------------------------------------------------------
# 1. Locate files
# ------------------------------------------------------------------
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


def test_fixture_exists() -> None:
    assert FIXTURE_PATH.exists(), f"Fixture not found: {FIXTURE_PATH}"
    assert SEED_PATH.exists(), f"Seed not found: {SEED_PATH}"


def test_fixture_json_valid() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert data["contract_version"] == "1.0.0"
    assert data["owner_issue"] == 35
    assert data["contract_issue"] == 61
    assert data["catalog_dependency_issue"] == 33


def test_fixture_word_ids_match_catalog_seed() -> None:
    """Every word_id in the fixture must appear in catalog_seed.py."""
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)

    fixture_ids: list[str] = data["fixture_word_ids_verified_against_seed"]
    assert len(fixture_ids) >= 2, "fixture must have at least 2 word_ids"

    seed_text = SEED_PATH.read_text(encoding="utf-8")

    pattern = re.compile(r'^s04-b[12]-[a-z0-9-]+$')
    for word_id in fixture_ids:
        assert pattern.match(word_id), f"word_id does not match pattern: {word_id!r}"
        assert f'word_id="{word_id}"' in seed_text, (
            f"word_id {word_id!r} not found in catalog_seed.py"
        )


def test_fixture_ratings_valid() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert set(data["ratings"]) == {"again", "got_it"}


def test_sample_requests_no_owner_field() -> None:
    """Request bodies must not contain user_id, owner, or similar fields."""
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    forbidden_keys = {"user_id", "owner", "subject", "account_id"}
    for name, req in data["sample_requests"].items():
        body = req.get("body", {})
        overlap = forbidden_keys & set(body.keys())
        assert not overlap, (
            f"sample_request {name!r} body contains forbidden key(s): {overlap}"
        )


def test_sample_responses_cover_expected_statuses() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    responses = data["sample_responses"]
    expected_statuses = {201, 200, 409, 404, 422, 401, 403}
    actual_statuses = {v["status"] for v in responses.values()}
    missing = expected_statuses - actual_statuses
    assert not missing, f"missing response status codes: {missing}"


def test_idempotency_key_pair_definition() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    scope = data["idempotency_scope"]
    assert "authenticated_owner" in scope["key_pair"]
    assert "idempotency_key" in scope["key_pair"]


def test_clock_rules_server_utc_only() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    clock = data["clock_rules"]
    assert "utc" in clock["authority"].lower()
    assert clock["client_time_accepted"] is False


def test_auth_audit_verdict_no_trusted_principal() -> None:
    raw = FIXTURE_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)
    verdict = data["auth_infrastructure_audit"]["verdict"]
    assert "NO trusted principal" in verdict
    assert "BLOCKED" in verdict


if __name__ == "__main__":
    tests = [
        test_fixture_exists,
        test_fixture_json_valid,
        test_fixture_word_ids_match_catalog_seed,
        test_fixture_ratings_valid,
        test_sample_requests_no_owner_field,
        test_sample_responses_cover_expected_statuses,
        test_idempotency_key_pair_definition,
        test_clock_rules_server_utc_only,
        test_auth_audit_verdict_no_trusted_principal,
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
    else:
        print(f"OK — {len(tests)}/{len(tests)} checks passed.")
        sys.exit(0)
