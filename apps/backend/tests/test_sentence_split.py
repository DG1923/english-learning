from english_learning_api.domain.ytdlp.helpers._parse import split_long_sentences
from english_learning_api.domain.transcript import Sentence


def test_split_by_max_duration() -> None:
    long = Sentence(
        start_ms=0,
        end_ms=30000,
        en="one two three four five six seven eight nine ten",
    )
    parts = split_long_sentences([long], max_duration_ms=10000, max_chars=500)
    assert len(parts) >= 3
    assert parts[0].start_ms == 0
    assert parts[-1].end_ms == 30000
    for part in parts:
        assert part.end_ms - part.start_ms <= 10000
        assert part.en.strip()


def test_split_by_max_chars() -> None:
    text = " ".join(["word"] * 50)
    long = Sentence(start_ms=0, end_ms=5000, en=text)
    parts = split_long_sentences([long], max_duration_ms=60000, max_chars=40)
    assert len(parts) > 1
    for part in parts:
        assert len(part.en) <= 40 or " " not in part.en
        assert part.end_ms > part.start_ms


def test_short_sentence_unchanged() -> None:
    short = Sentence(start_ms=0, end_ms=2000, en="Hello there.")
    parts = split_long_sentences([short], max_duration_ms=10000, max_chars=140)
    assert parts == [short]
