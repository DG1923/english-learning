from __future__ import annotations

from typing import Protocol

from english_learning_api.domain.transcript import SubTrack


class NoEnglishSubtitlesError(Exception):
    """Raised when the video has no usable English subtitle track."""


class VideoUnavailableError(Exception):
    """Raised when provider output explicitly shows the video is inaccessible."""


class TranscriptProviderError(RuntimeError):
    """Raised on temporary or ambiguous caption-provider failures."""


class CaptionFetcher(Protocol):
    def list_subtitle_tracks(self, video_id: str) -> list[SubTrack]: ...

    def download_subtitle_json3(
        self,
        video_id: str,
        lang: str,
        *,
        is_auto: bool,
        json3_url: str | None = None,
    ) -> str | None: ...

    def download_subtitle_json3_many(
        self,
        video_id: str,
        langs: list[str],
        *,
        is_auto: bool,
        url_by_lang: dict[str, str],
    ) -> dict[str, str]: ...

    def download_subtitle_vtt(
        self, video_id: str, lang: str, *, is_auto: bool
    ) -> str: ...
