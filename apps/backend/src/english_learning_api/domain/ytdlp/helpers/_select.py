from __future__ import annotations

from english_learning_api.domain.transcript import SubTrack


def select_en_track(tracks: list[SubTrack]) -> SubTrack | None:
    """Prefer non-auto en* then auto en-orig then any auto en*; else None."""
    en_tracks = [t for t in tracks if t.lang.lower().startswith("en")]
    if not en_tracks:
        return None
    manual = [t for t in en_tracks if not t.is_auto]
    if manual:
        return manual[0]
    for track in en_tracks:
        if track.lang.lower() == "en-orig":
            return track
    return en_tracks[0]


def select_vi_track(tracks: list[SubTrack]) -> SubTrack | None:
    """Prefer manual vi* then auto vi* (YouTube auto-translate)."""
    vi_tracks = [t for t in tracks if t.lang.lower().startswith("vi")]
    if not vi_tracks:
        return None
    manual = [t for t in vi_tracks if not t.is_auto]
    if manual:
        return manual[0]
    return vi_tracks[0]
