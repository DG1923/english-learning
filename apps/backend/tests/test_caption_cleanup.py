"""Pure caption cleanup proof for #107 — no ingestion, schema, DB or inference.

Every expectation here is about classification and deterministic grouping of
already-parsed cues: original cue ids (0-based source positions) and exact
start/end milliseconds must survive. Nothing in this module touches the running
application or the transcript API.
"""
from __future__ import annotations

from pathlib import Path

from english_learning_api.domain.transcript import Cue, Sentence
from english_learning_api.domain.ytdlp.helpers import (
    NON_SPEECH,
    SPEECH,
    UNCERTAIN,
    cleanup_cues,
    classify_cue,
    parse_vtt,
    to_sentences,
)
from english_learning_api.shared.settings.ytdlp import SentenceLimits

FIXTURES = Path(__file__).parent / "fixtures"
CLEANUP_FIXTURE = FIXTURES / "sample_en_cleanup.vtt"


def test_classify_cue_distinguishes_empty_music_uncertain_and_speech() -> None:
    assert classify_cue(Cue(0, 10, "")) == NON_SPEECH
    assert classify_cue(Cue(0, 10, "   ")) == NON_SPEECH
    assert classify_cue(Cue(0, 10, "[Music]")) == NON_SPEECH
    assert classify_cue(Cue(0, 10, "(applause)")) == NON_SPEECH
    assert classify_cue(Cue(0, 10, "♪♪")) == NON_SPEECH
    assert classify_cue(Cue(0, 10, "...")) == UNCERTAIN
    assert classify_cue(Cue(0, 10, "[unclear wording]")) == UNCERTAIN
    assert classify_cue(Cue(0, 10, "Hello there.")) == SPEECH


def test_fixture_cleanup_keeps_original_ids_and_exact_times() -> None:
    cues = parse_vtt(CLEANUP_FIXTURE.read_text(encoding="utf-8"))
    result = cleanup_cues(cues)

    assert [a.kind for a in result.assessments] == [
        NON_SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        NON_SPEECH,
        UNCERTAIN,
        NON_SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
    ]
    assert [g.cue_ids for g in result.grouped] == [
        (1, 2, 3),
        (4,),
        (5, 6),
        (8,),
        (10,),
        (11, 12),
    ]
    assert [g.sentence.start_ms for g in result.grouped] == [
        500,
        5000,
        7000,
        12000,
        14000,
        17000,
    ]
    assert [g.sentence.end_ms for g in result.grouped] == [
        5000,
        7000,
        11000,
        13000,
        16000,
        19500,
    ]
    assert [g.sentence.en for g in result.grouped] == [
        "Welcome to the show.",
        "Speaker 2: Thanks for having me.",
        "Next up is Dr. Jane Doe.",
        "...",
        "Thanks for watching.",
        "And finally we say goodbye.",
    ]


def test_non_speech_cues_are_classified_not_silently_dropped() -> None:
    cues = [Cue(100, 250, ""), Cue(300, 600, "[Music]"), Cue(700, 900, "Hello.")]
    result = cleanup_cues(cues)

    assert [
        (a.cue_id, a.kind, a.cue.start_ms, a.cue.end_ms) for a in result.assessments
    ] == [
        (0, NON_SPEECH, 100, 250),
        (1, NON_SPEECH, 300, 600),
        (2, SPEECH, 700, 900),
    ]
    assert [g.cue_ids for g in result.grouped] == [(2,)]


def test_all_non_speech_input_produces_no_groups_but_full_report() -> None:
    result = cleanup_cues([Cue(0, 100, "[Music]"), Cue(100, 200, "♪♪")])

    assert result.grouped == ()
    assert [a.kind for a in result.assessments] == [NON_SPEECH, NON_SPEECH]


def test_speaker_change_splits_even_without_punctuation() -> None:
    cues = [
        Cue(0, 1000, "Speaker 1: I think so"),
        Cue(1000, 2000, "and you agree"),
        Cue(2000, 3000, "Speaker 2: I do not"),
        Cue(3000, 4000, "but maybe"),
    ]

    groups = cleanup_cues(cues).grouped

    assert [g.cue_ids for g in groups] == [(0, 1), (2, 3)]
    assert [g.sentence.en for g in groups] == [
        "Speaker 1: I think so and you agree",
        "Speaker 2: I do not but maybe",
    ]


