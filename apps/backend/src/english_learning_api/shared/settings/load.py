from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def api_root() -> Path:
    """Return apps/backend directory."""
    return Path(__file__).resolve().parents[4]


def load_settings() -> dict[str, Any]:
    path = api_root() / "config" / "settings.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        data.setdefault("database", {})["url"] = db_url

    transcript = data.setdefault("transcript", {})
    if os.getenv("TRANSCRIPT_MAX_DURATION_MS"):
        transcript["max_duration_ms"] = int(os.environ["TRANSCRIPT_MAX_DURATION_MS"])
    if os.getenv("TRANSCRIPT_MAX_CHARS"):
        transcript["max_chars"] = int(os.environ["TRANSCRIPT_MAX_CHARS"])
    if os.getenv("TRANSCRIPT_MAX_GAP_MS"):
        transcript["max_gap_ms"] = int(os.environ["TRANSCRIPT_MAX_GAP_MS"])
    transcript.setdefault("max_duration_ms", 10_000)
    transcript.setdefault("max_chars", 140)
    transcript.setdefault("max_gap_ms", 800)
    return data


def transcript_limits() -> tuple[int, int, int]:
    """Return (max_duration_ms, max_chars, max_gap_ms)."""
    settings = load_settings().get("transcript", {})
    return (
        int(settings.get("max_duration_ms", 10_000)),
        int(settings.get("max_chars", 140)),
        int(settings.get("max_gap_ms", 800)),
    )


def sentence_limits_from_settings():
    """Build domain SentenceLimits from YAML/env (application edge)."""
    from english_learning_api.shared.settings.ytdlp import SentenceLimits

    max_duration_ms, max_chars, max_gap_ms = transcript_limits()
    return SentenceLimits(
        max_duration_ms=max_duration_ms,
        max_chars=max_chars,
        max_gap_ms=max_gap_ms,
    )
