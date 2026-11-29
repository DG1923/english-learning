"""#95 — domain errors for local account registration."""
from __future__ import annotations

from english_learning_api.shared.exception.exceptions import ApplicationError


class DuplicateUsername(ApplicationError):
    """The normalized username is already registered by another account."""
