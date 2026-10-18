from english_learning_api.domain.ytdlp.helpers._select import select_en_track, select_vi_track
from english_learning_api.domain.transcript import SubTrack


def test_select_en_prefers_manual_over_auto() -> None:
    tracks = [
        SubTrack(lang="a.en", is_auto=True),
        SubTrack(lang="en", is_auto=False),
        SubTrack(lang="en-US", is_auto=True),
    ]
    chosen = select_en_track(tracks)
    assert chosen is not None
    assert chosen.lang == "en"
    assert chosen.is_auto is False


def test_select_en_falls_back_to_auto() -> None:
    tracks = [SubTrack(lang="en-US", is_auto=True)]
    chosen = select_en_track(tracks)
    assert chosen is not None
    assert chosen.is_auto is True


def test_select_en_prefers_en_orig_among_auto() -> None:
    tracks = [
        SubTrack(lang="en", is_auto=True),
        SubTrack(lang="en-orig", is_auto=True),
    ]
    chosen = select_en_track(tracks)
    assert chosen is not None
    assert chosen.lang == "en-orig"


def test_select_en_missing_returns_none() -> None:
    assert select_en_track([SubTrack(lang="vi", is_auto=False)]) is None


def test_select_vi_optional() -> None:
    assert select_vi_track([]) is None
    assert select_vi_track([SubTrack(lang="vi", is_auto=True)]) is not None
