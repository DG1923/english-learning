from __future__ import annotations

from english_learning_api.api.app import create_app

app = create_app()

__all__ = ["app", "create_app"]