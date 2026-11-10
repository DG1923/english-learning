"""Voice tutor: browser mic → LiveKit audio → server VAD/STT → Qwen → TTS.

Single fixed model (product decision 2026-11-07): Qwen 2.5 0.5B via llama.cpp.
No LFM, no runtime model switching. Tutor prompt is owned by
``domain.voice.audio_pipeline`` (BASE-04: no drift between routes).
"""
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
from livekit.plugins import openai


for _dotenv in (Path(__file__).resolve().parents[3] / ".env", Path(__file__).resolve().parents[1] / ".env"):
    if _dotenv.is_file():
        for _line in _dotenv.read_text(encoding="utf-8").splitlines():
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _value = _line.split("=", 1)
                os.environ.setdefault(_key.strip(), _value.strip().strip('"').strip("'"))

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from english_learning_api.domain.voice.audio_pipeline import (
    ALLOWED_VOICE_MODELS,
    TUTOR_MODEL_ID,
    TUTOR_SYSTEM_PROMPT,
)
from english_learning_api.domain.voice.explicit_interrupt import (
    INTERRUPT_TOPIC, INTERRUPT_ACK_TOPIC,
    ExplicitInterruptGate, InterruptDecision,
)
from english_learning_api.domain.voice.livekit_turn_gate import (
    ACK_TOPIC, TURN_TOPIC, LiveKitTurnGate, TurnDecision,
    trusted_owner_from_job,
)
from english_learning_api.shared.settings.load import load_settings

_settings = load_settings()
for _key, _value in {
    "LIVEKIT_URL": _settings.livekit.url,
    "LIVEKIT_API_KEY": _settings.livekit.api_key,
    "LIVEKIT_API_SECRET": _settings.livekit.api_secret,
    "LLM_API_URL": _settings.llm.url,
    "LLM_API_MODEL": _settings.llm.model,
    "LLM_API_KEY": _settings.llm.key,
}.items():
    if _value:
        os.environ.setdefault(_key, _value)

TTS_URL = os.getenv("VOICE_SPEECH_URL", "http://127.0.0.1:18766").rstrip("/")
LLM_URL = os.getenv("LLM_API_URL", "http://127.0.0.1:11435/v1").rstrip("/")
# Single fixed model: contract owns the allowlist (no LFM, no switching).
MODELS = set(ALLOWED_VOICE_MODELS)
PROMPT = TUTOR_SYSTEM_PROMPT


