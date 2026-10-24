from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.translate import (
    TranslateError,
    Translator,
    ServiceTranslate,
)
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.infra.db.crud.sentences import update_vi
from english_learning_api.infra.db.crud.translations import SqlAlchemyTranslationCache
from english_learning_api.infra.translate.translate_gtx import GtxTranslator
from english_learning_api.shared.exception import (
    InfrastructureException,
    ValidationException,
)

__all__ = [
    "ApplicationTranslate",
    "TranslateError",
    "YOUTUBE_ID_RE",
]


@dataclass
class ApplicationTranslate:
    session_factory: sessionmaker[Session]
    default_translator: Translator | None = None

    def translate(
        self,
        text: str,
        *,
        translator: Translator | None = None,
        source: str = "en",
        target: str = "vi",
        video_id: str | None = None,
        sentence_id: str | None = None,
    ) -> str:
        if source != "en" or target != "vi":
            raise ValidationException("only en→vi supported")
        if video_id is not None and not YOUTUBE_ID_RE.match(video_id):
            raise ValidationException("invalid YouTube video_id")

        provider = translator or self.default_translator or GtxTranslator()
        try:
            with self.session_factory() as session:
                vi = ServiceTranslate(
                    translator=provider,
                    cache=SqlAlchemyTranslationCache(session),
                ).translate_en_to_vi(text, source=source, target=target)
                if video_id and sentence_id:
                    update_vi(session, video_id, sentence_id, vi)
        except TranslateError as exc:
            raise ValidationException(str(exc)) from exc
        except RuntimeError as exc:
            raise InfrastructureException(str(exc)) from exc
        return vi
