"""Courses #97 — pytest wrapper for the private synthetic fixture.

This file lives OUTSIDE ``apps/backend/tests`` on purpose: it is research-scope
evidence, not part of the production suite. Run explicitly:

    uv --directory apps/backend run --frozen --group dev pytest -q \
        ../../research/voice-97/courses-c1/test_ingestion_fixture.py

No routes, dependencies, auth, demo DB or real documents are involved.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ingestion_fixture as fixture  # noqa: E402


@pytest.mark.parametrize("scenario", fixture.SCENARIOS, ids=lambda s: s.__name__)
def test_synthetic_scenario(scenario) -> None:
    result = scenario()
    assert result["pass"] is True


def test_scenario_catalog_is_complete() -> None:
    names = [scenario.__name__ for scenario in fixture.SCENARIOS]
    assert names == [
        "scenario_immediate_return",
        "scenario_deduplication",
        "scenario_owner_isolation",
        "scenario_bounded_claim",
        "scenario_bounded_retry",
        "scenario_worker_restart",
        "scenario_staging_missing",
        "scenario_staging_bounds",
    ]
