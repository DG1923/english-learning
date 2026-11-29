from __future__ import annotations

from array import array
import hashlib
import io
import math
import os
from pathlib import Path
import threading
from typing import Protocol
import wave

import av

from english_learning_api.domain.vocabulary_catalog import (
    CatalogAudioAsset,
    CatalogCard,
)
from english_learning_api.infra.catalog_audio.errors import CatalogAudioError

_DEFAULT_SAMPLE_RATE = 16_000
_MIN_RMS_INT16 = 32.0


class CatalogTtsSynthesizer(Protocol):
    """Minimal speech synthesis interface injected by the composition root."""

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        """Return encoded speech audio bytes for ``text``."""
        ...


def _validate_pcm_signal(pcm: bytes, sample_rate: int) -> None:
    if len(pcm) < 2 or (len(pcm) % 2) != 0:
        raise CatalogAudioError("decoded audio PCM buffer is empty or misaligned")
    samples = array("h")
    samples.frombytes(pcm)
    if len(samples) < max(1, sample_rate // 20):
        raise CatalogAudioError("decoded speech audio is shorter than 50ms")
    mean_sq = sum(s * s for s in samples) / len(samples)
    if math.sqrt(mean_sq) < _MIN_RMS_INT16:
        raise CatalogAudioError("decoded speech audio is silent")


def _validate_wav_bytes(wav_bytes: bytes) -> bytes:
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            sample_rate = wf.getframerate()
            nframes = wf.getnframes()
            pcm = wf.readframes(nframes)
    except wave.Error as exc:
        raise CatalogAudioError(f"invalid WAV payload: {exc}") from exc
    if channels < 1 or sampwidth != 2 or sample_rate <= 0 or nframes <= 0:
        raise CatalogAudioError("WAV payload must be non-empty 16-bit PCM")
    _validate_pcm_signal(pcm, sample_rate)
    return wav_bytes


def _decode_audio_to_wav(raw_bytes: bytes, *, sample_rate: int) -> bytes:
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        return _validate_wav_bytes(raw_bytes)

    container = None
    try:
        container = av.open(io.BytesIO(raw_bytes))
        audio_streams = [s for s in container.streams if s.type == "audio"]
        if not audio_streams:
            raise CatalogAudioError("synthesized audio contains no audio stream")
        resampler = av.audio.resampler.AudioResampler(
            format="s16",
            layout="mono",
            rate=sample_rate,
        )
        pcm = bytearray()
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                pcm.extend(resampled.to_ndarray().tobytes())
        for resampled in resampler.resample(None):
            pcm.extend(resampled.to_ndarray().tobytes())
    except CatalogAudioError:
        raise
    except Exception as exc:
        raise CatalogAudioError(f"failed to decode speech audio: {exc}") from exc
    finally:
        if container is not None:
            container.close()

    pcm_bytes = bytes(pcm)
    _validate_pcm_signal(pcm_bytes, sample_rate)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


class TtsCatalogAudioProvider:
    """Pronunciation audio provider backed by the configured speech synthesizer.

    Synthesizes the card's English headword via an injected ``CatalogTtsSynthesizer``
    (e.g. ``EdgeTts`` or ``HttpTts``), decodes the audio to mono 16-bit PCM WAV,
    and caches the resulting WAV in memory and optionally in a local directory.

    Attributes:
        tts: Injected speech synthesizer matching ``CatalogTtsSynthesizer``.
        cache_dir: Optional per-worktree directory for cached WAV files.
        voice: Optional explicit voice override passed to ``tts.synthesize``.
        sample_rate: Target PCM sample rate in Hz.
    """

    def __init__(
        self,
        tts: CatalogTtsSynthesizer | None,
        *,
        cache_dir: Path | str | None = None,
        voice: str | None = None,
        sample_rate: int = _DEFAULT_SAMPLE_RATE,
    ) -> None:
        self._tts = tts
        self._cache_dir = Path(cache_dir) if cache_dir else None
        self._voice = voice.strip() if voice and voice.strip() else None
        self._sample_rate = sample_rate
        self._memory_cache: dict[tuple[str, str, str], bytes] = {}
        self._lock = threading.Lock()

    def _cache_key(self, card: CatalogCard) -> tuple[str, str, str]:
        return (card.word_id, card.word, self._voice or "")

    def _disk_cache_path(self, card: CatalogCard) -> Path | None:
        if self._cache_dir is None:
            return None
        digest = hashlib.sha256(
            f"{card.word}\x00{self._voice or ''}\x00{self._sample_rate}".encode("utf-8")
        ).hexdigest()[:12]
        return self._cache_dir / f"{card.word_id}-{digest}.wav"

    def _read_disk_cache(self, path: Path | None) -> bytes | None:
        if path is None or not path.is_file():
            return None
        try:
            cached = path.read_bytes()
            return _validate_wav_bytes(cached)
        except (OSError, CatalogAudioError):
            return None

    def _write_disk_cache(self, path: Path | None, wav_bytes: bytes) -> None:
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = path.with_name(
                f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
            )
            tmp_path.write_bytes(wav_bytes)
            os.replace(tmp_path, path)
        except OSError:
            # Disk cache write failure should not discard valid synthesized audio.
            pass

    def _synthesize_raw(self, word: str) -> bytes:
        if self._tts is None:
            raise CatalogAudioError("no TTS synthesizer configured for catalog audio")
        last_error: Exception | None = None
        for _ in range(2):
            try:
                raw = (
                    self._tts.synthesize(word, voice=self._voice)
                    if self._voice is not None
                    else self._tts.synthesize(word)
                )
            except Exception as exc:
                last_error = exc
                raw = b""
            if raw:
                return raw
        if last_error is not None:
            raise CatalogAudioError(
                f"TTS synthesis failed for {word!r}: {last_error}"
            ) from last_error
        raise CatalogAudioError(f"TTS returned empty audio for {word!r}")

    def get_audio(self, card: CatalogCard) -> CatalogAudioAsset:
        """Return intelligible ``audio/wav`` pronunciation bytes for ``card``."""
        mem_key = self._cache_key(card)
        with self._lock:
            cached = self._memory_cache.get(mem_key)
        if cached is not None:
            return CatalogAudioAsset(
                word_id=card.word_id,
                mime_type="audio/wav",
                content=cached,
            )

        disk_path = self._disk_cache_path(card)
        with self._lock:
            cached = self._memory_cache.get(mem_key)
            if cached is not None:
                return CatalogAudioAsset(
                    word_id=card.word_id,
                    mime_type="audio/wav",
                    content=cached,
                )
            disk_cached = self._read_disk_cache(disk_path)
            if disk_cached is not None:
                self._memory_cache[mem_key] = disk_cached
                return CatalogAudioAsset(
                    word_id=card.word_id,
                    mime_type="audio/wav",
                    content=disk_cached,
                )

            raw_audio = self._synthesize_raw(card.word)
            wav_bytes = _decode_audio_to_wav(raw_audio, sample_rate=self._sample_rate)
            self._write_disk_cache(disk_path, wav_bytes)
            self._memory_cache[mem_key] = wav_bytes

        return CatalogAudioAsset(
            word_id=card.word_id,
            mime_type="audio/wav",
            content=wav_bytes,
        )
