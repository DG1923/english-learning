from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from english_learning_api.api.main import create_app
from english_learning_api.application.ytdlp_application import (
    ApplicationYtdlp,
    NoEnglishSubtitlesError,
    TranscriptProviderError,
    VideoUnavailableError,
)
from english_learning_api.domain.transcript import Sentence, SubTrack
from english_learning_api.domain.ytdlp import ServiceYtdlp
from english_learning_api.domain.ytdlp.helpers import (
    group_words_to_sentences,
    merge_cues_to_sentences,
    normalize_sentence_intervals,
    parse_json3_words,
    parse_vtt,
    split_long_sentences,
)
from english_learning_api.infra.db import reset_db_engine_for_tests
from english_learning_api.infra.ytdlp.errors import classify_ytdlp_stderr
from english_learning_api.infra.ytdlp.ytdlp_download import YtdlpCaptionFetcher

FIXTURES = Path(__file__).parent / "fixtures"
VIDEO_ID = "dQw4w9WgXcQ"


def _assert_interval_invariants(sentences: list[Sentence]) -> None:
    assert sentences
    for index, sentence in enumerate(sentences):
        assert sentence.en.strip()
        assert sentence.start_ms >= 0
        assert sentence.end_ms > sentence.start_ms
        if index > 0:
            prev = sentences[index - 1]
            assert sentence.start_ms >= prev.start_ms
            assert sentence.start_ms >= prev.end_ms


def test_fixtures_preserve_sorted_nonnegative_nonoverlapping_intervals() -> None:
    vtt_sentences = merge_cues_to_sentences(
        parse_vtt((FIXTURES / "sample_en.vtt").read_text(encoding="utf-8"))
    )
    _assert_interval_invariants(vtt_sentences)

    overlap_vtt = merge_cues_to_sentences(
        parse_vtt((FIXTURES / "sample_en_overlap.vtt").read_text(encoding="utf-8"))
    )
    _assert_interval_invariants(overlap_vtt)
    assert [s.start_ms for s in overlap_vtt] == [0, 2200, 5000]
    assert overlap_vtt[0].end_ms == 2200

    json3_sentences = group_words_to_sentences(
        parse_json3_words((FIXTURES / "sample_en.json3").read_text(encoding="utf-8"))
    )
    _assert_interval_invariants(json3_sentences)

    asr_sentences = group_words_to_sentences(
        parse_json3_words(
            (FIXTURES / "sample_en_asr_overlap.json3").read_text(encoding="utf-8")
        )
    )
    _assert_interval_invariants(asr_sentences)
    assert len(asr_sentences) == 3
    assert asr_sentences[0].end_ms <= asr_sentences[1].start_ms
    assert asr_sentences[1].end_ms <= asr_sentences[2].start_ms


def test_normalize_sentence_intervals_handles_edge_cases() -> None:
    raw = [
        Sentence(start_ms=2000, end_ms=3000, en="Second"),
        Sentence(start_ms=-150, end_ms=1000, en="First"),
        Sentence(start_ms=1000, end_ms=1000, en="Zero width dropped"),
        Sentence(start_ms=500, end_ms=2500, en="Overlaps second"),
        Sentence(start_ms=500, end_ms=2500, en="Same start as overlap"),
        Sentence(start_ms=4000, end_ms=4500, en="   "),
    ]
    normalized = normalize_sentence_intervals(raw)
    _assert_interval_invariants(normalized)
    texts = [s.en for s in normalized]
    assert texts == ["First", "Overlaps second", "Same start as overlap", "Second"]


def test_split_long_sentences_keeps_all_words_when_duration_is_tiny() -> None:
    tiny = Sentence(
        start_ms=100,
        end_ms=102,
        en="alpha beta gamma delta epsilon zeta eta theta",
    )
    parts = split_long_sentences([tiny], max_duration_ms=10_000, max_chars=12)
    _assert_interval_invariants(parts)
    assert "theta" in " ".join(p.en for p in parts)


@pytest.mark.parametrize(
    "stderr",
    [
        "ERROR: [youtube] 00000000000: This video is unavailable",
        "WARNING: [youtube] 00000000000: Unable to download webpage: HTTP Error 429: Too Many Requests\nERROR: [youtube] 00000000000: This video is unavailable",
        "ERROR: [youtube] abcdefghijk: Private video. Sign in if you've been granted access to this video",
        "ERROR: [youtube] abcdefghijk: Join this channel to get access to members-only content.",
        "ERROR: [youtube] abcdefghijk: Sign in to confirm your age. This video may be inappropriate for some users.",
        "ERROR: [youtube] abcdefghijk: Video unavailable. The uploader has not made this video available in your country",
        "ERROR: [youtube] abcdefghijk: This video is no longer available due to a copyright claim.",
        "ERROR: [youtube] abcdefghijk: This video is no longer available because the YouTube account associated with this video has been terminated.",
    ],
)
def test_classify_ytdlp_stderr_explicit_inaccessible(stderr: str) -> None:
    err = classify_ytdlp_stderr(stderr)
    assert isinstance(err, VideoUnavailableError)


