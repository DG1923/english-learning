from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from english_learning_api.domain.transcript import Sentence
from english_learning_api.share.models import SentenceRow, VideoRow


def load(session: Session, video_id: str) -> list[Sentence] | None:
    video = session.get(VideoRow, video_id)
    if video is None:
        return None
    rows = session.scalars(
        select(SentenceRow)
        .where(SentenceRow.video_id == video_id)
        .order_by(SentenceRow.position)
    ).all()
    if not rows:
        return None
    return [
        Sentence(
            start_ms=row.start_ms,
            end_ms=row.end_ms,
            en=row.en,
            vi=row.vi,
        )
        for row in rows
    ]


def save(session: Session, video_id: str, sentences: list[Sentence]) -> None:
    existing = session.get(VideoRow, video_id)
    if existing is not None:
        session.delete(existing)
        session.flush()
    session.add(VideoRow(video_id=video_id))
    for index, sentence in enumerate(sentences):
        session.add(
            SentenceRow(
                video_id=video_id,
                position=index,
                start_ms=sentence.start_ms,
                end_ms=sentence.end_ms,
                en=sentence.en,
                vi=sentence.vi,
            )
        )
    session.commit()


def update_vi(
    session: Session, video_id: str, sentence_id: str, vi: str
) -> bool:
    """sentence_id is 1-based position string; return False if missing."""
    try:
        position = int(sentence_id) - 1
    except ValueError:
        return False
    if position < 0:
        return False
    row = session.scalars(
        select(SentenceRow)
        .where(SentenceRow.video_id == video_id)
        .where(SentenceRow.position == position)
    ).first()
    if row is None:
        return False
    row.vi = vi
    session.commit()
    return True
