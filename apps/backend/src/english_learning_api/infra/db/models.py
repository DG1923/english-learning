from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text, UniqueConstraint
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


class IdentityOwnerRow(Base):
    """#72 — stable, never-reassigned internal owner for a verified (iss, sub)."""

    __tablename__ = "identity_owners"
    __table_args__ = (UniqueConstraint("issuer", "subject", name="uq_identity_owner_subject"),)

    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    issuer: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[int] = mapped_column(Integer, nullable=False)


class IdentitySessionRow(Base):
    """#72 — opaque server-side session; the token itself is never stored."""

    __tablename__ = "identity_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    issuer: Mapped[str] = mapped_column(String(512), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    issued_at: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    rotated_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revoked_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


class IdentityPendingRow(Base):
    """#72 — single-use authorization attempt (state, nonce, PKCE verifier)."""

    __tablename__ = "identity_pending_logins"

    handle_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    state: Mapped[str] = mapped_column(String(128), nullable=False)
    nonce: Mapped[str] = mapped_column(String(128), nullable=False)
    code_verifier: Mapped[str] = mapped_column(String(256), nullable=False)
    created_at: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[int] = mapped_column(Integer, nullable=False)
    consumed_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


class UserProfileRow(Base):
    """#95 — one stable account profile keyed by the shared owner id."""

    __tablename__ = "user_profiles"

    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[int] = mapped_column(Integer, nullable=False)


class LocalAuthIdentityRow(Base):
    """#95 — separate local provider identity; password hash stays server-side."""

    __tablename__ = "local_auth_identities"
    __table_args__ = (
        UniqueConstraint("username_norm", name="uq_local_identity_username_norm"),
    )

    owner_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("user_profiles.owner_id", ondelete="CASCADE"), primary_key=True
    )
    username_norm: Mapped[str] = mapped_column(String(128), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[int] = mapped_column(Integer, nullable=False)


class GuestTransferRow(Base):
    """#95 — one-time guest link slot; no guest records are moved by this slice."""

    __tablename__ = "guest_transfers"
    __table_args__ = (Index("ix_guest_transfers_dest", "dest_owner_id"),)

    guest_owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dest_owner_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[int] = mapped_column(Integer, nullable=False)
    consumed_at: Mapped[int | None] = mapped_column(Integer, nullable=True)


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
