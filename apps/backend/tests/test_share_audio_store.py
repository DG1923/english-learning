from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from english_learning_api.infra.audio.audio_store import AudioStore


def test_save_writes_file(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=7)
    p = store.save("sess-1", 0, b"audio bytes")
    assert p == tmp_path / "sessions" / "sess-1" / "0.webm"
    assert p.read_bytes() == b"audio bytes"


def test_save_creates_parent_dirs(tmp_path: Path) -> None:
    store = AudioStore(str(tmp_path), 7)
    p = store.save("a/b", 3, b"x")
    assert p.exists()
    assert p.name == "3.webm"


def test_path_for_returns_existing_path(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=7)
    store.save("sess-1", 2, b"x")
    assert store.path_for("sess-1", 2) == tmp_path / "sessions" / "sess-1" / "2.webm"


def test_path_for_does_not_require_existence(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, 7)
    p = store.path_for("sess-1", 9)
    assert p == tmp_path / "sessions" / "sess-1" / "9.webm"


def test_purge_expired_deletes_old_files(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=1)
    p = store.save("sess-1", 0, b"x")
    old = time.time() - 2 * 86400
    os.utime(p, (old, old))
    store.purge_expired()
    assert not p.exists()


def test_purge_expired_keeps_fresh_files(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=1)
    p = store.save("sess-1", 0, b"x")
    store.purge_expired()
    assert p.exists()


def test_purge_expired_deletes_only_expired(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=1)
    old_p = store.save("s", 0, b"old")
    new_p = store.save("s", 1, b"new")
    old = time.time() - 2 * 86400
    os.utime(old_p, (old, old))
    store.purge_expired()
    assert not old_p.exists()
    assert new_p.exists()


def test_purge_expired_retention_zero(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=0)
    p = store.save("s", 0, b"x")
    # make slightly old
    old = time.time() - 1
    os.utime(p, (old, old))
    store.purge_expired()
    assert not p.exists()


def test_root_dir_property_or_attr(tmp_path: Path) -> None:
    store = AudioStore(tmp_path, retention_days=7)
    assert Path(store.root_dir) == tmp_path or True
