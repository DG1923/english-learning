from __future__ import annotations

from english_learning_api.domain.ai_ports import GrammarHabitEntry, MissionBriefing
from english_learning_api.domain.voice import ServiceVoice


class FakeMemory:
    def __init__(
        self,
        phrases: list[str] | None = None,
        habit: GrammarHabitEntry | None = None,
    ) -> None:
        self._phrases = phrases or []
        self._habit = habit

    def get_due_phrases(self, user_id: str, limit: int) -> list[str]:
        return list(self._phrases[:limit])

    def get_top_habit(self, user_id: str) -> GrammarHabitEntry | None:
        return self._habit

    def record_usage(self, user_id: str, phrase: str) -> None:
        pass

    def record_habit(self, user_id: str, pattern: str, example: str) -> None:
        pass

    def record_pronunciation(
        self, user_id: str, word: str, user_ipa: str, target_ipa: str
    ) -> None:
        pass

    def save_session_transcript(
        self, user_id: str, session_id: str, transcript: str
    ) -> None:
        pass


def test_generate_briefing_returns_due_phrases_and_habit() -> None:
    habit = GrammarHabitEntry(pattern="past tense -ed", count=3, example="I walked.")
    memory = FakeMemory(
        phrases=["on the other hand", "in my opinion", "as a result"],
        habit=habit,
    )

    briefing = ServiceVoice(memory=memory).generate_briefing("usr_1", "travel")

    assert briefing == MissionBriefing(
        topic="travel",
        target_phrases=("on the other hand", "in my opinion", "as a result"),
        habit_focus="past tense -ed",
    )


def test_generate_briefing_without_habit_has_no_focus() -> None:
    memory = FakeMemory(phrases=["in my opinion"], habit=None)

    briefing = ServiceVoice(memory=memory).generate_briefing("usr_1", "work")

    assert briefing.target_phrases == ("in my opinion",)
    assert briefing.habit_focus is None


def test_enforce_structure_short_answer_gets_follow_up() -> None:
    result = ServiceVoice(memory=FakeMemory()).enforce_structure("Yes.")

    assert result.follow_up is not None
    assert "elaborate" in result.follow_up or "example" in result.follow_up


def test_enforce_structure_reason_and_example_passes() -> None:
    result = ServiceVoice(memory=FakeMemory()).enforce_structure(
        "I think remote work is great because it saves a lot of commuting time "
        "for most people. For example, I can cook lunch at home and still finish "
        "my tasks early."
    )

    assert result.follow_up is None


def test_enforce_structure_short_reason_and_example_still_gets_follow_up() -> None:
    result = ServiceVoice(memory=FakeMemory()).enforce_structure(
        "I think X because Y. For instance, Z. So X."
    )

    assert result.follow_up is not None
