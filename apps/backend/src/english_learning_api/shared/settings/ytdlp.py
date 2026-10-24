from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class SentenceLimits(BaseSettings):
    """Tunable sentence-splitting limits for YouTube captions.

    Override via env with the ``YTDLP__`` prefix, e.g.
    ``YTDLP__MAX_CHARS=200``. Constructor arguments win over env;
    all fields have defaults.

    Attributes:
        max_duration_ms: Maximum duration of a sentence in milliseconds.
        max_chars: Maximum number of characters in a sentence.
        max_gap_ms: Maximum gap between words to keep in one sentence.
    """

    model_config = SettingsConfigDict(
        env_prefix="YTDLP__",
        frozen=True,
        extra="ignore",
    )

    max_duration_ms: int = Field(default=10_000, gt=0)
    max_chars: int = Field(default=140, gt=0)
    max_gap_ms: int = Field(default=800, gt=0)
