from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class MissionBriefing:
    topic: str
    target_phrases: tuple[str, ...]
    habit_focus: str | None = None


@dataclass(frozen=True)
class SentenceUpgrade:
    original: str
    upgraded: str


@dataclass(frozen=True)
class GrammarHabitEntry:
    pattern: str
    count: int
    example: str


@dataclass(frozen=True)
class PronunciationRedflagEntry:
    word: str
    user_ipa: str
    target_ipa: str


@dataclass(frozen=True)
class FluencyMetrics:
    wpm: float
    hesitations: int
    speaking_seconds: float


@dataclass(frozen=True)
class Scorecard:
    session_id: str
    sentence_upgrades: tuple[SentenceUpgrade, ...] = ()
    grammar_habits: tuple[GrammarHabitEntry, ...] = ()
    pronunciation_redflags: tuple[PronunciationRedflagEntry, ...] = ()
    fluency: FluencyMetrics | None = None
    target_phrase_hit_rate: float = 0.0


class SpeechToText(Protocol):
    """Client-side contract only: browser Web Speech API produces the transcript.

    Not implemented server-side in v1.
    """

    def transcribe(self, audio: bytes) -> str: ...


class TextToSpeech(Protocol):
    def synthesize(self, text: str, voice: str | None = None) -> bytes: ...


class LanguageModel(Protocol):
    def complete(self, prompt: str, system: str | None = None) -> str: ...


@runtime_checkable
class ConversationMemory(Protocol):
    def get_due_phrases(self, user_id: str, limit: int) -> list[str]: ...

    def get_top_habit(self, user_id: str) -> GrammarHabitEntry | None: ...

    def record_usage(self, user_id: str, phrase: str) -> None: ...

    def record_habit(self, user_id: str, pattern: str, example: str) -> None: ...

    def record_pronunciation(
        self, user_id: str, word: str, user_ipa: str, target_ipa: str
    ) -> None: ...

    def save_session_transcript(
        self, user_id: str, session_id: str, transcript: str
    ) -> None: ...


class WordTiming(Protocol):
    """Reserved for future use; no v1 adapter."""

    ...


class PronunciationAssessment(Protocol):
    """Reserved for future use; no v1 adapter."""

    ...
