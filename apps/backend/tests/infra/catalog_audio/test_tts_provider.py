from __future__ import annotations

import hashlib
import io
from pathlib import Path
import wave

import av
import numpy as np
import pytest

from english_learning_api.infra.catalog_audio import (
    CatalogAudioError,
    TtsCatalogAudioProvider,
)
from english_learning_api.infra.db.catalog_seed import CURATED_CATALOG_CARDS


def _encode_modulated_mp3(text: str, *, sample_rate: int = 16_000) -> bytes:
    """Create a real MP3 clip with non-stationary word-specific speech-like modulation."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    n_samples = int(sample_rate * (0.45 + 0.03 * len(text)))
    t = np.arange(n_samples, dtype=np.float32) / sample_rate
    # Modulate pitch, formant harmonics, and syllable envelope per character so
    # different words cannot collide into identical waveforms or flat tones.
    carrier = np.zeros(n_samples, dtype=np.float32)
    seg_len = max(1, n_samples // max(1, len(text)))
    for idx, ch in enumerate(text):
        start = idx * seg_len
        end = n_samples if idx == len(text) - 1 else min(n_samples, (idx + 1) * seg_len)
        seg_t = t[start:end]
        f0 = 140.0 + ((ord(ch) * 19 + digest[idx % len(digest)]) % 180)
        f1 = f0 * 2.3 + (ord(ch) % 7) * 35.0
        env = np.sin(np.linspace(0.05, np.pi - 0.05, end - start, dtype=np.float32))
        carrier[start:end] = env * (
            0.55 * np.sin(2.0 * np.pi * f0 * seg_t)
            + 0.30 * np.sin(2.0 * np.pi * f1 * seg_t)
        )

    pcm = np.clip(carrier * 12_000.0, -32767, 32767).astype(np.int16).reshape(1, -1)
    buf = io.BytesIO()
    with av.open(buf, mode="w", format="mp3") as container:
        stream = container.add_stream("mp3", rate=sample_rate)
        frame = av.AudioFrame.from_ndarray(pcm, format="s16", layout="mono")
        frame.sample_rate = sample_rate
        for packet in stream.encode(frame):
            container.mux(packet)
        for packet in stream.encode(None):
            container.mux(packet)
    return buf.getvalue()


class _FakeSpeechTts:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str | None]] = []

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        self.calls.append((text, voice))
        return _encode_modulated_mp3(text)


def _assert_non_stationary_speech_waveform(wav_bytes: bytes) -> None:
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        rate = wf.getframerate()
        assert rate == 16_000
        nframes = wf.getnframes()
        assert nframes >= int(rate * 0.2)
        samples = np.frombuffer(wf.readframes(nframes), dtype=np.int16).astype(np.float32)

    rms = float(np.sqrt(np.mean(samples**2)))
    assert rms > 100.0

    # Check dynamic amplitude modulation across 20ms windows (rules out constant sine/DC).
    win = rate // 50
    trimmed = samples[: (len(samples) // win) * win].reshape(-1, win)
    window_rms = np.sqrt(np.mean(trimmed**2, axis=1))
    assert float(np.std(window_rms)) > 25.0


def test_tts_provider_decodes_mp3_to_unique_wavs_for_all_24_cards(tmp_path: Path) -> None:
    tts = _FakeSpeechTts()
    provider = TtsCatalogAudioProvider(tts=tts, cache_dir=tmp_path)

    payloads: dict[str, bytes] = {}
    for card in CURATED_CATALOG_CARDS:
        asset = provider.get_audio(card)
        assert asset.word_id == card.word_id
        assert asset.mime_type == "audio/wav"
        assert asset.content[:4] == b"RIFF"
        assert asset.content[8:12] == b"WAVE"
        _assert_non_stationary_speech_waveform(asset.content)
        payloads[card.word_id] = asset.content

    # All 24 seeded cards must synthesize distinct headword audio (zero collisions).
    assert len(payloads) == 24
    assert len({hashlib.sha256(b).hexdigest() for b in payloads.values()}) == 24
    assert payloads["s04-b1-flexible"] != payloads["s04-b1-habitat"]
    assert payloads["s04-b1-habitat"] != payloads["s04-b1-rural"]
    assert payloads["s04-b1-flexible"] != payloads["s04-b1-rural"]
    assert [call[0] for call in tts.calls] == [card.word for card in CURATED_CATALOG_CARDS]

    # Memory and disk caches prevent re-synthesis on repeated requests.
    repeat = provider.get_audio(CURATED_CATALOG_CARDS[0])
    assert repeat.content == payloads[CURATED_CATALOG_CARDS[0].word_id]
    assert len(tts.calls) == 24

    cold_provider = TtsCatalogAudioProvider(tts=tts, cache_dir=tmp_path)
    from_disk = cold_provider.get_audio(CURATED_CATALOG_CARDS[0])
    assert from_disk.content == payloads[CURATED_CATALOG_CARDS[0].word_id]
    assert len(tts.calls) == 24


def test_tts_provider_rejects_empty_silent_or_corrupt_audio() -> None:
    class EmptyTts:
        def synthesize(self, text: str, voice: str | None = None) -> bytes:
            return b""

    class CorruptTts:
        def synthesize(self, text: str, voice: str | None = None) -> bytes:
            return b"not-valid-audio-stream"

    class SilentWavTts:
        def synthesize(self, text: str, voice: str | None = None) -> bytes:
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16_000)
                wf.writeframes(b"\x00\x00" * 4000)
            return buf.getvalue()

    card = CURATED_CATALOG_CARDS[0]
    with pytest.raises(CatalogAudioError, match="empty audio"):
        TtsCatalogAudioProvider(tts=EmptyTts()).get_audio(card)
    with pytest.raises(CatalogAudioError, match="decode"):
        TtsCatalogAudioProvider(tts=CorruptTts()).get_audio(card)
    with pytest.raises(CatalogAudioError, match="silent"):
        TtsCatalogAudioProvider(tts=SilentWavTts()).get_audio(card)
    with pytest.raises(CatalogAudioError, match="no TTS synthesizer"):
        TtsCatalogAudioProvider(tts=None).get_audio(card)