def test_same_speaker_label_continues_but_a_change_splits() -> None:
    cues = [
        Cue(0, 1000, "Speaker 1: I think so"),
        Cue(1000, 2000, "Speaker 1: and you agree"),
        Cue(2000, 3000, "Speaker 2: I do not"),
        Cue(3000, 4000, "but maybe"),
    ]

    groups = cleanup_cues(cues).grouped

    assert [(g.cue_ids, g.sentence.start_ms, g.sentence.end_ms) for g in groups] == [
        ((0, 1), 0, 2000),
        ((2, 3), 2000, 4000),
    ]


def test_bracketed_and_named_speaker_labels_are_recognised() -> None:
    cues = [
        Cue(0, 1000, "[Speaker A]: I think so"),
        Cue(1000, 2000, "and you agree"),
        Cue(2000, 3000, "host: I do not"),
    ]

    groups = cleanup_cues(cues).grouped

    assert [g.cue_ids for g in groups] == [(0, 1), (2,)]


def test_explicit_turn_marker_always_starts_a_new_group() -> None:
    groups = cleanup_cues(
        [Cue(0, 1000, "I think so"), Cue(1000, 2000, ">> Hello there")]
    ).grouped

    assert [g.cue_ids for g in groups] == [(0,), (1,)]


def test_abbreviations_do_not_end_sentence() -> None:
    cues = [
        Cue(0, 1000, "Meet Dr."),
        Cue(1000, 2000, "Jane Smith."),
        Cue(2000, 3000, "Try e.g."),
        Cue(3000, 4000, "this example."),
        Cue(4000, 5000, "Based in the U.S."),
        Cue(5000, 6000, "she travels."),
    ]

    groups = cleanup_cues(cues).grouped

    assert [g.cue_ids for g in groups] == [(0, 1), (2, 3), (4, 5)]
    assert [g.sentence.en for g in groups] == [
        "Meet Dr. Jane Smith.",
        "Try e.g. this example.",
        "Based in the U.S. she travels.",
    ]


def test_real_initials_do_not_end_sentence_but_a_single_initial_does() -> None:
    cues = [
        Cue(0, 1000, "J. R. R."),
        Cue(1000, 2000, "Tolkien wrote it."),
        Cue(2000, 3000, "Plan A."),
        Cue(3000, 4000, "We leave tomorrow."),
    ]

    groups = cleanup_cues(cues).grouped

    assert [g.cue_ids for g in groups] == [(0, 1), (2,), (3,)]
    assert [(g.sentence.start_ms, g.sentence.end_ms) for g in groups] == [
        (0, 2000),
        (2000, 3000),
        (3000, 4000),
    ]


def test_overlapping_rolling_cues_keep_first_start_and_last_end() -> None:
    # Rolling frames overlap in time (start < previous end); that temporal
    # evidence is what distinguishes them from genuine repeated dialogue.
    cues = [
        Cue(1000, 3000, "Welcome"),
        Cue(2500, 4500, "Welcome to the"),
        Cue(4000, 6000, "Welcome to the show."),
        Cue(5500, 6500, "Welcome to the show."),
    ]

    groups = cleanup_cues(cues).grouped

    assert len(groups) == 1
    group = groups[0]
    assert group.cue_ids == (0, 1, 2, 3)
    assert (group.sentence.start_ms, group.sentence.end_ms) == (1000, 6500)
    assert group.sentence.en == "Welcome to the show."


def test_two_word_overlap_is_strong_rolling_evidence() -> None:
    groups = cleanup_cues(
        [Cue(0, 1000, "Welcome to the"), Cue(900, 2000, "to the show.")]
    ).grouped

    assert [g.cue_ids for g in groups] == [(0, 1)]
    assert groups[0].sentence.en == "Welcome to the show."
    assert (groups[0].sentence.start_ms, groups[0].sentence.end_ms) == (0, 2000)


def test_genuine_repetition_is_preserved_without_overlap_evidence() -> None:
    groups = cleanup_cues(
        [Cue(0, 1000, "no"), Cue(1000, 2000, "no"), Cue(2000, 3000, "no")]
    ).grouped

    assert [g.cue_ids for g in groups] == [(0, 1, 2)]
    assert groups[0].sentence.en == "no no no"
    assert (groups[0].sentence.start_ms, groups[0].sentence.end_ms) == (0, 3000)


