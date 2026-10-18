from __future__ import annotations

import httpx

_RETRYABLE_CONNECT = (httpx.ConnectError, httpx.ConnectTimeout)


class HttpLlm:
    """OpenAI-compatible POST /v1/chat/completions. One retry on connect errors or 5xx."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
            transport=transport,
        )
        self._model = model

    def complete(self, prompt: str, system: str | None = None) -> str:
        messages: list[dict[str, str]] = []
        if system is not None:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        response = self._post_with_retry({"model": self._model, "messages": messages})
        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("LLM returned invalid response") from exc
        if not isinstance(content, str):
            raise RuntimeError("LLM returned invalid response")
        return content

    def _post_with_retry(self, payload: dict[str, object]) -> httpx.Response:
        for attempt in range(2):
            last = attempt == 1
            try:
                response = self._client.post("/v1/chat/completions", json=payload)
            except httpx.TransportError as exc:
                if isinstance(exc, _RETRYABLE_CONNECT) and not last:
                    continue
                raise RuntimeError(f"LLM request failed: {exc}") from exc
            if response.status_code >= 500 and not last:
                continue
            if not response.is_success:
                raise RuntimeError(f"LLM HTTP {response.status_code}")
            return response
        raise AssertionError("unreachable")
