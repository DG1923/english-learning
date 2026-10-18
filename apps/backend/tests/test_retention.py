from __future__ import annotations

import os
import time
from datetime import timedelta
from pathlib import Path

from english_learning_api.infra.audio.retention_job import purge_expired_audio


def test_purge_expired_audio_deletes_expired(tmp_path: Path) -> None:
    store_dir = tmp_path / "audio_store"
    p = store_dir / "sessions" / "sess-1" / "0.webm"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x")
    old = time.time() - 2 * 86400
    os.utime(p, (old, old))

    purge_expired_audio(store_dir, 1)

    assert not p.exists()


def test_purge_expired_audio_keeps_fresh(tmp_path: Path) -> None:
    store_dir = tmp_path / "audio_store"
    p = store_dir / "sessions" / "sess-1" / "0.webm"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x")

    purge_expired_audio(store_dir, 1)

    assert p.exists()


def test_purge_expired_audio_accepts_str_and_timedelta(tmp_path: Path) -> None:
    store_dir = tmp_path / "audio_store"
    p = store_dir / "sessions" / "s" / "0.webm"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"x")
    old = time.time() - 2 * 86400
    os.utime(p, (old, old))

    purge_expired_audio(str(store_dir), timedelta(days=1))

    assert not p.exists()
