from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class VideoRow(Base):
    __tablename__ = "videos"

    video_id: Mapped[str] = mapped_column(String(11), primary_key=True)
    sentences: Mapped[list[SentenceRow]] = relationship(
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="SentenceRow.position",
    )


class SentenceRow(Base):
    __tablename__ = "sentences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    video_id: Mapped[str] = mapped_column(
        String(11), ForeignKey("videos.video_id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    en: Mapped[str] = mapped_column(Text, nullable=False)
    vi: Mapped[str | None] = mapped_column(Text, nullable=True)

    video: Mapped[VideoRow] = relationship(back_populates="sentences")


class TranslationCacheRow(Base):
    __tablename__ = "translation_cache"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    target: Mapped[str] = mapped_column(String(16), nullable=False)
    text_en: Mapped[str] = mapped_column(Text, nullable=False)
    text_vi: Mapped[str] = mapped_column(Text, nullable=False)


class CatalogWordRow(Base):
    __tablename__ = "vocabulary_catalog"

    word_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    word: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    part_of_speech: Mapped[str] = mapped_column(String(32), nullable=False)
    phonetic: Mapped[str] = mapped_column(String(128), nullable=False)
    meaning: Mapped[str] = mapped_column(Text, nullable=False)
    example: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    exam_tags_json: Mapped[str] = mapped_column(Text, nullable=False)
    has_toeic: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    has_ielts: Mapped[bool] = mapped_column(Boolean, nullable=False, index=True)
    cefr_level: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    tag_label: Mapped[str] = mapped_column(String(32), nullable=False)
    audio_url: Mapped[str] = mapped_column(String(255), nullable=False)
    audio_mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    audio_duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    audio_source: Mapped[str] = mapped_column(String(64), nullable=False)
    provenance_json: Mapped[str] = mapped_column(Text, nullable=False)
