from __future__ import annotations

import hashlib
import io
import math
import struct
import wave
from functools import lru_cache

from english_learning_api.domain.vocabulary_catalog import (
    CatalogAudioAsset,
    CatalogCard,
)
from english_learning_api.infra.catalog_audio.errors import CatalogAudioError

_SAMPLE_RATE = 16_000
_DURATION_MS = 360


@lru_cache(maxsize=128)
def _synthesize_wav_bytes(word_id: str, word: str, duration_ms: int) -> bytes:
    """Build deterministic RIFF/WAVE PCM bytes unique to ``word_id`` and ``word``."""
    digest = hashlib.sha256(f"{word_id}:{word}".encode("utf-8")).digest()
    base_freq = 330.0 + (digest[0] % 16) * 18.0
    second_freq = base_freq * (1.25 if (digest[1] % 2 == 0) else 1.5)
    total_frames = max(1, (_SAMPLE_RATE * duration_ms) // 1000)
    midpoint = total_frames // 2
    fade_frames = max(1, min(240, total_frames // 10))

    pcm = bytearray()
    for i in range(total_frames):
        freq = base_freq if i < midpoint else second_freq
        env = 1.0
        if i < fade_frames:
            env = i / fade_frames
        elif i >= total_frames - fade_frames:
            env = (total_frames - 1 - i) / fade_frames
        # Smooth two-syllable chime envelope for pleasant playback.
        syllable_gap = abs(i - midpoint)
        if syllable_gap < fade_frames // 2:
            env *= max(0.15, syllable_gap / (fade_frames // 2))
        sample = int(8_000 * env * math.sin(2.0 * math.pi * freq * (i / _SAMPLE_RATE)))
        pcm.extend(struct.pack("<h", max(-32767, min(32767, sample))))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(_SAMPLE_RATE)
        wav_file.writeframes(bytes(pcm))
    return buf.getvalue()


class DeterministicWavAudioProvider:
    """Offline-safe local WAV audio provider implementing ``CatalogAudioProvider``."""

    def get_audio(self, card: CatalogCard) -> CatalogAudioAsset:
        """Return deterministic ``audio/wav`` bytes for ``card``."""
        try:
            content = _synthesize_wav_bytes(
                card.word_id,
                card.word,
                card.audio.duration_ms or _DURATION_MS,
            )
        except Exception as exc:  # pragma: no cover - defensive
            raise CatalogAudioError(
                f"failed to synthesize curated audio for {card.word_id}: {exc}"
            ) from exc
        return CatalogAudioAsset(
            word_id=card.word_id,
            mime_type=card.audio.mime_type,
            content=content,
        )
