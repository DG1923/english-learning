from __future__ import annotations

import httpx

_RETRYABLE_CONNECT = (httpx.ConnectError, httpx.ConnectTimeout)


class HttpTts:
    """OpenAI-compatible POST /v1/audio/speech. One retry on connect errors or 5xx.

    With ``fallback=True`` a failed synthesis sets ``last_failed`` so the caller can
    switch to the browser SpeechSynthesis fallback (C7). The error is always raised.
    ``last_failed`` is only maintained when ``fallback=True``; callers without fallback
    detect failure via the raised RuntimeError.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        model: str = "tts-1",
        default_voice: str = "alloy",
        response_format: str = "mp3",
        fallback: bool = False,
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )
        self._model = model
        self._default_voice = default_voice
        self._response_format = response_format
        self.fallback = fallback
        self.last_failed = False

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        payload = {
            "model": self._model,
            "input": text,
            "voice": voice or self._default_voice,
            "response_format": self._response_format,
        }
        response = self._post_with_retry(payload)
        if not response.content:
            self._mark_failed()
            raise RuntimeError("TTS returned empty audio")
        self.last_failed = False
        return response.content

    def _post_with_retry(self, payload: dict[str, object]) -> httpx.Response:
        for attempt in range(2):
            last = attempt == 1
            try:
                response = self._client.post("/v1/audio/speech", json=payload)
            except httpx.TransportError as exc:
                if isinstance(exc, _RETRYABLE_CONNECT) and not last:
                    continue
                self._mark_failed()
                raise RuntimeError(f"TTS request failed: {exc}") from exc
            if response.status_code >= 500 and not last:
                continue
            if not response.is_success:
                self._mark_failed()
                raise RuntimeError(f"TTS HTTP {response.status_code}")
            return response
        raise AssertionError("unreachable")

    def _mark_failed(self) -> None:
        if self.fallback:
            self.last_failed = True
