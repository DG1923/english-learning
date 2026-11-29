from __future__ import annotations

import asyncio
import io

from english_learning_api.domain.ai_ports import TextToSpeech


class EdgeTts(TextToSpeech):
    """Synthesize speech via the free Microsoft Edge TTS service (edge-tts).

    Implements ``TextToSpeech``. No API key required. Runs the async
    ``edge_tts.Communicate.stream()`` in a worker thread and collects audio bytes.
    """

    def __init__(self, voice: str = "en-US-AriaNeural", rate: str = "+0%") -> None:
        self._voice = voice
        self._rate = rate

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        target_voice = voice or self._voice
        try:
            loop = asyncio.new_event_loop()
            try:
                asyncio.set_event_loop(loop)
                import edge_tts

                comm = edge_tts.Communicate(text, voice=target_voice, rate=self._rate)
                audio = bytearray()
                for chunk in comm.stream_sync():
                    if isinstance(chunk, dict) and chunk.get("type") == "audio":
                        audio.extend(chunk.get("data", b""))
                return bytes(audio)
            finally:
                loop.close()
        except Exception:
            return b""
