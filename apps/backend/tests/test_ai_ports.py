from __future__ import annotations

import dataclasses
import inspect
from typing import Protocol

import pytest

from english_learning_api.domain.ai_ports import (
    ConversationMemory,
    FluencyMetrics,
    GrammarHabitEntry,
    LanguageModel,
    MissionBriefing,
    PronunciationAssessment,
    PronunciationRedflagEntry,
    Scorecard,
    SentenceUpgrade,
    SpeechToText,
    TextToSpeech,
    WordTiming,
)


@pytest.mark.parametrize(
    ("protocol", "method"),
    [
        (TextToSpeech, "synthesize"),
        (LanguageModel, "complete"),
        (SpeechToText, "transcribe"),
        (ConversationMemory, "get_due_phrases"),
        (ConversationMemory, "get_top_habit"),
        (ConversationMemory, "record_usage"),
        (ConversationMemory, "record_habit"),
        (ConversationMemory, "record_pronunciation"),
        (ConversationMemory, "save_session_transcript"),
    ],
)
def test_protocol_declares_method(protocol: type, method: str) -> None:
    assert Protocol in protocol.__mro__
    assert callable(getattr(protocol, method))


@pytest.mark.parametrize("protocol", [WordTiming, PronunciationAssessment])
def test_reserved_protocols_are_protocols(protocol: type) -> None:
    assert Protocol in protocol.__mro__


@pytest.mark.parametrize(
    "cls",
    [
        MissionBriefing,
        Scorecard,
        FluencyMetrics,
        SentenceUpgrade,
        GrammarHabitEntry,
        PronunciationRedflagEntry,
    ],
)
def test_dataclasses_are_frozen(cls: type) -> None:
    assert dataclasses.is_dataclass(cls)
    assert cls.__dataclass_params__.frozen is True


def test_protocol_method_signatures() -> None:
    tts_params = inspect.signature(TextToSpeech.synthesize).parameters
    assert list(tts_params) == ["self", "text", "voice"]
    assert tts_params["voice"].default is None

    llm_params = inspect.signature(LanguageModel.complete).parameters
    assert list(llm_params) == ["self", "prompt", "system"]
    assert llm_params["system"].default is None


def test_mission_briefing_fields() -> None:
    briefing = MissionBriefing(
        topic="travel",
        target_phrases=("on the other hand", "in my opinion", "as a result"),
        habit_focus="past tense -ed",
    )
    assert briefing.target_phrases == (
        "on the other hand",
        "in my opinion",
        "as a result",
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        briefing.topic = "work"  # type: ignore[misc]


def test_scorecard_fields() -> None:
    upgrade = SentenceUpgrade(original="I like it.", upgraded="I find it appealing.")
    habit = GrammarHabitEntry(pattern="past tense -ed", count=3, example="I walked.")
    redflag = PronunciationRedflagEntry(
        word="world", user_ipa="wɔrld", target_ipa="wɜrld"
    )
    fluency = FluencyMetrics(wpm=120.5, hesitations=2, speaking_seconds=45.0)
    card = Scorecard(
        session_id="ses_1",
        sentence_upgrades=(upgrade,),
        grammar_habits=(habit,),
        pronunciation_redflags=(redflag,),
        fluency=fluency,
        target_phrase_hit_rate=0.75,
    )
    assert card.session_id == "ses_1"
    assert card.sentence_upgrades == (upgrade,)
    assert card.grammar_habits == (habit,)
    assert card.pronunciation_redflags == (redflag,)
    assert card.fluency == fluency
    assert card.target_phrase_hit_rate == 0.75


def test_scorecard_defaults() -> None:
    card = Scorecard(session_id="ses_2")
    assert card.sentence_upgrades == ()
    assert card.grammar_habits == ()
    assert card.pronunciation_redflags == ()
    assert card.fluency is None
    assert card.target_phrase_hit_rate == 0.0


def test_fluency_metrics_fields() -> None:
    fluency = FluencyMetrics(wpm=120.5, hesitations=2, speaking_seconds=45.0)
    assert fluency.wpm == 120.5
    assert fluency.hesitations == 2
    assert fluency.speaking_seconds == 45.0


def test_sentence_upgrade_fields() -> None:
    upgrade = SentenceUpgrade(original="I like it.", upgraded="I find it appealing.")
    assert upgrade.original == "I like it."
    assert upgrade.upgraded == "I find it appealing."


def test_grammar_habit_entry_fields() -> None:
    habit = GrammarHabitEntry(pattern="past tense -ed", count=3, example="I walked.")
    assert habit.pattern == "past tense -ed"
    assert habit.count == 3
    assert habit.example == "I walked."


def test_pronunciation_redflag_entry_fields() -> None:
    redflag = PronunciationRedflagEntry(
        word="world", user_ipa="wɔrld", target_ipa="wɜrld"
    )
    assert redflag.word == "world"
    assert redflag.user_ipa == "wɔrld"
    assert redflag.target_ipa == "wɜrld"
