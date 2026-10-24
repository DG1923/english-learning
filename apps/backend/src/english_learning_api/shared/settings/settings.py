from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

from english_learning_api.shared.settings.ytdlp import SentenceLimits as YtdlpSetting


class TranscriptSetting(BaseSettings):
    """Tunable parameters for transcript/sentence splitting.

    Override via env with the ``TRANSCRIPT__`` prefix, e.g.
    ``TRANSCRIPT__MAX_CHARS=200``. Constructor arguments win over env;
    all fields have defaults.

    Attributes:
        max_duration_ms: Maximum duration of a sentence in milliseconds.
        max_chars: Maximum number of characters in a sentence.
        max_gap_ms: Maximum gap between words to keep in one sentence.
    """

    model_config = SettingsConfigDict(
        env_prefix="TRANSCRIPT__",
        frozen=True,
        extra="ignore",
    )

    max_duration_ms: int = Field(default=10_000, gt=0)
    max_chars: int = Field(default=140, gt=0)
    max_gap_ms: int = Field(default=800, gt=0)


class Settings(BaseSettings):
    """Root application settings.

    Aggregates per-module sub-settings. Every field has a default so the
    application runs without a ``.env`` file.

    Attributes:
        transcript: Tunable parameters for transcript/sentence splitting.
    """

    model_config = SettingsConfigDict(
        frozen=True,
        extra="ignore",
    )

    transcript: TranscriptSetting = Field(default_factory=TranscriptSetting)
    ytdlp: YtdlpSetting = Field(default_factory=YtdlpSetting)
