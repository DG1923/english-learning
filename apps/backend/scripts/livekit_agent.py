"""LiveKit tutor using the operator-configured LLM, server STT and Pocket TTS."""
from __future__ import annotations

import io
import json
import os
import sys
import wave
import asyncio
from pathlib import Path

import httpx
from livekit import agents, rtc
from livekit.agents import tts
from livekit.agents.voice.room_io import RoomOptions
from livekit.plugins import openai, silero


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from english_learning_api.domain.voice.audio_pipeline import (
    ALLOWED_VOICE_MODELS,
    TUTOR_MODEL_ID,
    TUTOR_SYSTEM_PROMPT,
    build_pipeline_options,
    realtime_voice_ready,
)
from english_learning_api.shared.settings.load import load_settings

_settings = load_settings()
for _key, _value in {
    "LIVEKIT_URL": _settings.livekit.url,
    "LIVEKIT_API_KEY": _settings.livekit.api_key,
    "LIVEKIT_API_SECRET": _settings.livekit.api_secret,
}.items():
    if _value:
        os.environ.setdefault(_key, _value)

TTS_URL = (os.getenv("VOICE_SPEECH_URL") or "http://127.0.0.1:18766").rstrip("/")
LLM_URL = (os.getenv("LLM_API_URL") or _settings.llm.url).rstrip("/")
LIVEKIT_MODEL = os.getenv("LLM_API_MODEL") or _settings.llm.model or TUTOR_MODEL_ID
LLM_KEY = os.getenv("LLM_API_KEY") or _settings.llm.key
# Legacy WebSocket model contract.
MODELS = set(ALLOWED_VOICE_MODELS)
PROMPT = TUTOR_SYSTEM_PROMPT
# STT endpoint for the server audio path (OpenAI-compatible /v1 audio API).
# Empty = Slice 2 open: agent runs, but realtime_voice_ready is False and the
# browser text fallback stays the only input (labelled degraded, never claimed
# as full duplex). Never synthesize transcripts to fake readiness.
STT_URL = os.getenv("VOICE_STT_URL", "").rstrip("/")
STT_MODEL = os.getenv("VOICE_STT_MODEL", "whisper-1")


async def on_session_end(ctx: agents.JobContext) -> None:
    # Server-to-server callback: explicit server-only credential from the
    # environment. Disabled by the API when absent. No owner capability is
    # placed in LiveKit room metadata or any browser-visible data.
    credential = os.getenv("VOICE_INTERNAL_TOKEN", "")
    if not credential:
        print(f"VOICE_SESSION_END_NOTIFY_SKIPPED room={ctx.room.name}: no credential", flush=True)
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(
                f"{os.getenv('VOICE_API_URL', 'http://127.0.0.1:8000').rstrip('/')}/voice/sessions/{ctx.room.name}/end-agent",
                headers={"X-Voice-Internal-Token": credential},
            )
            response.raise_for_status()
    except Exception as exc:
        print(f"VOICE_SESSION_END_NOTIFY_FAILED room={ctx.room.name}: {exc}", flush=True)


class PocketTTS(tts.TTS):
    def __init__(self) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False), sample_rate=24000, num_channels=1
        )

    def synthesize(self, text, *, conn_options=agents.DEFAULT_API_CONNECT_OPTIONS):
        return _PocketChunkedStream(tts=self, input_text=text, conn_options=conn_options)


class _PocketChunkedStream(tts.ChunkedStream):
    async def _run(self, emitter: tts.AudioEmitter) -> None:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{TTS_URL}/tts", content=self.input_text.encode())
            response.raise_for_status()
        with wave.open(io.BytesIO(response.content), "rb") as wav:
            pcm = wav.readframes(wav.getnframes())
            sample_rate, channels = wav.getframerate(), wav.getnchannels()
            emitter.initialize(
                request_id="pocket-local", sample_rate=sample_rate,
                num_channels=channels, mime_type="audio/pcm",
            )
        print(f"VOICE_TTS sample_rate={sample_rate} channels={channels} bytes={len(pcm)}", flush=True)
        emitter.push(pcm)
        emitter.end_input()


def make_llm():
    if not LLM_URL and LIVEKIT_MODEL != TUTOR_MODEL_ID:
        raise ValueError("LLM_API_URL is required for the configured LiveKit tutor model")
    gemma = "gemma-4" in LIVEKIT_MODEL.lower()
    return openai.LLM(
        model=LIVEKIT_MODEL,
        base_url=LLM_URL or "http://127.0.0.1:11435/v1",
        api_key=LLM_KEY or "not-needed",
        max_completion_tokens=64 if gemma else 96,
        temperature=0.2 if gemma else 0.3,
        extra_body={"reasoning_effort": "none", "reasoning_budget": 0} if gemma else {},
    )


def build_stt():
    """STT for the server audio path, or None when unconfigured (Slice 2).

    Returns None instead of a fake transcriber: with audio_input on and no
    STT, the pipeline honestly reports not-ready (see build_pipeline_options).
    """
    if not STT_URL:
        print("VOICE_STT unconfigured: server audio runs VAD-only (Slice 2 open)", flush=True)
        return None
    return openai.STT(model=STT_MODEL, base_url=STT_URL, api_key=os.getenv("VOICE_STT_KEY") or "not-needed")


class VoiceTutor(agents.Agent):
    def __init__(self) -> None:
        self.model = LIVEKIT_MODEL
        super().__init__(
            instructions=PROMPT,
            llm=make_llm(),
            tts=PocketTTS(),
        )


server = agents.AgentServer()


@server.rtc_session(agent_name="english-voice-tutor", on_session_end=on_session_end)
async def voice_tutor(ctx: agents.JobContext) -> None:
    await ctx.connect()
    tutor = VoiceTutor()

    @ctx.room.on("data_received")
    def on_data(packet: rtc.DataPacket) -> None:
        if packet.participant is None or packet.participant.identity == ctx.room.local_participant.identity:
            return
        try:
            message = json.loads(bytes(packet.data).decode())
        except (ValueError, UnicodeDecodeError):
            return
        print(f"VOICE_DATA_RECEIVED type={message.get('type')!r}", flush=True)
        if message.get("type") != "model_select":
            return
        # No runtime model switching (product decision 2026-11-07): the fixed
        # model is acked, anything else is rejected server-side, never applied.
        selected = message.get("model")
        status = "model_confirmed" if selected == tutor.model else "model_rejected"
        print(f"VOICE_MODEL {status} requested={selected!r} fixed={tutor.model!r}", flush=True)
        asyncio.create_task(ctx.room.local_participant.publish_data(
            json.dumps({"type": status, "model": tutor.model}), reliable=True
        ))

    pipeline = build_pipeline_options(stt_configured=bool(STT_URL))
    print(
        f"VOICE_PIPELINE audio_input={pipeline.audio_input} vad={pipeline.vad} "
        f"stt={pipeline.stt} realtime_voice_ready={realtime_voice_ready(pipeline)}",
        flush=True,
    )
    session = agents.AgentSession(
        stt=build_stt(), vad=silero.VAD.load(), llm=tutor.llm, tts=tutor.tts,
        turn_handling={"turn_detection": "vad", "interruption": {"mode": "vad", "enabled": True}},
    )
    await session.start(room=ctx.room, agent=tutor, room_options=RoomOptions(audio_input=True))
    await session.generate_reply(instructions="Welcome the learner and ask which London travel situation they want to practice first.")


if __name__ == "__main__":
    agents.cli.run_app(server)
