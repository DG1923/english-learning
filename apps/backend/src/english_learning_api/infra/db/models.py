from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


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


__all__ = ["Base", "SentenceRow", "TranslationCacheRow", "VideoRow"]
