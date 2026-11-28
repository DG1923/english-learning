from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import requests

from english_learning_api.domain.transcript import SubTrack
from english_learning_api.domain.youtube_id import YOUTUBE_ID_RE
from english_learning_api.domain.ytdlp.ports import (
    NoEnglishSubtitlesError,
    TranscriptProviderError,
)
from english_learning_api.infra.ytdlp.errors import classify_ytdlp_stderr

Runner = Callable[[Sequence[str]], subprocess.CompletedProcess[str]]


def youtube_watch_url(video_id: str) -> str:
    if not YOUTUBE_ID_RE.match(video_id):
        raise ValueError("invalid YouTube video_id")
    return f"https://www.youtube.com/watch?v={video_id}"


def default_runner(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(args),
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _yt_dlp_prefix() -> list[str]:
    return [sys.executable, "-m", "yt_dlp"]


def _json3_url_from_formats(formats: list | None) -> str | None:
    for item in formats or []:
        if item.get("ext") == "json3" and item.get("url"):
            return str(item["url"])
    return None


def list_subtitle_tracks(
    video_id: str,
    *,
    runner: Runner = default_runner,
) -> list[SubTrack]:
    url = youtube_watch_url(video_id)
    completed = runner([*_yt_dlp_prefix(), "-J", "--skip-download", url])
    if completed.returncode != 0:
        raise classify_ytdlp_stderr(completed.stderr)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise TranscriptProviderError("yt-dlp returned invalid metadata JSON") from exc
    if not isinstance(payload, dict):
        raise TranscriptProviderError("yt-dlp returned empty video metadata")
    tracks: list[SubTrack] = []
    for lang, formats in (payload.get("subtitles") or {}).items():
        tracks.append(
            SubTrack(
                lang=lang,
                is_auto=False,
                json3_url=_json3_url_from_formats(formats),
            )
        )
    for lang, formats in (payload.get("automatic_captions") or {}).items():
        tracks.append(
            SubTrack(
                lang=lang,
                is_auto=True,
                json3_url=_json3_url_from_formats(formats),
            )
        )
    return tracks


def fetch_json3_url(url: str, *, retries: int = 3) -> str | None:
    """GET timedtext json3 URL from yt-dlp -J metadata (avoids a second yt-dlp extract)."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }
    delay = 0.8
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=30)
        except requests.RequestException:
            if attempt + 1 >= retries:
                return None
            time.sleep(delay)
            delay *= 2
            continue
        if response.status_code == 429:
            if attempt + 1 >= retries:
                return None
            time.sleep(delay)
            delay *= 2
            continue
        if not response.ok:
            return None
        text = response.text
        return text if text.strip() else None
    return None


def _download_subtitle_file(
    video_id: str,
    langs: str | list[str],
    *,
    is_auto: bool,
    sub_format: str,
    runner: Runner,
) -> Path | None:
    """Download one or more subtitle langs into a temp dir; return dir path if any files."""
    url = youtube_watch_url(video_id)
    tmp = tempfile.mkdtemp(prefix="el-subs-")
    out_tmpl = str(Path(tmp) / "sub")
    lang_arg = langs if isinstance(langs, str) else ",".join(langs)
    args = [
        *_yt_dlp_prefix(),
        "--skip-download",
        "--write-auto-sub" if is_auto else "--write-subs",
        "--sub-langs",
        lang_arg,
        "--sub-format",
        sub_format,
        "-o",
        out_tmpl,
        url,
    ]
    completed = runner(args)
    files = [
        f
        for f in sorted(Path(tmp).glob("*.*"))
        if f.suffix.lower() in {".json3", ".vtt", ".srv3"}
    ]
    if not files:
        try:
            Path(tmp).rmdir()
        except OSError:
            pass
        if completed.returncode != 0:
            raise classify_ytdlp_stderr(completed.stderr)
        return None
    return Path(tmp)


def _cleanup_tmp(tmp: Path) -> None:
    try:
        for child in tmp.iterdir():
            child.unlink(missing_ok=True)
        tmp.rmdir()
    except OSError:
        pass


def _lang_from_subtitle_filename(path: Path) -> str:
    # yt-dlp: sub.<lang>.json3  e.g. sub.en-orig.json3, sub.vi.json3
    name = path.name
    if name.startswith("sub.") and path.suffix:
        mid = name[len("sub.") : -len(path.suffix)]
        return mid
    return path.stem


def download_subtitle_json3(
    video_id: str,
    lang: str,
    *,
    is_auto: bool,
    runner: Runner = default_runner,
    json3_url: str | None = None,
) -> str | None:
    if json3_url:
        content = fetch_json3_url(json3_url)
        if content:
            return content
    mapping = download_subtitle_json3_many(
        video_id, [lang], is_auto=is_auto, runner=runner
    )
    return mapping.get(lang)


def download_subtitle_json3_many(
    video_id: str,
    langs: list[str],
    *,
    is_auto: bool,
    runner: Runner = default_runner,
    url_by_lang: dict[str, str] | None = None,
) -> dict[str, str]:
    """Prefer timedtext URLs from -J; fall back to one yt-dlp write for missing langs."""
    if not langs:
        return {}
    by_request: dict[str, str] = {}
    missing: list[str] = []
    for lang in langs:
        url = (url_by_lang or {}).get(lang)
        if url:
            content = fetch_json3_url(url)
            if content:
                by_request[lang] = content
                continue
        missing.append(lang)
    if not missing:
        return by_request

    tmp = _download_subtitle_file(
        video_id, missing, is_auto=is_auto, sub_format="json3", runner=runner
    )
    if tmp is None:
        return by_request
    try:
        result: dict[str, str] = {}
        for path in tmp.glob("*.json3"):
            lang = _lang_from_subtitle_filename(path)
            result[lang] = path.read_text(encoding="utf-8", errors="replace")
        for wanted in missing:
            if wanted in result:
                by_request[wanted] = result[wanted]
                continue
            for got, text in result.items():
                if got.lower() == wanted.lower() or got.lower().startswith(
                    wanted.lower()
                ):
                    by_request[wanted] = text
                    break
        return by_request
    finally:
        _cleanup_tmp(tmp)


def download_subtitle_vtt(
    video_id: str,
    lang: str,
    *,
    is_auto: bool,
    runner: Runner = default_runner,
) -> str:
    tmp = _download_subtitle_file(
        video_id, lang, is_auto=is_auto, sub_format="vtt/best", runner=runner
    )
    if tmp is None:
        raise NoEnglishSubtitlesError(f"no {lang} subtitle file written for video_id={video_id}")
    try:
        files = list(tmp.glob("*.vtt")) or list(tmp.glob("*.*"))
        if not files:
            raise NoEnglishSubtitlesError(f"no {lang} subtitle file written for video_id={video_id}")
        path = files[0]
        text = path.read_text(encoding="utf-8", errors="replace")
        if "-->" not in text:
            raise NoEnglishSubtitlesError(f"no usable VTT written for lang={lang}")
        return text
    finally:
        _cleanup_tmp(tmp)


@dataclass
class YtdlpCaptionFetcher:
    runner: Runner = default_runner

    def list_subtitle_tracks(self, video_id: str) -> list[SubTrack]:
        return list_subtitle_tracks(video_id, runner=self.runner)

    def download_subtitle_json3(
        self,
        video_id: str,
        lang: str,
        *,
        is_auto: bool,
        json3_url: str | None = None,
    ) -> str | None:
        return download_subtitle_json3(
            video_id,
            lang,
            is_auto=is_auto,
            runner=self.runner,
            json3_url=json3_url,
        )

    def download_subtitle_json3_many(
        self,
        video_id: str,
        langs: list[str],
        *,
        is_auto: bool,
        url_by_lang: dict[str, str],
    ) -> dict[str, str]:
        return download_subtitle_json3_many(
            video_id,
            langs,
            is_auto=is_auto,
            runner=self.runner,
            url_by_lang=url_by_lang,
        )

    def download_subtitle_vtt(
        self, video_id: str, lang: str, *, is_auto: bool
    ) -> str:
        return download_subtitle_vtt(
            video_id, lang, is_auto=is_auto, runner=self.runner
        )


__all__ = [
    "Runner",
    "youtube_watch_url",
    "default_runner",
    "list_subtitle_tracks",
    "fetch_json3_url",
    "download_subtitle_json3",
    "download_subtitle_json3_many",
    "download_subtitle_vtt",
    "YtdlpCaptionFetcher",
]
