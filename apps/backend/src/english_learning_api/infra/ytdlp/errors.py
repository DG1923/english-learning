from __future__ import annotations

from english_learning_api.domain.ytdlp.ports import (
    TranscriptProviderError,
    VideoUnavailableError,
)


class YtdlpApiError(Exception):
    """Base error for the ytdlp infra adapter."""


_TRANSIENT_ERROR_MARKERS = (
    "http error 429",
    "too many requests",
    "try again later",
    "rate-limited",
    "rate limit",
    "http error 5",
    "service unavailable",
    "bad gateway",
    "gateway timeout",
    "timed out",
    "timeout",
    "ssl",
    "certificate",
    "connection reset",
    "connection aborted",
    "connection refused",
    "name or service not known",
    "temporary failure in name resolution",
    "getaddrinfo failed",
    "network is unreachable",
    "incomplete data received",
    "not a bot",
    "captcha",
    "ip is likely being blocked",
    "failed to extract any player response",
)

_INACCESSIBLE_ERROR_MARKERS = (
    "this video is unavailable",
    "video unavailable",
    "this video has been removed",
    "this video is no longer available",
    "private video",
    "sign in if you've been granted access",
    "members-only content",
    "join this channel to get access",
    "sign in to confirm your age",
    "inappropriate for some users",
    "not available in your country",
    "geo-restricted",
    "copyright claim",
    "copyright grounds",
    "account associated with this video has been terminated",
    "this account has been terminated",
    "this channel has been terminated",
)


def classify_ytdlp_stderr(stderr: str) -> VideoUnavailableError | TranscriptProviderError:
    """Classify yt-dlp stderr into explicit video unavailability vs provider failure.

    Only explicit ``ERROR:`` lines are inspected for permanent video state so that
    ``WARNING:`` lines or generic stderr never falsely classify a transient
    provider issue as an inaccessible video.
    """
    summary = stderr.strip() or "yt-dlp failed to inspect video"
    error_lines = [
        line.strip().lower()
        for line in stderr.splitlines()
        if "error:" in line.lower()
    ]
    if not error_lines:
        return TranscriptProviderError(summary)

    joined_errors = "\n".join(error_lines)
    if any(marker in joined_errors for marker in _TRANSIENT_ERROR_MARKERS):
        return TranscriptProviderError(summary)
    if any(marker in joined_errors for marker in _INACCESSIBLE_ERROR_MARKERS):
        return VideoUnavailableError(summary)
    return TranscriptProviderError(summary)


__all__ = [
    "YtdlpApiError",
    "classify_ytdlp_stderr",
]
