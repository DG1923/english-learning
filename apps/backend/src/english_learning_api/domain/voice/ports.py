from __future__ import annotations

from typing import Protocol

from english_learning_api.domain.ai_ports import ConversationMemory, MissionBriefing


class SessionTargets(Protocol):
    """Where voice-session target phrases live for the owning process.

    The durable channel is the ``audio_manifest`` column; this port is the
    in-process shortcut so Xray can resolve targets without a DB round-trip.
    """

    def get(self, session_id: str) -> tuple[str, ...]:
        """Return the target phrases for ``session_id`` (empty when unknown)."""
        ...

    def set(self, session_id: str, phrases: tuple[str, ...]) -> None:
        """Record the target phrases for ``session_id``."""
        ...

    def pop(self, session_id: str) -> None:
        """Forget ``session_id``; no error when unknown."""
        ...


class InMemorySessionTargets:
    """Dict-backed ``SessionTargets``; the production default."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[str, ...]] = {}

    def get(self, session_id: str) -> tuple[str, ...]:
        return self._store.get(session_id, ())

    def set(self, session_id: str, phrases: tuple[str, ...]) -> None:
        self._store[session_id] = tuple(phrases)

    def pop(self, session_id: str) -> None:
        self._store.pop(session_id, None)


__all__ = [
    "ConversationMemory",
    "InMemorySessionTargets",
    "MissionBriefing",
    "SessionTargets",
]
