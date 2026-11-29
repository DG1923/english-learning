"""YouTube captions domain — ServiceYtdlp + Protocol."""

from __future__ import annotations

from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp.ports import (
    CaptionFetcher,
    NoEnglishSubtitlesError,
    TranscriptProviderError,
    VideoUnavailableError,
)
from english_learning_api.domain.ytdlp.service import ServiceYtdlp
from english_learning_api.shared.settings.ytdlp import SentenceLimits

__all__ = [
    "CaptionFetcher",
    "NoEnglishSubtitlesError",
    "SentenceLimits",
    "ServiceYtdlp",
    "TranscriptProviderError",
    "VideoUnavailableError",
    "YOUTUBE_ID_RE",
]