def test_one_word_overlap_without_strong_rolling_evidence_is_preserved() -> None:
    groups = cleanup_cues(
        [Cue(0, 1000, "We should go"), Cue(900, 2000, "go now.")]
    ).grouped

    assert [g.cue_ids for g in groups] == [(0, 1)]
    assert groups[0].sentence.en == "We should go go now."
    assert (groups[0].sentence.start_ms, groups[0].sentence.end_ms) == (0, 2000)


def test_uncertain_dialogue_is_retained_but_not_merged() -> None:
    cues = [
        Cue(0, 1000, "I think"),
        Cue(1000, 1500, "..."),
        Cue(1500, 2500, "it is fine."),
    ]

    groups = cleanup_cues(cues).grouped

    assert [g.cue_ids for g in groups] == [(0,), (1,), (2,)]


def test_gap_over_limit_splits_group() -> None:
    groups = cleanup_cues([Cue(0, 1000, "I think"), Cue(1900, 2500, "it is fine.")]).grouped

    assert [g.cue_ids for g in groups] == [(0,), (1,)]


def test_configured_duration_cap_splits_and_preserves_exact_source_times() -> None:
    limits = SentenceLimits(max_duration_ms=2500, max_chars=1000, max_gap_ms=500)
    cues = [
        Cue(0, 1000, "First part"),
        Cue(1000, 2000, "still going"),
        Cue(2000, 3000, "and more"),
        Cue(3000, 4000, "last part."),
    ]

    groups = cleanup_cues(cues, limits=limits).grouped

    assert [(g.cue_ids, g.sentence.start_ms, g.sentence.end_ms) for g in groups] == [
        ((0, 1), 0, 2000),
        ((2, 3), 2000, 4000),
    ]
    for group in groups:
        assert group.sentence.end_ms - group.sentence.start_ms <= limits.max_duration_ms


def test_single_cue_longer_than_cap_is_retained_with_its_exact_times() -> None:
    limits = SentenceLimits(max_duration_ms=1000, max_chars=1000, max_gap_ms=500)
    groups = cleanup_cues([Cue(0, 5000, "A very long single cue.")], limits=limits).grouped

    assert [g.cue_ids for g in groups] == [(0,)]
    assert (groups[0].sentence.start_ms, groups[0].sentence.end_ms) == (0, 5000)


def test_exact_ids_and_times_survive_all_conservative_rules() -> None:
    cues = [
        Cue(0, 500, "[Music]"),
        Cue(600, 1600, "Welcome"),
        Cue(1500, 2600, "Welcome to the"),
        Cue(2500, 3600, "Welcome to the show."),
        Cue(3600, 4600, "Speaker 2: Thanks"),
        Cue(4600, 5600, "no"),
        Cue(5600, 6600, "no."),
        Cue(6600, 7600, "Next is Dr."),
        Cue(7600, 8600, "Jane Smith."),
        Cue(8600, 9600, "..."),
    ]

    result = cleanup_cues(cues)

    assert [a.kind for a in result.assessments] == [
        NON_SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        SPEECH,
        UNCERTAIN,
    ]
    assert [
        (g.cue_ids, g.sentence.start_ms, g.sentence.end_ms, g.sentence.en)
        for g in result.grouped
    ] == [
        ((1, 2, 3), 600, 3600, "Welcome to the show."),
        ((4, 5, 6), 3600, 6600, "Speaker 2: Thanks no no."),
        ((7, 8), 6600, 8600, "Next is Dr. Jane Smith."),
        ((9,), 8600, 9600, "..."),
    ]


def test_long_input_is_bounded_and_deterministic() -> None:
    cues = [Cue(i * 900, i * 900 + 800, f"fragment{i}") for i in range(600)]

    first = cleanup_cues(cues)
    second = cleanup_cues(cues)

    assert first == second
    assert [cid for g in first.grouped for cid in g.cue_ids] == list(range(600))
    for group in first.grouped:
        assert len(group.sentence.en) <= 140
        assert group.sentence.end_ms - group.sentence.start_ms <= 10_000
        assert group.sentence.end_ms > group.sentence.start_ms


def test_to_sentences_uses_existing_type_with_exact_times() -> None:
    cues = parse_vtt(CLEANUP_FIXTURE.read_text(encoding="utf-8"))

    sentences = to_sentences(cleanup_cues(cues).grouped)

    assert all(isinstance(sentence, Sentence) for sentence in sentences)
    assert [(s.start_ms, s.end_ms) for s in sentences] == [
        (500, 5000),
        (5000, 7000),
        (7000, 11000),
        (12000, 13000),
        (14000, 16000),
        (17000, 19500),
    ]
