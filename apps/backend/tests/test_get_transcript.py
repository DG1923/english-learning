from __future__ import annotations

import inspect

import pytest

from english_learning_api.application.ytdlp_application import (
    ApplicationYtdlp,
    NoEnglishSubtitlesError,
)
from english_learning_api.domain.transcript import Sentence
from english_learning_api.domain.ytdlp import ServiceYtdlp
from english_learning_api.infra.db import reset_db_engine_for_tests
from english_learning_api.infra.db.crud.sentences import load, save
from english_learning_api.infra.ytdlp.ytdlp_download import YtdlpCaptionFetcher

VIDEO_ID = "dQw4w9WgXcQ"


def _app(session_factory) -> ApplicationYtdlp:
    return ApplicationYtdlp(
        session_factory=session_factory, load_transcript=load, save_transcript=save
    )


def _sample_sentences() -> list[Sentence]:
    return [
        Sentence(start_ms=0, end_ms=2000, en="Hello everyone.", vi="Xin chào."),
        Sentence(start_ms=2000, end_ms=5000, en="Welcome.", vi=None),
    ]


def test_cache_hit_does_not_call_fetcher() -> None:
    session_factory = reset_db_engine_for_tests()
    calls = {"n": 0}

    def fetcher(_video_id: str) -> list[Sentence]:
        calls["n"] += 1
        return _sample_sentences()

    app_ytdlp = _app(session_factory)
    first = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    second = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    assert calls["n"] == 1
    assert len(first) == 2
    assert len(second) == 2
    assert second[0].en == "Hello everyone."
    assert second[0].start_ms == 0


def test_no_en_propagates() -> None:
    session_factory = reset_db_engine_for_tests()

    def fetcher(_video_id: str) -> list[Sentence]:
        raise NoEnglishSubtitlesError("no English subtitles")

    with pytest.raises(NoEnglishSubtitlesError):
        _app(session_factory).get_transcript("xxxxxxxxxxx", fetcher=fetcher)


def test_fetch_aligns_vi_when_tracks_present(monkeypatch: pytest.MonkeyPatch) -> None:
    """YouTube VI path fills sentence.vi; does not call MT."""
    from english_learning_api.domain.transcript import SubTrack
    from english_learning_api.infra.ytdlp import ytdlp_download as _download

    en_json3 = """
    {"events":[{"tStartMs":0,"dDurationMs":2000,"segs":[
      {"utf8":"Hello"},{"utf8":" world","tOffsetMs":400}
    ]}]}
    """
    vi_json3 = """
    {"events":[{"tStartMs":0,"dDurationMs":2000,"segs":[
      {"utf8":"Xin"},{"utf8":" chào","tOffsetMs":400}
    ]}]}
    """

    monkeypatch.setattr(
        _download,
        "list_subtitle_tracks",
        lambda video_id, runner=None: [
            SubTrack(lang="en", is_auto=True),
            SubTrack(lang="vi", is_auto=True),
        ],
    )

    def fake_many(video_id, langs, *, is_auto, runner=None, url_by_lang=None):
        out = {}
        if "en" in langs:
            out["en"] = en_json3
        if "vi" in langs:
            out["vi"] = vi_json3
        return out

    monkeypatch.setattr(_download, "download_subtitle_json3_many", fake_many)
    monkeypatch.setattr(
        _download,
        "download_subtitle_json3",
        lambda video_id, lang, *, is_auto, runner=None, json3_url=None: (
            en_json3
            if lang.startswith("en")
            else vi_json3
            if lang.startswith("vi")
            else None
        ),
    )

    sentences = ServiceYtdlp(fetcher=YtdlpCaptionFetcher()).fetch_sentences(
        "dQw4w9WgXcQ"
    )
    assert sentences
    assert any(s.vi for s in sentences)
    assert "Xin" in " ".join(s.vi or "" for s in sentences)


def test_cache_en_only_refetches() -> None:
    """EN-only cache is a miss — fetcher runs again on next get_transcript."""
    session_factory = reset_db_engine_for_tests()
    en_only = [Sentence(start_ms=0, end_ms=2000, en="Hello world", vi=None)]
    with_vi = [Sentence(start_ms=0, end_ms=2000, en="Hello world", vi="Xin chào")]
    calls = {"n": 0}

    def fetcher(_video_id: str) -> list[Sentence]:
        calls["n"] += 1
        return en_only if calls["n"] == 1 else with_vi

    app_ytdlp = _app(session_factory)
    first = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    assert first[0].vi is None
    assert calls["n"] == 1

    second = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    assert second[0].vi == "Xin chào"
    assert calls["n"] == 2


def test_ytdlp_application_en_only_calls_service() -> None:
    """EN-only cache is a miss — ApplicationYtdlp.get_transcript fetches again."""
    session_factory = reset_db_engine_for_tests()
    en_only = [Sentence(start_ms=0, end_ms=2000, en="Hello world", vi=None)]
    with_vi = [Sentence(start_ms=0, end_ms=2000, en="Hello world", vi="Xin chào")]
    calls = {"n": 0}

    def fetcher(_video_id: str) -> list[Sentence]:
        calls["n"] += 1
        return en_only if calls["n"] == 1 else with_vi

    app_ytdlp = _app(session_factory)
    first = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    assert first[0].vi is None
    assert calls["n"] == 1

    second = app_ytdlp.get_transcript(VIDEO_ID, fetcher=fetcher)
    assert second[0].vi == "Xin chào"
    assert calls["n"] == 2


def test_service_ytdlp_uses_fetcher_not_subprocess() -> None:
    class FakeFetcher:
        def list_subtitle_tracks(self, video_id: str) -> list:
            return []

        def download_subtitle_json3(self, *a, **k) -> None:
            raise AssertionError("no download")

        def download_subtitle_json3_many(self, *a, **k) -> dict:
            return {}

        def download_subtitle_vtt(self, *a, **k) -> str:
            raise AssertionError("no download")

    with pytest.raises(NoEnglishSubtitlesError):
        ServiceYtdlp(fetcher=FakeFetcher()).fetch_sentences("dQw4w9WgXcQ")

    source = inspect.getsource(ServiceYtdlp)
    assert "subprocess" not in source
    assert "yt_dlp" not in source


def test_ytdlp_application_does_not_import_recipe_internals() -> None:
    import english_learning_api.application.ytdlp_application as mod

    source = inspect.getsource(mod)
    assert "parse_" not in source
    assert "select_" not in source
    assert "download_subtitle" not in source
    assert "list_subtitle_tracks" not in source
