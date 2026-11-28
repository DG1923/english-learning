from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.transcript import Sentence
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp import (
    NoEnglishSubtitlesError,
    ServiceYtdlp,
    TranscriptProviderError,
    VideoUnavailableError,
)
from english_learning_api.infra.db.crud.sentences import load, save
from english_learning_api.infra.ytdlp.ytdlp_download import YtdlpCaptionFetcher
from english_learning_api.shared.settings.load import sentence_limits_from_settings

__all__ = [
    "ApplicationYtdlp",
    "NoEnglishSubtitlesError",
    "TranscriptProviderError",
    "VideoUnavailableError",
    "YOUTUBE_ID_RE",
]


@dataclass
class ApplicationYtdlp:
    session_factory: sessionmaker[Session]

    def get_transcript(
        self,
        video_id: str,
        *,
        fetcher: Callable[[str], list[Sentence]] | None = None,
    ) -> list[Sentence]:
        with self.session_factory() as session:
            cached = load(session, video_id)
            if cached is not None:
                return cached

        fetch = fetcher or (
            lambda vid: ServiceYtdlp(
                fetcher=YtdlpCaptionFetcher(),
                limits=sentence_limits_from_settings(),
            ).fetch_sentences(vid)
        )
        sentences = fetch(video_id)
        if not sentences:
            raise NoEnglishSubtitlesError(
                f"empty English subtitles for video_id={video_id}"
            )

        with self.session_factory() as session:
            save(session, video_id, sentences)
        return sentences