@pytest.mark.parametrize(
    "stderr",
    [
        "",
        "WARNING: [youtube] abcdefghijk: Unable to download webpage: HTTP Error 429: Too Many Requests",
        "WARNING: No supported JavaScript runtime could be found",
        "some random provider stderr without an explicit error",
        "ERROR: [youtube] abcdefghijk: HTTP Error 429: Too Many Requests",
        "ERROR: [youtube] abcdefghijk: This content isn't available, try again later.",
        "ERROR: [youtube] abcdefghijk: Sign in to confirm you're not a bot.",
        "ERROR: [youtube] abcdefghijk: All player responses are invalid. Your IP is likely being blocked by Youtube",
        "ERROR: [youtube] abcdefghijk: Failed to extract any player response",
        "ERROR: HTTPSConnectionPool(host='www.youtube.com', port=443): Read timed out.",
    ],
)
def test_classify_ytdlp_stderr_transient_or_generic_is_provider_error(stderr: str) -> None:
    err = classify_ytdlp_stderr(stderr)
    assert isinstance(err, TranscriptProviderError)
    assert not isinstance(err, VideoUnavailableError)


def test_http_transcript_cold_and_warm_en_only_and_bilingual() -> None:
    session_factory = reset_db_engine_for_tests()
    calls = {"n": 0}

    def en_only_fetcher(video_id: str) -> list[Sentence]:
        calls["n"] += 1
        return [
            Sentence(start_ms=0, end_ms=2000, en="Hello world.", vi=None),
            Sentence(start_ms=2000, end_ms=4000, en="How are you?", vi=None),
        ]

    bilingual_vid = "M7lc1UVf-VE"

    def bilingual_fetcher(video_id: str) -> list[Sentence]:
        calls["n"] += 1
        return [
            Sentence(start_ms=0, end_ms=2500, en="Welcome.", vi="Chào mừng."),
        ]

    app = create_app()
    app.state.application_ytdlp = ApplicationYtdlp(session_factory=session_factory)
    client = TestClient(app)

    # Seed via ApplicationYtdlp directly with custom fetcher, then verify HTTP warm cache hits DB with 0 provider calls.
    cold_en = app.state.application_ytdlp.get_transcript(VIDEO_ID, fetcher=en_only_fetcher)
    assert len(cold_en) == 2
    assert calls["n"] == 1

    # Replace runner on default fetcher path by making any real yt-dlp call blow up if cache misses.
    def fail_if_called(_video_id: str) -> list[Sentence]:
        raise AssertionError("warm cache should not fetch from provider")

    assert app.state.application_ytdlp.get_transcript(VIDEO_ID, fetcher=fail_if_called) == cold_en

    warm_en_resp = client.get(f"/api/v1/videos/{VIDEO_ID}/transcript")
    assert warm_en_resp.status_code == 200
    body = warm_en_resp.json()
    assert body["video_id"] == VIDEO_ID
    assert body["sentences"] == [
        {"id": "1", "en": "Hello world.", "vi": None, "startMs": 0, "endMs": 2000},
        {"id": "2", "en": "How are you?", "vi": None, "startMs": 2000, "endMs": 4000},
    ]

    cold_bi = app.state.application_ytdlp.get_transcript(bilingual_vid, fetcher=bilingual_fetcher)
    assert len(cold_bi) == 1
    assert calls["n"] == 2

    assert app.state.application_ytdlp.get_transcript(bilingual_vid, fetcher=fail_if_called) == cold_bi

    warm_bi_resp = client.get(f"/api/v1/videos/{bilingual_vid}/transcript")
    assert warm_bi_resp.status_code == 200
    assert warm_bi_resp.json() == {
        "video_id": bilingual_vid,
        "sentences": [
            {"id": "1", "en": "Welcome.", "vi": "Chào mừng.", "startMs": 0, "endMs": 2500},
        ],
    }


