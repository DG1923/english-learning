from __future__ import annotations

import hashlib
from typing import Protocol


class TranslateError(ValueError):
    """Invalid translate input."""


class Translator(Protocol):
    def translate(self, text: str, *, source: str, target: str) -> str: ...


class TranslationCache(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(
        self,
        key: str,
        *,
        source: str,
        target: str,
        text_en: str,
        text_vi: str,
    ) -> None: ...


def text_cache_key(text: str, *, source: str, target: str) -> str:
    normalized = " ".join(text.split())
    payload = f"{source}|{target}|{normalized}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
