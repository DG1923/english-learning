from __future__ import annotations

import json

from sqlalchemy import func, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from english_learning_api.domain.vocabulary_catalog import (
    CatalogAudioRef,
    CatalogCard,
    CatalogProvenance,
    CatalogQuery,
    CefrLevel,
    ExamTag,
)
from english_learning_api.infra.db.errors import DbApiError
from english_learning_api.infra.db.models import CatalogWordRow


def _row_to_card(row: CatalogWordRow) -> CatalogCard:
    raw_exams = json.loads(row.exam_tags_json)
    exam_tags: tuple[ExamTag, ...] = tuple(sorted(str(tag) for tag in raw_exams))  # type: ignore[assignment]
    provenance = CatalogProvenance.model_validate_json(row.provenance_json)
    cefr: CefrLevel = row.cefr_level  # type: ignore[assignment]
    return CatalogCard(
        word_id=row.word_id,
        word=row.word,
        part_of_speech=row.part_of_speech,
        phonetic=row.phonetic,
        meaning=row.meaning,
        example=row.example,
        topic=row.topic,
        exam_tags=exam_tags,
        cefr_level=cefr,
        tag_label=row.tag_label,
        audio=CatalogAudioRef(
            url=row.audio_url,
            mime_type=row.audio_mime_type,
            duration_ms=row.audio_duration_ms,
            source=row.audio_source,
        ),
        provenance=provenance,
    )


class SqliteVocabularyCatalogRepository:
    """SQLAlchemy repository implementing ``VocabularyCatalogRepository``."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def query_cards(self, query: CatalogQuery) -> tuple[tuple[CatalogCard, ...], int]:
        """Return deterministically ordered page slice and total match count."""
        try:
            stmt = self._session.query(CatalogWordRow)
            if query.exam == "TOEIC":
                stmt = stmt.filter(CatalogWordRow.has_toeic.is_(True))
            elif query.exam == "IELTS":
                stmt = stmt.filter(CatalogWordRow.has_ielts.is_(True))
            if query.cefr is not None:
                stmt = stmt.filter(CatalogWordRow.cefr_level == query.cefr)
            if query.topic is not None:
                stmt = stmt.filter(CatalogWordRow.topic == query.topic)
            if query.q is not None:
                escaped = (
                    query.q.lower()
                    .replace("\\", "\\\\")
                    .replace("%", "\\%")
                    .replace("_", "\\_")
                )
                pattern = f"%{escaped}%"
                stmt = stmt.filter(
                    or_(
                        func.lower(CatalogWordRow.word).like(pattern, escape="\\"),
                        func.lower(CatalogWordRow.meaning).like(pattern, escape="\\"),
                        func.lower(CatalogWordRow.example).like(pattern, escape="\\"),
                    )
                )

            total = stmt.count()
            rows = (
                stmt.order_by(
                    CatalogWordRow.cefr_level.asc(),
                    func.lower(CatalogWordRow.word).asc(),
                    CatalogWordRow.word_id.asc(),
                )
                .offset(query.offset)
                .limit(query.limit)
                .all()
            )
            return tuple(_row_to_card(row) for row in rows), total
        except SQLAlchemyError as exc:
            raise DbApiError(f"failed to query vocabulary catalog: {exc}") from exc

    def get_card(self, word_id: str) -> CatalogCard | None:
        """Return one catalog card by ``word_id``, or ``None`` if absent."""
        try:
            row = self._session.get(CatalogWordRow, word_id)
            if row is None:
                return None
            return _row_to_card(row)
        except SQLAlchemyError as exc:
            raise DbApiError(f"failed to load catalog card {word_id!r}: {exc}") from exc
