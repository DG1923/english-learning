"""Pure caption cleanup for shadowing practice (#107).

This module classifies already-parsed cues and conservatively groups speech
fragments into practice sentences. It is deliberately free of side effects:
no ingestion, no schema, no database, no network and no inference. Callers keep
the original cues, so every cue id (its 0-based source position) and every exact
start/end millisecond can be traced back to the input.

Uncertain dialogue is *classified*, never silently removed: it stays in the
output as its own group. Only confidently non-speech cues (empty, music, known
bracketed markers) are excluded from grouping, and they remain in ``assessments``
with their original timestamps.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from english_learning_api.domain.transcript import Cue, Sentence
from english_learning_api.shared.settings.ytdlp import SentenceLimits

SPEECH = "speech"
NON_SPEECH = "non_speech"
UNCERTAIN = "uncertain"

_MUSIC_GLYPHS = frozenset("♪♫♬♩")
_NON_SPEECH_TOKENS = frozenset(
    {
        "music",
        "theme",
        "background",
        "instrumental",
        "applause",
        "clapping",
        "cheering",
        "laughter",
        "laughing",
        "silence",
        "inaudible",
        "unintelligible",
        "noise",
        "static",
        "cough",
        "coughing",
        "sneeze",
        "beep",
        "buzzer",
        "whispering",
    }
)
_BRACKETS = re.compile(r"[\[\](){}<>]")
_NON_WORD = re.compile(r"[^\w\s]")
_SPEAKER_LABEL = re.compile(
    r"^\s*(?:>>\s*|\[?speaker\s*\d+\]?\s*:|(?:host|guest|man|woman)\s*\d*\s*:)",
    re.IGNORECASE,
)
_TRAILING_CLOSERS = re.compile(r"[\"')\]]+$")
_KNOWN_ABBREVIATION = re.compile(
    r"(?:e\.g|i\.e|u\.s|u\.k|n\.y|a\.m|p\.m|mr|mrs|ms|dr|prof|sr|jr|st|vs|etc"
    r"|no|fig|approx|dept|inc|ltd|co)\.[\"')\]]*$",
    re.IGNORECASE,
)
_INITIAL = re.compile(r"\b[A-Z]\.[\"')\]]*$")


@dataclass(frozen=True)
class CueAssessment:
    """Classification of one original cue, with its stable source position."""

    cue_id: int
    cue: Cue
    kind: str


@dataclass(frozen=True)
class GroupedCue:
    """A practice sentence plus the original cue ids it was built from."""

    sentence: Sentence
    cue_ids: tuple[int, ...]


@dataclass(frozen=True)
class CleanupResult:
    """Complete, deterministic report: every cue assessed, safe groups emitted."""

    assessments: tuple[CueAssessment, ...]
    grouped: tuple[GroupedCue, ...]


def classify_cue(cue: Cue) -> str:
    """Return ``speech``, ``non_speech`` or ``uncertain`` for a single cue.

    Conservative by design: only empty text, music glyphs and a small allowlist
    of non-speech markers are ``non_speech``. Anything unrecognised (including
    unknown bracketed tags and punctuation/number-only fragments) is
    ``uncertain`` so a downstream consumer can keep it rather than lose dialogue.
    """
    text = cue.text.strip()
    if not text:
        return NON_SPEECH

    core = " ".join(_NON_WORD.sub(" ", _BRACKETS.sub(" ", text)).lower().split())
    if not core:
        if any(char in _MUSIC_GLYPHS for char in text):
            return NON_SPEECH
        return UNCERTAIN

    if all(token in _NON_SPEECH_TOKENS for token in core.split()):
        return NON_SPEECH
    if not any(char.isalpha() for char in text):
        return UNCERTAIN
    if text[0] in "[(" and text[-1] in "])":
        return UNCERTAIN
    return SPEECH


def _speaker_label(text: str) -> str | None:
    match = _SPEAKER_LABEL.match(text)
    return match.group(0).strip().lower() if match else None


def _ends_sentence(text: str) -> bool:
    stripped = _TRAILING_CLOSERS.sub("", text.strip())
    if not stripped:
        return False
    if _KNOWN_ABBREVIATION.search(stripped) or _INITIAL.search(stripped):
        return False
    return stripped[-1] in ".!?…"


def _rolling_merge(previous: str, current: str) -> str | None:
    """Collapse rolling/duplicated captions into their longest form.

    YouTube auto-cues often emit ``Welcome`` -> ``Welcome to the`` -> ... with
    overlapping timestamps; joining them verbatim garbles the sentence. Return
    the merged text only when ``current`` extends or duplicates ``previous``.
    """
    earlier, later = previous.strip(), current.strip()
    if not earlier or not later:
        return None
    if earlier == later or later.startswith(earlier):
        return later
    earlier_words, later_words = earlier.split(), later.split()
    for overlap in range(min(len(earlier_words), len(later_words), 8), 0, -1):
        if earlier_words[-overlap:] == later_words[:overlap]:
            return " ".join(earlier_words + later_words[overlap:])
    return None


def _make_group(text: str, start_ms: int, end_ms: int, cue_ids: list[int]) -> GroupedCue:
    return GroupedCue(
        sentence=Sentence(start_ms=start_ms, end_ms=end_ms, en=text.strip()),
        cue_ids=tuple(cue_ids),
    )


def _group(
    assessments: Sequence[CueAssessment], *, limits: SentenceLimits
) -> list[GroupedCue]:
    retained = [a for a in assessments if a.kind != NON_SPEECH]
    if not retained:
        return []

    groups: list[GroupedCue] = []
    first = retained[0]
    buf_text = first.cue.text.strip()
    start_ms = first.cue.start_ms
    end_ms = first.cue.end_ms
    cue_ids = [first.cue_id]
    previous = first

    for current in retained[1:]:
        current_text = current.cue.text.strip()
        gap_ms = current.cue.start_ms - previous.cue.end_ms
        split = False

        if _speaker_label(current_text) is not None:
            split = True
        elif previous.kind == UNCERTAIN or current.kind == UNCERTAIN:
            split = True
        elif gap_ms > limits.max_gap_ms:
            split = True
        else:
            merged = _rolling_merge(buf_text, current_text)
            if merged is not None and len(merged) <= limits.max_chars:
                buf_text = merged
                end_ms = max(end_ms, current.cue.end_ms)
                cue_ids.append(current.cue_id)
                previous = current
                continue
            if (
                _ends_sentence(previous.cue.text)
                or len(buf_text) + 1 + len(current_text) > limits.max_chars
            ):
                split = True
            else:
                buf_text = f"{buf_text} {current_text}".strip()
                end_ms = max(end_ms, current.cue.end_ms)
                cue_ids.append(current.cue_id)

        if split:
            groups.append(_make_group(buf_text, start_ms, end_ms, cue_ids))
            buf_text = current_text
            start_ms = current.cue.start_ms
            end_ms = current.cue.end_ms
            cue_ids = [current.cue_id]

        previous = current

    groups.append(_make_group(buf_text, start_ms, end_ms, cue_ids))
    return groups


def cleanup_cues(
    cues: Sequence[Cue], *, limits: SentenceLimits | None = None
) -> CleanupResult:
    """Classify cues and return conservative practice groups.

    Input order is preserved, so ``cue_id`` stays the original 0-based source
    position and the stable line ids derived downstream from sentence order are
    left untouched. Timestamps are copied verbatim from the source cues.
    """
    limits = limits or SentenceLimits()
    assessments = tuple(
        CueAssessment(cue_id=index, cue=cue, kind=classify_cue(cue))
        for index, cue in enumerate(cues)
    )
    grouped = tuple(_group(assessments, limits=limits))
    return CleanupResult(assessments=assessments, grouped=grouped)


def to_sentences(grouped: Sequence[GroupedCue]) -> list[Sentence]:
    """Project groups onto the existing ``Sentence`` type with exact times."""
    return [group.sentence for group in grouped]
