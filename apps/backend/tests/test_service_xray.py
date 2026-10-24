from __future__ import annotations

from english_learning_api.domain.transcript import Cue
from english_learning_api.domain.xray import ServiceXray


def _no_ipa(word: str) -> str:
    return word


def _cue(start_ms: int, end_ms: int, text: str) -> Cue:
    return Cue(start_ms=start_ms, end_ms=end_ms, text=text)


def test_upgrades_at_most_five_sentences_with_upgrade_words() -> None:
    sentences = [f"The plan was good number {i}." for i in range(8)]
    transcript = [_cue(i * 1000, i * 1000 + 1000, s) for i, s in enumerate(sentences)]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert len(scorecard.sentence_upgrades) == 5
    assert scorecard.sentence_upgrades[0].original == sentences[0]
    assert scorecard.sentence_upgrades[0].upgraded == "The plan was excellent number 0."


def test_upgrades_two_sentences_when_only_two_qualify() -> None:
    transcript = [
        _cue(0, 1000, "It was good."),
        _cue(1000, 2000, "Nothing to change here."),
        _cue(2000, 3000, "Really good work."),
    ]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert sorted(u.original for u in scorecard.sentence_upgrades) == [
        "It was good.",
        "Really good work.",
    ]


def test_upgrade_preserves_leading_capitalization() -> None:
    transcript = [_cue(0, 1000, "Good job.")]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert len(scorecard.sentence_upgrades) == 1
    assert scorecard.sentence_upgrades[0].upgraded == "Excellent job."


def test_grammar_habits_only_include_patterns_seen_at_least_twice() -> None:
    transcript = [
        _cue(0, 1000, "He don't like it."),
        _cue(1000, 2000, "She don't know."),
        _cue(2000, 3000, "I didn't walked there."),
    ]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert len(scorecard.grammar_habits) == 1
    habit = scorecard.grammar_habits[0]
    assert habit.pattern == "third-person don't"
    assert habit.count == 2
    assert habit.example == "He don't like it."


def test_wpm_is_words_over_speaking_seconds_times_sixty() -> None:
    ten_words = "one two three four five six seven eight nine ten"
    transcript = [
        _cue(0, 20_000, ten_words + " " + ten_words + " " + ten_words),
        _cue(20_000, 40_000, ten_words + " " + ten_words + " " + ten_words),
        _cue(40_000, 60_000, ten_words + " " + ten_words + " " + ten_words),
    ]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert scorecard.fluency is not None
    assert scorecard.fluency.speaking_seconds == 60.0
    assert scorecard.fluency.wpm == 90.0


def test_hesitations_count_gaps_longer_than_one_and_a_half_seconds() -> None:
    transcript = [
        _cue(0, 1000, "first part"),
        _cue(3000, 4000, "second part"),
        _cue(4500, 5000, "third part"),
        _cue(7000, 8000, "fourth part"),
    ]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, [], _no_ipa)

    assert scorecard.fluency is not None
    assert scorecard.fluency.hesitations == 2


def test_target_phrase_hit_rate_is_fraction_of_phrases_found() -> None:
    transcript = [_cue(0, 1000, "On the other hand, I think it is fine.")]
    targets = ["on the other hand", "as a result", "I think"]

    scorecard = ServiceXray().build_scorecard("ses_1", transcript, targets, _no_ipa)

    assert scorecard.target_phrase_hit_rate == 2 / 3


def test_pronunciation_redflags_use_injected_converter() -> None:
    ipa = {"think": "θɪŋk", "fink": "fɪŋk"}
    transcript = [_cue(0, 1000, "I fink so.")]

    scorecard = ServiceXray().build_scorecard(
        "ses_1", transcript, ["I think so"], lambda w: ipa.get(w, w)
    )

    assert len(scorecard.pronunciation_redflags) == 1
    flag = scorecard.pronunciation_redflags[0]
    assert flag.word == "think"
    assert flag.user_ipa == "fɪŋk"
    assert flag.target_ipa == "θɪŋk"
