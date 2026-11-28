from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class VocabularyCatalogSetting(BaseSettings):
    """Tunable bounds and defaults for the S04 curated vocabulary catalog.

    Override via env with the ``VOCABULARY_CATALOG__`` prefix, e.g.
    ``VOCABULARY_CATALOG__DEFAULT_LIMIT=12``.

    Attributes:
        enabled: Feature flag to expose or disable the catalog API routes.
        default_limit: Default page size when ``limit`` query parameter is omitted.
        max_limit: Maximum allowed page size for bounded pagination.
        max_offset: Maximum allowed pagination offset.
        max_query_chars: Maximum length of search string ``q``.
        seed_version: Curated sample catalog provenance version identifier.
    """

    model_config = SettingsConfigDict(
        env_prefix="VOCABULARY_CATALOG__",
        frozen=True,
        extra="ignore",
    )

    enabled: bool = Field(default=True)
    default_limit: int = Field(default=10, gt=0, le=50)
    max_limit: int = Field(default=50, gt=0, le=100)
    max_offset: int = Field(default=10_000, ge=0)
    max_query_chars: int = Field(default=64, gt=0, le=256)
    seed_version: str = Field(default="s04-curated-sample-v1")
