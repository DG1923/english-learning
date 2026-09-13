from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def api_root() -> Path:
    """Return apps/backend directory."""
    return Path(__file__).resolve().parents[3]


def load_settings() -> dict[str, Any]:
    path = api_root() / "config" / "settings.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        data.setdefault("database", {})["url"] = db_url
    return data
