from __future__ import annotations

from english_learning_api.domain.translate.models import TranslateInput
from english_learning_api.domain.translate.models import TranslateOutput
from english_learning_api.domain.translate.ports import (
    TranslateError,
    TranslationCache,
    Translator,
    text_cache_key,
)
from english_learning_api.domain.translate.service import ServiceTranslate

__all__ = [
    "ServiceTranslate",
    "TranslateError",
    "TranslateInput",
    "TranslateOutput",
    "TranslationCache",
    "Translator",
    "text_cache_key",
    "translate_en_to_vi",
]


def translate_en_to_vi(
    text: str,
    *,
    cache: TranslationCache,
    translator: Translator,
    max_chars: int = 2000,
    source: str = "en",
    target: str = "vi",
) -> str:
    return ServiceTranslate(translator=translator, cache=cache).translate_en_to_vi(
        text, max_chars=max_chars, source=source, target=target
    )