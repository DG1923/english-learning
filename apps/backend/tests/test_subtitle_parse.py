from pathlib import Path

from english_learning_api.domain.ytdlp.helpers._parse import (
    merge_cues_to_sentences,
    parse_vtt,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_en.vtt"


def test_parse_vtt_extracts_cues_with_timestamps() -> None:
    cues = parse_vtt(FIXTURE.read_text(encoding="utf-8"))
    assert len(cues) == 3
    assert cues[0].start_ms == 0
    assert cues[0].end_ms == 2500
    assert cues[0].text == "Hello everyone."
    assert cues[1].start_ms == 2500
    assert cues[2].start_ms == 5500


def test_merge_cues_keeps_sentence_time_span() -> None:
    cues = parse_vtt(FIXTURE.read_text(encoding="utf-8"))
    sentences = merge_cues_to_sentences(cues)
    assert len(sentences) >= 2
    first = sentences[0]
    assert first.start_ms == 0
    assert first.end_ms >= first.start_ms
    assert "Hello" in first.en
    for sentence in sentences:
        assert sentence.end_ms > sentence.start_ms
        assert sentence.en.strip()
