from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StructureResult:
    """Result of enforcing structure on a learner turn.

    Attributes:
        follow_up: Follow-up prompt when the turn lacks structure, else ``None``.
    """

    follow_up: str | None = None
