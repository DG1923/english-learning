from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from fsrs import Card, Rating, Scheduler, State
from sqlalchemy.orm import Session

from english_learning_api.domain.ai_ports import (
    ConversationMemory,
    GrammarHabitEntry,
    PronunciationRedflagEntry,
)
from english_learning_api.infra.db.models import Base as ShareBase

try:
    from db.models import (
        Base as DbBase,
        GrammarHabit,
        PronunciationRedflag,
        Session as SessionRow,
        VocabCard,
    )
except Exception:  # pragma: no cover - db package optional at import time
    DbBase = None  # type: ignore
    GrammarHabit = None  # type: ignore
    PronunciationRedflag = None  # type: ignore
    SessionRow = None  # type: ignore
    VocabCard = None  # type: ignore


def _naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _aware_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _ensure_schema(session: Session) -> None:
    bind = getattr(session, "bind", None)
    if bind is None:
        return
    try:
        ShareBase.metadata.create_all(bind=bind)
    except Exception:
        pass
    if DbBase is not None:
        try:
            DbBase.metadata.create_all(bind=bind)
        except Exception:
            pass


def _card_from_row(row) -> Card:
    due = _aware_utc(row.due) if row.due is not None else datetime.now(timezone.utc)
    last_review = _aware_utc(row.last_review)
    state_value = getattr(row, "state", 0) or 0
    if state_value not in (1, 2, 3):
        state = State.Learning
    else:
        state = State(state_value)
    stability = getattr(row, "stability", 0.0) or 0.0
    difficulty = getattr(row, "difficulty", 0.0) or 0.0
    return Card(
        card_id=None,
        state=state,
        step=None,
        stability=stability if stability > 0 else None,
        difficulty=difficulty if difficulty > 0 else None,
        due=due,
        last_review=last_review,
    )


class SqliteMemory(ConversationMemory):
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._session_factory = session_factory
        self._scheduler = Scheduler()

    def _open(self) -> Session:
        session = self._session_factory()
        _ensure_schema(session)
        return session

    def get_due_phrases(self, user_id: str, limit: int) -> list[str]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session = self._open()
        try:
            rows = (
                session.query(VocabCard)
                .filter(VocabCard.user_id == user_id, VocabCard.due <= now)
                .order_by(VocabCard.due.asc())
                .limit(limit)
                .all()
            )
            return [row.phrase for row in rows]
        finally:
            session.close()

    def get_top_habit(self, user_id: str) -> GrammarHabitEntry | None:
        session = self._open()
        try:
            row = (
                session.query(GrammarHabit)
                .filter(GrammarHabit.user_id == user_id)
                .order_by(GrammarHabit.occurrence_count.desc(), GrammarHabit.last_seen_at.desc())
                .first()
            )
            if row is None:
                return None
            return GrammarHabitEntry(
                pattern=row.error_category,
                count=row.occurrence_count or 0,
                example=row.example_wrong or "",
            )
        finally:
            session.close()

    def record_usage(self, user_id: str, phrase: str) -> None:
        now = datetime.now(timezone.utc)
        session = self._open()
        try:
            row = (
                session.query(VocabCard)
                .filter(VocabCard.user_id == user_id, VocabCard.phrase == phrase)
                .first()
            )
            if row is None:
                row = VocabCard(
                    user_id=user_id,
                    phrase=phrase,
                    due=now.replace(tzinfo=None),
                )
                session.add(row)
                session.flush()
            card = _card_from_row(row)
            new_card, _ = self._scheduler.review_card(card, Rating.Good, review_datetime=now)
            row.due = _naive_utc(new_card.due) or now.replace(tzinfo=None)
            row.stability = float(new_card.stability or 0.0)
            row.difficulty = float(new_card.difficulty or 0.0)
            row.state = int(new_card.state.value)
            row.last_review = _naive_utc(new_card.last_review)
            row.reps = (row.reps or 0) + 1
            row.success_usage_count = (row.success_usage_count or 0) + 1
            session.commit()
        finally:
            session.close()

    def record_habit(self, user_id: str, pattern: str, example: str) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session = self._open()
        try:
            row = (
                session.query(GrammarHabit)
                .filter(GrammarHabit.user_id == user_id, GrammarHabit.error_category == pattern)
                .first()
            )
            if row is None:
                row = GrammarHabit(
                    user_id=user_id,
                    error_category=pattern,
                    occurrence_count=0,
                )
                session.add(row)
            row.occurrence_count = (row.occurrence_count or 0) + 1
            row.example_wrong = example
            row.last_seen_at = now
            session.commit()
        finally:
            session.close()

    def record_pronunciation(
        self, user_id: str, word: str, user_ipa: str, target_ipa: str
    ) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session = self._open()
        try:
            row = (
                session.query(PronunciationRedflag)
                .filter(PronunciationRedflag.user_id == user_id, PronunciationRedflag.word == word)
                .first()
            )
            if row is None:
                row = PronunciationRedflag(
                    user_id=user_id,
                    word=word,
                    fail_count=0,
                    mastered=False,
                )
                session.add(row)
            row.expected_ipa = target_ipa
            row.user_actual_ipa = user_ipa
            row.fail_count = (row.fail_count or 0) + 1
            row.mastered = False
            row.last_seen_at = now
            session.commit()
        finally:
            session.close()

    def save_session_transcript(
        self, user_id: str, session_id: str, transcript: str
    ) -> None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session = self._open()
        try:
            row = None
            if hasattr(SessionRow, "session_id"):
                row = (
                    session.query(SessionRow)
                    .filter(SessionRow.user_id == user_id, SessionRow.session_id == session_id)
                    .first()
                )
            if row is None:
                row = SessionRow(
                    user_id=user_id,
                    session_id=session_id,
                    topic_id=session_id if session_id else "session",
                    started_at=now,
                    transcript=transcript,
                )
                session.add(row)
            else:
                row.transcript = transcript
                if row.ended_at is None:
                    row.ended_at = now
            session.commit()
        finally:
            session.close()