async def on_session_end(ctx: agents.JobContext) -> None:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(
                f"{os.getenv('VOICE_API_URL', 'http://127.0.0.1:8000').rstrip('/')}/voice/sessions/{ctx.room.name}/end"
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


def make_llm(model: str = TUTOR_MODEL_ID):
    if model != TUTOR_MODEL_ID:
        raise ValueError(f"unsupported voice model: {model!r} (fixed: {TUTOR_MODEL_ID})")
    return openai.LLM(
        model=model,
        base_url=LLM_URL,
        api_key=os.getenv("LLM_API_KEY") or "llama.cpp",
        max_completion_tokens=96,
        temperature=0.3,
    )




class VoiceTutor(agents.Agent):
    def __init__(self) -> None:
        self.model = TUTOR_MODEL_ID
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

    # Fail closed when signed dispatch metadata is missing or does not match
    # this LiveKit room. The legacy dev token issuer remains disabled by default.
    owner_identity = trusted_owner_from_job(ctx.job.metadata, ctx.room.name)
    gate = (
        LiveKitTurnGate(session_id=ctx.room.name, owner_identity=owner_identity)
        if owner_identity else None
    )
    if gate is None:
        print("VOICE_TURN_INGRESS_DISABLED missing trusted room owner", flush=True)
    interrupt_gate = (
        ExplicitInterruptGate(session_id=ctx.room.name, owner_identity=owner_identity)
        if owner_identity else None
    )
    # This is a local SpeechHandle reference, not a physical audio observer.
    speech_state: dict[str, object | None] = {"handle": None}
    session_started = False

    async def publish_to_owner(identity: str, event: dict) -> None:
        await ctx.room.local_participant.publish_data(
            json.dumps(event),
            reliable=True, topic=ACK_TOPIC,
            destination_identities=[identity],
        )

    async def process_accepted(decision: TurnDecision, identity: str) -> None:
        if gate is None:
            return
        try:
            # Client data transport receipt is NOT an application acceptance:
            # only this explicit ACK permits the generation step to start.
            await publish_to_owner(identity, decision.ack())
        except Exception:
            gate.rollback_before_ack(decision)
            print("VOICE_TURN_ACK_DELIVERY_FAILED", flush=True)
            return
        if not gate.mark_ack_published(decision):
            return

        status = "turn_complete"
        handle = None
        try:
            handle = session.generate_reply(user_input=decision.text)
            speech_state["handle"] = handle
            await handle
            if handle.exception() is not None:
                status = "turn_failed"
        except Exception:
            status = "turn_failed"
        finally:
            if speech_state["handle"] is handle:
                speech_state["handle"] = None
        # A manual interrupt fences this pending turn. A late agent result,
        # including old transcript/PCM completion, must not be committed.
        if not gate.complete(
            stt_epoch=decision.stt_epoch,
            turn_id=decision.turn_id,
            response_epoch=decision.response_epoch,
        ):
            return
        try:
            await publish_to_owner(identity, {
                "type": status,
                "session_id": ctx.room.name,
                "turn_id": decision.turn_id,
                "stt_epoch": decision.stt_epoch,
                "response_epoch": decision.response_epoch,
            })
        except Exception:
            print("VOICE_TURN_RESULT_DELIVERY_FAILED", flush=True)

    async def process_explicit_interrupt(decision: InterruptDecision, identity: str) -> None:
        if interrupt_gate is None:
            return
        status = "no_active_speech"
        try:
            handle = speech_state["handle"]
            # Audio could still be playout-queued after this call; the SDK
            # Future confirms cancellation processing, not physical silence.
            if handle is not None and not handle.done():
                await session.interrupt(force=True)
                if gate is not None:
                    gate.cancel_current()
                status = "processed"
        except Exception:
            status = "failed"
        result = interrupt_gate.complete(decision.interrupt_id, outcome=status)
        try:
            await ctx.room.local_participant.publish_data(
                json.dumps(result.ack()),
                reliable=True, topic=INTERRUPT_ACK_TOPIC,
                destination_identities=[identity],
            )
        except Exception:
            print("VOICE_EXPLICIT_INTERRUPT_ACK_FAILED", flush=True)

    @ctx.room.on("data_received")
    def on_data(packet: rtc.DataPacket) -> None:
        if (packet.participant is None or
                packet.participant.identity == ctx.room.local_participant.identity):
            return
        identity = packet.participant.identity
        if packet.topic == INTERRUPT_TOPIC:
            if not session_started or interrupt_gate is None:
                return
            decision = interrupt_gate.admit(
                bytes(packet.data), sender_identity=identity,
            )
            if decision.status == "rejected_owner":
                return
            if decision.accepted:
                asyncio.create_task(process_explicit_interrupt(decision, identity))
            else:
                asyncio.create_task(ctx.room.local_participant.publish_data(
                    json.dumps(decision.ack()),
                    reliable=True, topic=INTERRUPT_ACK_TOPIC,
                    destination_identities=[identity],
                ))
            return
        if packet.topic == TURN_TOPIC:
            if not session_started or gate is None:
                return
            decision = gate.admit(bytes(packet.data), sender_identity=identity)
            if decision.status == "rejected_owner":
                return  # don't disclose room state to an unexpected participant
            if decision.accepted:
                asyncio.create_task(process_accepted(decision, identity))
            else:
                asyncio.create_task(publish_to_owner(identity, decision.ack()))
            return
        if packet.topic:
            return
        try:
            message = json.loads(bytes(packet.data).decode())
        except (ValueError, UnicodeDecodeError):
            return
        if not isinstance(message, dict) or message.get("type") != "model_select":
            return
        if owner_identity is None or identity != owner_identity:
            return
        selected = message.get("model")
        status = "model_confirmed" if selected == tutor.model else "model_rejected"
        asyncio.create_task(ctx.room.local_participant.publish_data(
            json.dumps({"type": status, "model": tutor.model}),
            reliable=True, destination_identities=[identity],
        ))

    print(
        "VOICE_PIPELINE browser_chrome_stt_turns_only; "
        "agent_audio_input=False; lk.chat_auto_input=False; "
        "physical_barge_in=NOT_VERIFIED",
        flush=True,
    )
    # Chrome Web Speech is the ONLY learner final authority in this slice.
    # The app-level reliable data protocol below is the sole input path;
    # built-in lk.chat and server audio transcription must not also trigger LLM.
    # Physical barge-in/echo and a separate acoustic observer remain OPEN.
    session = agents.AgentSession(
        stt=None, vad=None, llm=tutor.llm, tts=tutor.tts,
        allow_interruptions=True,
    )
    await session.start(
        room=ctx.room, agent=tutor,
        room_options=RoomOptions(audio_input=False, text_input=False),
    )
    session_started = True
    speech_state["handle"] = session.generate_reply(
        instructions="Welcome the learner and ask which London travel situation they want to practice first."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)
