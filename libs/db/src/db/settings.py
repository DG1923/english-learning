from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    """Plain configuration model for the db lib.

    The lib does not read environment variables itself; the consuming
    service owns env mapping and builds this object.
    """

    database_url: str = "sqlite:///./english_learning.db"
    echo: bool = False


# Alias for callers that prefer a lib-prefixed name.
DbSettings = Settings