from __future__ import annotations

from typing import Any

from english_learning_api.share.audio_store import AudioStore


def purge_expired_audio(root_dir: Any, retention_days: Any) -> None:
    store = AudioStore(root_dir=root_dir, retention_days=retention_days)
    store.purge_expired()
    return None
