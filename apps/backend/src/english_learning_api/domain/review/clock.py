"""Authoritative system UTC clock injected at the composition root."""
from __future__ import annotations

from datetime import datetime, timezone


class SystemUtcClock:
    """Server UTC clock implementing the narrow ``UtcClock`` Port."""

    def now_utc(self) -> datetime:
        """Return the current timezone-aware UTC instant."""
        return datetime.now(timezone.utc)
