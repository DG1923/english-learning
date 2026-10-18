from __future__ import annotations

import re
from dataclasses import dataclass

from english_learning_api.domain.ai_ports import ConversationMemory, MissionBriefing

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


@dataclass(frozen=True)
class StructureResult:
    follow_up: str | None = None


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
