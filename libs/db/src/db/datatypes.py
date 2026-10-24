from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Shared declarative base for the db lib models."""


class VocabCard(Base):
    __tablename__ = "vocab_cards"
    __table_args__ = (UniqueConstraint("user_id", "phrase", name="uq_vocab_cards_user_phrase"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    phrase: Mapped[str] = mapped_column(String(255), nullable=False)
    meaning: Mapped[str | None] = mapped_column(Text, nullable=True)
    topic: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # FSRS state (kept as individual columns for queryability; matches fsrs.Card)
    due: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    stability: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    difficulty: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    state: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_review: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    success_usage_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class GrammarHabit(Base):
    __tablename__ = "grammar_habits"
    __table_args__ = (UniqueConstraint("user_id", "error_category", name="uq_grammar_habits_user_category"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    error_category: Mapped[str] = mapped_column(String(255), nullable=False)
    example_wrong: Mapped[str | None] = mapped_column(Text, nullable=True)
    example_upgraded: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurrence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PronunciationRedflag(Base):
    __tablename__ = "pronunciation_redflags"
    __table_args__ = (UniqueConstraint("user_id", "word", name="uq_pronunciation_redflags_user_word"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    word: Mapped[str] = mapped_column(String(255), nullable=False)
    expected_ipa: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_actual_ipa: Mapped[str | None] = mapped_column(Text, nullable=True)
    fail_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    mastered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    topic_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="")
    audio_manifest: Mapped[str | None] = mapped_column(Text, nullable=True)