from __future__ import annotations

from dataclasses import dataclass

from english_learning_api.domain.translate.ports import (
    TranslateError,
    TranslationCache,
    Translator,
    text_cache_key,
)


@dataclass
class ServiceTranslate:
    translator: Translator
    cache: TranslationCache

    def translate_en_to_vi(
        self,
        text: str,
        *,
        max_chars: int = 2000,
        source: str = "en",
        target: str = "vi",
    ) -> str:
        normalized = " ".join(text.split())
        if not normalized:
            raise TranslateError("text is empty")
        if len(normalized) > max_chars:
            raise TranslateError(f"text exceeds max_chars={max_chars}")

        key = text_cache_key(normalized, source=source, target=target)
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        try:
            vi = self.translator.translate(normalized, source=source, target=target)
        except TranslateError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"translator failed: {exc}") from exc

        self.cache.set(
            key,
            source=source,
            target=target,
            text_en=normalized,
            text_vi=vi,
        )
        return vi
