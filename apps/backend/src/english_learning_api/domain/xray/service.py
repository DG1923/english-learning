from __future__ import annotations

import difflib
import re
from collections.abc import Callable, Sequence

from english_learning_api.domain.transcript import Cue
from english_learning_api.domain.xray.ports import (
    FluencyMetrics,
    GrammarHabitEntry,
    PronunciationRedflagEntry,
    Scorecard,
    SentenceUpgrade,
)

_MAX_UPGRADES = 5
_MIN_HABIT_COUNT = 2
_HESITATION_GAP_MS = 1500
_SIMILARITY_THRESHOLD = 0.6
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[a-z']+")

_UPGRADES = {
    "good": "excellent",
    "big": "significant",
    "really": "truly",
    "a lot of": "a great deal of",
    "things": "aspects",
}
_UPGRADE_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _UPGRADES) + r")\b", re.IGNORECASE
)

_GRAMMAR_PATTERNS = (
    ("third-person don't", re.compile(r"\b(he|she|it)\s+don't\b", re.IGNORECASE)),
    ("didn't + past tense", re.compile(r"\bdidn't\s+\w+ed\b", re.IGNORECASE)),
    (
        "double comparative",
        re.compile(
            r"\bmore\s+(better|worse|bigger|smaller|easier|faster|higher|larger)\b",
            re.IGNORECASE,
        ),
    ),
    ("'am agree'", re.compile(r"\bam agree\b", re.IGNORECASE)),
)


class ServiceXray:
    def build_scorecard(
        self,
        session_id: str,
        transcript: Sequence[Cue],
        target_phrases: Sequence[str],
        g2p: Callable[[str], str],
    ) -> Scorecard:
        text = " ".join(" ".join(cue.text.split()) for cue in transcript)
        sentences = [s for s in _SENTENCE_SPLIT.split(text) if s]
        return Scorecard(
            session_id=session_id,
            sentence_upgrades=_upgrade_sentences(sentences),
            grammar_habits=_grammar_habits(sentences),
            pronunciation_redflags=_pronunciation_redflags(text, target_phrases, g2p),
            fluency=_fluency(transcript),
            target_phrase_hit_rate=_hit_rate(text, target_phrases),
        )


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def _match_case(original: str, replacement: str) -> str:
    if original[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def _upgrade_sentences(sentences: list[str]) -> tuple[SentenceUpgrade, ...]:
    candidates: list[tuple[int, SentenceUpgrade]] = []
    for sentence in sentences:
        upgraded, hits = _UPGRADE_PATTERN.subn(
            lambda m: _match_case(m.group(0), _UPGRADES[m.group(0).lower()]), sentence
        )
        if hits:
            upgrade = SentenceUpgrade(original=sentence, upgraded=upgraded)
            candidates.append((hits, upgrade))
    candidates.sort(key=lambda item: -item[0])
    return tuple(upgrade for _, upgrade in candidates[:_MAX_UPGRADES])


def _grammar_habits(sentences: list[str]) -> tuple[GrammarHabitEntry, ...]:
    habits: list[GrammarHabitEntry] = []
    for pattern, regex in _GRAMMAR_PATTERNS:
        count = sum(len(regex.findall(s)) for s in sentences)
        if count < _MIN_HABIT_COUNT:
            continue
        example = next(s for s in sentences if regex.search(s))
        habits.append(GrammarHabitEntry(pattern=pattern, count=count, example=example))
    return tuple(habits)


def _pronunciation_redflags(
    text: str,
    target_phrases: Sequence[str],
    g2p: Callable[[str], str],
) -> tuple[PronunciationRedflagEntry, ...]:
    heard = set(_words(text))
    heard_ipa: dict[str, str] = {}
    flags: list[PronunciationRedflagEntry] = []
    seen: set[tuple[str, str]] = set()
    for phrase in target_phrases:
        for target_word in _words(phrase):
            if target_word in heard:
                continue
            target_ipa = g2p(target_word)
            for heard_word in sorted(heard):
                matcher = difflib.SequenceMatcher(None, target_word, heard_word)
                similarity = matcher.ratio()
                if similarity < _SIMILARITY_THRESHOLD:
                    continue
                if heard_word not in heard_ipa:
                    heard_ipa[heard_word] = g2p(heard_word)
                user_ipa = heard_ipa[heard_word]
                if user_ipa == target_ipa or (target_word, user_ipa) in seen:
                    continue
                seen.add((target_word, user_ipa))
                flags.append(
                    PronunciationRedflagEntry(
                        word=target_word, user_ipa=user_ipa, target_ipa=target_ipa
                    )
                )
    return tuple(flags)


def _fluency(transcript: Sequence[Cue]) -> FluencyMetrics | None:
    speaking_ms = sum(max(0, cue.end_ms - cue.start_ms) for cue in transcript)
    if speaking_ms == 0:
        return None
    word_count = sum(len(_words(cue.text)) for cue in transcript)
    hesitations = sum(
        1
        for previous, following in zip(transcript, transcript[1:])
        if following.start_ms - previous.end_ms > _HESITATION_GAP_MS
    )
    speaking_seconds = speaking_ms / 1000
    return FluencyMetrics(
        wpm=word_count / speaking_seconds * 60,
        hesitations=hesitations,
        speaking_seconds=speaking_seconds,
    )


def _hit_rate(text: str, target_phrases: Sequence[str]) -> float:
    if not target_phrases:
        return 0.0
    haystack = f" {' '.join(_words(text))} "
    hits = sum(
        1 for phrase in target_phrases if f" {' '.join(_words(phrase))} " in haystack
    )
    return hits / len(target_phrases)
