"""YouTube captions domain — ServiceYtdlp + Protocol."""

from __future__ import annotations

from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp.ports import CaptionFetcher, NoEnglishSubtitlesError
from english_learning_api.domain.ytdlp.service_ytdlp import ServiceYtdlp
from english_learning_api.domain.ytdlp.settings import SentenceLimits

__all__ = [
    "CaptionFetcher",
    "NoEnglishSubtitlesError",
    "SentenceLimits",
    "ServiceYtdlp",
    "YOUTUBE_ID_RE",
]
