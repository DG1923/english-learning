from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Cue:
    start_ms: int
    end_ms: int
    text: str


@dataclass(frozen=True)
class TimedWord:
    text: str
    start_ms: int
    end_ms: int


@dataclass(frozen=True)
class Sentence:
    start_ms: int
    end_ms: int
    en: str
    vi: str | None = None


@dataclass(frozen=True)
class SubTrack:
    lang: str
    is_auto: bool
    json3_url: str | None = None
