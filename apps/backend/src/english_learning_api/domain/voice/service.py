from __future__ import annotations

import re
from typing import Any

from english_learning_api.domain.voice.models import StructureResult
from english_learning_api.domain.voice.ports import ConversationMemory, MissionBriefing

_DUE_PHRASE_LIMIT = 3
_MIN_WORDS = 20
_REASON_PATTERN = re.compile(
    r"\b(because|since|therefore|due to|as a result|so)\b", re.IGNORECASE
)
_EXAMPLE_PATTERN = re.compile(
    r"\b(for example|for instance|e\.g\.|such as)\b", re.IGNORECASE
)
_FOLLOW_UP = (
    "Good start. Can you elaborate with a reason, "
    "and give an example of what you mean?"
)

# Single source of truth for the WS `session_ready` endpointing policy
# (LLD §7.2.2). The router must import from here, not duplicate literals.
PROTOCOL_VERSION = 1
POLICY_VERSION = 1
SESSION_POLICY: dict[str, Any] = {
    "silence_normal_ms": 700,
    "silence_hesitation_ms": 1400,
    "connector_words": [
        "and", "but", "so", "because", "or", "if", "when", "while",
        "although", "though", "then", "also", "plus", "since", "unless",
        "until", "however", "therefore", "moreover", "furthermore", "yet",
        "nor", "either", "neither", "both", "well", "like", "um", "uh", "er",
        "ah", "hmm", "think", "mean", "guess", "actually",
    ],
    "continuation_words": [
        "the", "a", "an", "my", "your", "his", "her", "our", "their", "its",
        "of", "to", "in", "on", "at", "for", "with", "from", "about", "into",
        "onto", "that", "which", "who", "what", "where", "when", "how", "why",
    ],
    "filler_words": ["um", "uh", "er", "ah", "hmm", "mm", "mhm"],
    "min_barge_in_words": 2,
    "max_reply_sentences": 2,
    "max_reply_words": 35,
}


def build_session_ready(session_id: str) -> dict[str, Any]:
    """Build the first WS frame after accept (LLD §7.2.2)."""
    return {
        "type": "session_ready",
        "session_id": session_id,
        "protocol_version": PROTOCOL_VERSION,
        "policy_version": POLICY_VERSION,
        "policy": dict(SESSION_POLICY),
    }


class ServiceVoice:
    def __init__(self, memory: ConversationMemory) -> None:
        self._memory = memory

    def generate_briefing(self, user_id: str, topic_id: str) -> MissionBriefing:
        phrases = self._memory.get_due_phrases(user_id, _DUE_PHRASE_LIMIT)
        habit = self._memory.get_top_habit(user_id)
        return MissionBriefing(
            topic=topic_id,
            target_phrases=tuple(phrases),
            habit_focus=habit.pattern if habit is not None else None,
        )

    def enforce_structure(self, turn_text: str) -> StructureResult:
        has_reason = _REASON_PATTERN.search(turn_text) is not None
        has_example = _EXAMPLE_PATTERN.search(turn_text) is not None
        is_long_enough = len(turn_text.split()) >= _MIN_WORDS
        if is_long_enough and has_reason and has_example:
            return StructureResult(follow_up=None)
        return StructureResult(follow_up=_FOLLOW_UP)
