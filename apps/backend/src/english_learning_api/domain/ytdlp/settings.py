from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SentenceLimits:
    max_duration_ms: int = 10_000
    max_chars: int = 140
    max_gap_ms: int = 800
