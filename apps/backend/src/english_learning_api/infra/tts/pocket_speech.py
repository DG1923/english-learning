from __future__ import annotations

import httpx


class PocketSpeech:
    """Client for the local Zipformer and Pocket demo service."""

    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def transcribe(self, audio: bytes) -> str:
        response = httpx.post(f"{self.url}/transcribe", content=audio, timeout=120)
        response.raise_for_status()
        return response.json()["text"]

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        response = httpx.post(f"{self.url}/tts", content=text.encode(), timeout=120)
        response.raise_for_status()
        return response.content
