from __future__ import annotations

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

from english_learning_api.shared.settings.courses import CoursesSetting
from english_learning_api.shared.settings.identity import IdentitySetting
from english_learning_api.shared.settings.review import ReviewSetting
from english_learning_api.shared.settings.vocabulary_catalog import (
    VocabularyCatalogSetting,
)
from english_learning_api.shared.settings.ytdlp import SentenceLimits as YtdlpSetting


class TranscriptSetting(BaseSettings):
    """Tunable parameters for transcript/sentence splitting.

    Override via env, e.g. ``TRANSCRIPT_MAX_CHARS=200``.
    Constructor arguments win over env; all fields have defaults.
    """

    model_config = SettingsConfigDict(
        env_prefix="TRANSCRIPT_",
        frozen=True,
        extra="ignore",
    )

    max_duration_ms: int = Field(default=10_000, gt=0)
    max_chars: int = Field(default=140, gt=0)
    max_gap_ms: int = Field(default=800, gt=0)


class LlmSetting(BaseSettings):
    """LLM endpoint settings for the voice agent (single source of truth).

    Read from env: ``LLM_API_URL``, ``LLM_API_MODEL``, ``LLM_API_KEY``.
    Empty values fall back to ``config/settings.yaml`` (``voice.llm.*``).
    """

    model_config = SettingsConfigDict(
        env_prefix="LLM_API_",
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )

    url: str = Field(default="", validation_alias=AliasChoices("url", "base_url", "LLM_API_URL"))
    model: str = Field(default="", validation_alias=AliasChoices("model", "LLM_API_MODEL"))
    key: str = Field(default="", validation_alias=AliasChoices("key", "api_key", "LLM_API_KEY"))


class TtsSetting(BaseSettings):
    """TTS endpoint settings (single source of truth).

    Read from env: ``TTS_URL``, ``TTS_KEY``, ``TTS_VOICE``, ``TTS_MODEL``.
    ``OPENAI_API_URL`` / ``OPENAI_API_KEY`` are accepted as aliases.
    Empty URL means: use the local free edge-tts synthesizer.
    """

    model_config = SettingsConfigDict(
        env_prefix="TTS_",
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )

    url: str = Field(default="", validation_alias=AliasChoices("url", "base_url", "TTS_URL", "OPENAI_API_URL"))
    key: str = Field(default="", validation_alias=AliasChoices("key", "api_key", "TTS_KEY", "OPENAI_API_KEY"))
    voice: str = Field(default="alloy", validation_alias=AliasChoices("voice", "TTS_VOICE"))
    model: str = Field(default="", validation_alias=AliasChoices("model", "TTS_MODEL"))


class LivekitSetting(BaseSettings):
    """LiveKit Cloud/self-host connection (single source of truth).

    Read from env: ``LIVEKIT_URL``, ``LIVEKIT_API_KEY``, ``LIVEKIT_API_SECRET``.
    ``LIVEKIT_PUBLIC_URL`` is the browser-reachable address handed out in
    tokens (inside Docker the server URL is internal, browsers need the
    host address).
    """

    model_config = SettingsConfigDict(
        env_prefix="LIVEKIT_",
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )

    url: str = ""
    public_url: str = ""
    api_key: str = Field(default="", validation_alias=AliasChoices("api_key", "key", "LIVEKIT_API_KEY"))
    api_secret: str = Field(default="", validation_alias=AliasChoices("api_secret", "secret", "LIVEKIT_API_SECRET"))


class Settings(BaseSettings):
    """Root application settings (single source of truth).

    Priority: constructor args > environment > ``.env`` > ``config/settings.yaml``
    > defaults. Every field has a default so the application runs
    without a ``.env`` file.
    """

    model_config = SettingsConfigDict(
        frozen=True,
        extra="ignore",
        populate_by_name=True,
    )

    transcript: TranscriptSetting = Field(default_factory=TranscriptSetting)
    ytdlp: YtdlpSetting = Field(default_factory=YtdlpSetting)
    llm: LlmSetting = Field(default_factory=LlmSetting)
    tts: TtsSetting = Field(default_factory=TtsSetting)
    livekit: LivekitSetting = Field(default_factory=LivekitSetting)
    vocabulary_catalog: VocabularyCatalogSetting = Field(
        default_factory=VocabularyCatalogSetting
    )
    identity: IdentitySetting = Field(default_factory=IdentitySetting)
    review: ReviewSetting = Field(default_factory=ReviewSetting)
    courses: CoursesSetting = Field(default_factory=CoursesSetting)
    database_url: str = Field(
        default="sqlite:///./english_learning.db",
        validation_alias=AliasChoices("database_url", "url", "DATABASE_URL"),
    )
