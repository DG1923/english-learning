from __future__ import annotations

from english_learning_api.application.voice_application import ApplicationVoice
from english_learning_api.domain.ai_ports import GrammarHabitEntry, MissionBriefing
from english_learning_api.infra.db import reset_db_engine_for_tests


class FakeTts:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        self.calls.append(text)
        return b"audio"


class FakeLlm:
    def __init__(self, reply: str = "LLM reply") -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def complete(self, prompt: str, system: str | None = None) -> str:
        self.prompts.append(prompt)
        return self.reply


class FakeMemory:
    def __init__(
        self,
        phrases: list[str] | None = None,
        habit: GrammarHabitEntry | None = None,
    ) -> None:
        self._phrases = phrases or []
        self._habit = habit
        self.saved: dict[tuple[str, str], str] = {}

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
        self.saved[(user_id, session_id)] = transcript


def test_start_session_returns_briefing() -> None:
    factory = reset_db_engine_for_tests()
    memory = FakeMemory(phrases=["on the other hand"], habit=None)
    llm = FakeLlm()
    tts = FakeTts()
    app = ApplicationVoice(
        session_factory=factory, tts=tts, llm=llm, memory=memory
    )
    briefing, session_id = app.start_session("usr_1", "travel")
    assert briefing == MissionBriefing(
        topic="travel", target_phrases=("on the other hand",), habit_focus=None
    )
    assert isinstance(session_id, str) and session_id


def test_handle_turn_calls_llm_and_returns_reply() -> None:
    factory = reset_db_engine_for_tests()
    memory = FakeMemory()
    llm = FakeLlm(reply="Great answer.")
    app = ApplicationVoice(
        session_factory=factory, tts=FakeTts(), llm=llm, memory=memory
    )
    _, session_id = app.start_session("usr_1", "travel")
    text = ("I think remote work is great because it saves time. "
            "For example, I can cook lunch at home and still finish tasks early.")
    reply, follow_up = app.handle_turn(session_id, text)
    assert reply == "Great answer."
    assert llm.prompts == [text]
    assert follow_up is None


def test_handle_turn_short_answer_gets_follow_up() -> None:
    factory = reset_db_engine_for_tests()
    memory = FakeMemory()
    app = ApplicationVoice(
        session_factory=factory,
        tts=FakeTts(),
        llm=FakeLlm(reply="ok"),
        memory=memory,
    )
    _, session_id = app.start_session("usr_1", "travel")
    reply, follow_up = app.handle_turn(session_id, "Yes.")
    assert reply == "ok"
    assert follow_up is not None


def test_end_session_persists_transcript() -> None:
    factory = reset_db_engine_for_tests()
    memory = FakeMemory()
    app = ApplicationVoice(
        session_factory=factory, tts=FakeTts(), llm=FakeLlm(), memory=memory
    )
    _, session_id = app.start_session("usr_1", "travel")
    app.handle_turn(session_id, "Hello world.")
    app.end_session(session_id)
    assert memory.saved[("usr_1", session_id)] == "Hello world."


def test_positional_constructor() -> None:
    factory = reset_db_engine_for_tests()
    memory = FakeMemory()
    llm = FakeLlm()
    tts = FakeTts()
    app = ApplicationVoice(factory, tts, llm, memory)
    briefing, sid = app.start_session("u", "t")
    assert briefing.topic == "t"


def test_context_param_accepted() -> None:
    factory = reset_db_engine_for_tests()
    ctx = object()
    app = ApplicationVoice(
        session_factory=factory, tts=FakeTts(), llm=FakeLlm(), memory=FakeMemory(), context=ctx
    )
    assert app.context is ctx


def test_model_switch_keeps_successful_history() -> None:
    class SwitchingLlm:
        def __init__(self) -> None:
            self.calls = []

        def complete(self, prompt, system=None, *, model, history):
            self.calls.append((model, list(history), system))
            if prompt == "fail":
                raise RuntimeError("model unavailable")
            return "Where next?"

    import pytest

    llm = SwitchingLlm()
    app = ApplicationVoice(reset_db_engine_for_tests(), FakeTts(), llm, FakeMemory())
    _, sid = app.start_session("u", "travel")
    app.handle_turn(sid, "London", "qwen2.5:0.5b")
    with pytest.raises(RuntimeError):
        app.handle_turn(sid, "fail", "other")
    app.handle_turn(sid, "Museum", "other")
    assert llm.calls[-1][0] == "other"
    assert llm.calls[-1][1] == [("London", "Where next?")]
    assert "travel in London" in llm.calls[-1][2]
