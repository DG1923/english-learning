from __future__ import annotations

from sqlalchemy.orm import Session

from english_learning_api.infra.models import TranslationCacheRow


def get_cached_translation(session: Session, key: str) -> str | None:
    row = session.get(TranslationCacheRow, key)
    return row.text_vi if row is not None else None


def save_cached_translation(
    session: Session,
    *,
    key: str,
    source: str,
    target: str,
    text_en: str,
    text_vi: str,
) -> None:
    existing = session.get(TranslationCacheRow, key)
    if existing is not None:
        existing.text_vi = text_vi
        existing.text_en = text_en
        existing.source = source
        existing.target = target
    else:
        session.add(
            TranslationCacheRow(
                key=key,
                source=source,
                target=target,
                text_en=text_en,
                text_vi=text_vi,
            )
        )
    session.commit()


class SqlAlchemyTranslationCache:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, key: str) -> str | None:
        return get_cached_translation(self._session, key)

    def set(
        self,
        key: str,
        *,
        source: str,
        target: str,
        text_en: str,
        text_vi: str,
    ) -> None:
        save_cached_translation(
            self._session,
            key=key,
            source=source,
            target=target,
            text_en=text_en,
            text_vi=text_vi,
        )
