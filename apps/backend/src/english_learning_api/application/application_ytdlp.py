from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.transcript import Sentence
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp.ports import NoEnglishSubtitlesError
from english_learning_api.domain.ytdlp.service_ytdlp import ServiceYtdlp
from english_learning_api.shared.settings.load import sentence_limits_from_settings
from english_learning_api.share.crud.sentences import load, save
from english_learning_api.share.ytdlp_download import YtdlpCaptionFetcher

__all__ = [
    "ApplicationYtdlp",
    "NoEnglishSubtitlesError",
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
            if cached is not None and any(s.vi for s in cached):
                return cached

        fetch = fetcher or (
            lambda vid: ServiceYtdlp(
                fetcher=YtdlpCaptionFetcher(),
                limits=sentence_limits_from_settings(),
            ).fetch_sentences(vid)
        )
        sentences = fetch(video_id)

        with self.session_factory() as session:
            save(session, video_id, sentences)
        return sentences