def test_http_transcript_cold_service_path_with_fixture_runner() -> None:
    session_factory = reset_db_engine_for_tests()
    en_json3 = (FIXTURES / "sample_en_asr_overlap.json3").read_text(encoding="utf-8")
    vi_vtt = (FIXTURES / "sample_vi.vtt").read_text(encoding="utf-8")

    class FakeFetcher:
        def __init__(self) -> None:
            self.list_calls = 0

        def list_subtitle_tracks(self, video_id: str) -> list[SubTrack]:
            self.list_calls += 1
            return [
                SubTrack(lang="en", is_auto=True),
                SubTrack(lang="vi", is_auto=False),
            ]

        def download_subtitle_json3(self, *args, **kwargs):
            return en_json3 if args[1] == "en" else None

        def download_subtitle_json3_many(self, *args, **kwargs):
            return {}

        def download_subtitle_vtt(self, video_id: str, lang: str, *, is_auto: bool) -> str:
            return vi_vtt

    fake_fetcher = FakeFetcher()
    app = create_app()
    app.state.application_ytdlp = ApplicationYtdlp(session_factory=session_factory)
    client = TestClient(app)

    # Cold fetch via ServiceYtdlp + fixture fetcher
    cold = app.state.application_ytdlp.get_transcript(
        VIDEO_ID,
        fetcher=lambda vid: ServiceYtdlp(fetcher=fake_fetcher).fetch_sentences(vid),
    )
    _assert_interval_invariants(cold)
    assert fake_fetcher.list_calls == 1

    # Warm HTTP GET returns from DB with 0 provider calls
    resp = client.get(f"/api/v1/videos/{VIDEO_ID}/transcript")
    assert resp.status_code == 200
    data = resp.json()
    assert data["video_id"] == VIDEO_ID
    assert len(data["sentences"]) == len(cold)
    assert fake_fetcher.list_calls == 1


def test_http_transcript_error_distinction_and_ui_detail_shape() -> None:
    reset_db_engine_for_tests()
    app = create_app()

    class ErrorApp:
        def __init__(self, exc: Exception) -> None:
            self._exc = exc

        def get_transcript(self, video_id: str) -> list[Sentence]:
            raise self._exc

    client = TestClient(app)

    # 1. Invalid ID
    r_invalid = client.get("/api/v1/videos/not-valid-id/transcript")
    assert r_invalid.status_code == 422
    assert r_invalid.json()["code"] == "INVALID_VIDEO_ID"
    assert isinstance(r_invalid.json()["detail"], str)

    # 2. Explicitly inaccessible video
    app.state.application_ytdlp = ErrorApp(
        VideoUnavailableError("ERROR: [youtube] 00000000000: This video is unavailable")
    )
    r_unavail = client.get("/api/v1/videos/00000000000/transcript")
    assert r_unavail.status_code == 404
    assert r_unavail.json()["code"] == "VIDEO_UNAVAILABLE"
    assert isinstance(r_unavail.json()["detail"], str)

    # 3. Valid video with no usable English captions
    app.state.application_ytdlp = ErrorApp(
        NoEnglishSubtitlesError("no English subtitles for video_id=xxxxxxxxxxx")
    )
    r_no_en = client.get("/api/v1/videos/xxxxxxxxxxx/transcript")
    assert r_no_en.status_code == 404
    assert r_no_en.json()["code"] == "NO_ENGLISH_CAPTIONS"
    assert isinstance(r_no_en.json()["detail"], str)

    # 4. Temporary / ambiguous provider failure
    app.state.application_ytdlp = ErrorApp(
        TranscriptProviderError("HTTP Error 429: Too Many Requests")
    )
    r_provider = client.get("/api/v1/videos/dQw4w9WgXcQ/transcript")
    assert r_provider.status_code == 502
    assert r_provider.json()["code"] == "TRANSCRIPT_PROVIDER_ERROR"
    assert isinstance(r_provider.json()["detail"], str)
    assert "429" not in r_provider.json()["detail"]


def test_ytdlp_caption_fetcher_distinguishes_subproc_outcomes() -> None:
    def unavailable_runner(args):
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=1,
            stdout="null",
            stderr=(
                "WARNING: [youtube] 00000000000: Unable to download webpage: HTTP Error 429\n"
                "ERROR: [youtube] 00000000000: This video is unavailable\n"
            ),
        )

    with pytest.raises(VideoUnavailableError):
        YtdlpCaptionFetcher(runner=unavailable_runner).list_subtitle_tracks("00000000000")

    def generic_runner(args):
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=1,
            stdout="",
            stderr="some generic yt-dlp failure output",
        )

    with pytest.raises(TranscriptProviderError):
        YtdlpCaptionFetcher(runner=generic_runner).list_subtitle_tracks("dQw4w9WgXcQ")

    def no_en_track_runner(args):
        return subprocess.CompletedProcess(
            args=list(args),
            returncode=0,
            stdout=json.dumps({"subtitles": {"vi": []}, "automatic_captions": {}}),
            stderr="",
        )

    with pytest.raises(NoEnglishSubtitlesError):
        ServiceYtdlp(fetcher=YtdlpCaptionFetcher(runner=no_en_track_runner)).fetch_sentences(
            "dQw4w9WgXcQ"
        )
