from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.transcript import Sentence
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp import NoEnglishSubtitlesError, ServiceYtdlp
from english_learning_api.shared.exception import InfrastructureException

__all__ = [
    "ApplicationYtdlp",
    "NoEnglishSubtitlesError",
    "YOUTUBE_ID_RE",
]


@dataclass
class ApplicationYtdlp:
    session_factory: sessionmaker[Session]
    default_fetcher: Callable[[str], list[Sentence]] | None = None
    load_transcript: Callable[[Session, str], list[Sentence] | None] | None = None
    save_transcript: Callable[[Session, str, list[Sentence]], None] | None = None

    def get_transcript(
        self,
        video_id: str,
        *,
        fetcher: Callable[[str], list[Sentence]] | None = None,
    ) -> list[Sentence]:
        if self.load_transcript is None or self.save_transcript is None:
            raise InfrastructureException("no transcript store configured")
        with self.session_factory() as session:
            cached = self.load_transcript(session, video_id)
            if cached is not None and any(s.vi for s in cached):
                return cached

        fetch = fetcher or self.default_fetcher
        if fetch is None:
            raise InfrastructureException("no caption fetcher configured")
        sentences = fetch(video_id)

        with self.session_factory() as session:
            self.save_transcript(session, video_id, sentences)
        return sentences
