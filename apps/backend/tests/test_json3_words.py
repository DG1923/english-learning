from pathlib import Path

from english_learning_api.domain.ytdlp.helpers._parse import (
    group_words_to_sentences,
    parse_json3_words,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_en.json3"


def test_parse_json3_words_uses_offsets() -> None:
    words = parse_json3_words(FIXTURE.read_text(encoding="utf-8"))
    assert words[0].text == "Out"
    assert words[0].start_ms == 0
    assert words[1].text == "of"
    assert words[1].start_ms == 200
    assert any(w.text == "Newton's" and w.start_ms == 320 for w in words)
    # newline-only events skipped
    assert all(w.text.strip() for w in words)


def test_group_words_splits_on_sentence_end() -> None:
    words = parse_json3_words(FIXTURE.read_text(encoding="utf-8"))
    sentences = group_words_to_sentences(
        words,
        max_gap_ms=2000,
        max_chars=500,
        max_duration_ms=60_000,
    )
    assert len(sentences) >= 2
    assert sentences[0].start_ms == 0
    assert "acceleration" in " ".join(s.en for s in sentences).lower()
    # no duplicated rolling phrase like "Out of ... Out of"
    joined = " ".join(s.en for s in sentences)
    assert joined.lower().count("out of newton") <= 1
