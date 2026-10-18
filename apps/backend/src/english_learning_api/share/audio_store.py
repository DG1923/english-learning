from __future__ import annotations

import time
from pathlib import Path


class AudioStore:
    def __init__(self, root_dir, retention_days=7) -> None:
        self.root_dir = Path(root_dir)
        if hasattr(retention_days, "total_seconds"):
            self.retention_days = retention_days.total_seconds() / 86400.0
        else:
            self.retention_days = retention_days

    def _path(self, session_id, turn_index) -> Path:
        return self.root_dir / "sessions" / str(session_id) / f"{turn_index}.webm"

    def save(self, session_id, turn_index, audio_bytes) -> Path:
        path = self._path(session_id, turn_index)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(audio_bytes))
        return path

    def path_for(self, session_id, turn_index) -> Path:
        return self._path(session_id, turn_index)

    def purge_expired(self) -> None:
        cutoff = time.time() - float(self.retention_days) * 86400.0
        sessions_root = self.root_dir / "sessions"
        if not sessions_root.exists():
            return None
        for path in sessions_root.rglob("*.webm"):
            try:
                if path.stat().st_mtime < cutoff:
                    path.unlink()
            except OSError:
                continue
        # best-effort cleanup of empty session dirs
        try:
            for d in sorted(sessions_root.iterdir(), reverse=True):
                if d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
        except OSError:
            pass
        return None
