from __future__ import annotations

import requests


class GtxTranslator:
    """Unofficial Google Translate web endpoint (client=gtx). MVP only — may 429."""

    def translate(self, text: str, *, source: str, target: str) -> str:
        url = "https://translate.googleapis.com/translate_a/single"
        params = {
            "client": "gtx",
            "sl": source,
            "tl": target,
            "dt": "t",
            "q": text,
        }
        headers = {"User-Agent": "Mozilla/5.0"}
        try:
            response = requests.get(url, params=params, headers=headers, timeout=20)
        except requests.RequestException as exc:
            raise RuntimeError(f"translator request failed: {exc}") from exc
        if response.status_code == 429:
            raise RuntimeError("translator rate limited (429); try again later")
        if not response.ok:
            raise RuntimeError(f"translator HTTP {response.status_code}")
        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("translator returned invalid JSON") from exc
        if not data or not data[0]:
            raise RuntimeError("translator returned empty result")
        parts = [part[0] for part in data[0] if part and part[0]]
        result = "".join(parts).strip()
        if not result:
            raise RuntimeError("translator returned empty result")
        return result


GtxTranslatorAdapter = GtxTranslator
