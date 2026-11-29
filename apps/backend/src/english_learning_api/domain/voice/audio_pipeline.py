from __future__ import annotations

from dataclasses import dataclass, field

# Single fixed tutor model (product decision 2026-11-07): Qwen 2.5 0.5B served
# via llama.cpp (OpenAI-compatible /v1). No LFM, no runtime model switching.
TUTOR_MODEL_ID = "qwen2.5:0.5b"
TUTOR_RUNTIME = "llama.cpp"
ALLOWED_VOICE_MODELS: frozenset[str] = frozenset({TUTOR_MODEL_ID})

# Version pins: any pipeline/prompt change must bump and re-freeze the QA run.
AUDIO_PIPELINE_VERSION = 1
TUTOR_POLICY_VERSION = 1

# Shared tutor policy (BASE-04): the LiveKit agent and the WS fallback must
# import from here, never duplicate literals.
TUTOR_SYSTEM_PROMPT = """You are an English teacher leading a spoken lesson about travel in London.
Teach practical English for visiting London. Keep every turn connected to this lesson;
do not drift into generic small talk or ask where the learner is from.
Reply in natural, simple spoken English, usually one or two short sentences.
First respond to what the learner meant. If they made a clear English mistake, give
one brief natural correction, then continue the lesson with one relevant question.
If the words do not make sense, do not repeat or guess them; politely ask the learner
to say that again. Never say you are a computer program or talk about being an AI.
Use normal sentence case. Do not claim to detect pronunciation errors from text alone."""


@dataclass(frozen=True)
class AudioPipelineOptions:
    """Server audio-path contract (Slice 1).

    `audio_input` + Silero VAD are always on. `stt` is "openai-compatible"
    only when an STT endpoint is configured (Slice 2 owns the selection);
    otherwise it is "unconfigured" and realtime voice is honestly NOT ready —
    the text fallback stays available but labelled degraded, never passed off
    as full duplex (QA pack §3.1 rule 1).
    """

    audio_input: bool = True
    vad: str = "silero"
    stt: str = "unconfigured"
    allow_interruptions: bool = True
    model_switching: bool = False


def build_pipeline_options(*, stt_configured: bool = False) -> AudioPipelineOptions:
    return AudioPipelineOptions(
        stt="openai-compatible" if stt_configured else "unconfigured",
    )


def realtime_voice_ready(options: AudioPipelineOptions) -> bool:
    return options.audio_input and options.stt != "unconfigured"


def is_model_allowed(model: str | None) -> bool:
    return model in ALLOWED_VOICE_MODELS


def is_stale_epoch(*, token_epoch: int, current_epoch: int) -> bool:
    """Late audio/tokens from a cancelled epoch must be discarded (INT-04/05/07)."""
    return token_epoch != current_epoch


@dataclass
class SttSequencer:
    """Deterministic STT ordering guard (TURN-08): one committed turn per
    final, out-of-order/delayed partials never overwrite it."""

    _partials: dict[int, str] = field(default_factory=dict)
    _committed_final_seq: int | None = None

    def feed(self, *, seq_no: int, text: str, is_final: bool) -> str | None:
        if self._committed_final_seq is not None and seq_no <= self._committed_final_seq:
            return None
        if not is_final:
            self._partials[seq_no] = text
            return None
        self._committed_final_seq = seq_no
        self._partials.clear()
        return text


__all__ = [
    "ALLOWED_VOICE_MODELS",
    "AUDIO_PIPELINE_VERSION",
    "TUTOR_MODEL_ID",
    "TUTOR_POLICY_VERSION",
    "TUTOR_RUNTIME",
    "TUTOR_SYSTEM_PROMPT",
    "AudioPipelineOptions",
    "SttSequencer",
    "build_pipeline_options",
    "is_model_allowed",
    "is_stale_epoch",
    "realtime_voice_ready",
]
