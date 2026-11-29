from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.voice import MissionBriefing
from english_learning_api.domain.voice import ServiceVoice, StructureResult
from english_learning_api.domain.voice.audio_pipeline import ALLOWED_VOICE_MODELS
from english_learning_api.domain.voice.service import build_session_ready

# In-process registry so ApplicationXray can recover target phrases captured by
# ApplicationVoice within the same process (best-effort; DB audio_manifest is
# the durable channel).
_SESSION_TARGETS: dict[str, tuple[str, ...]] = {}


class _NullTts:
    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        return b""


class _EchoLlm:
    def complete(self, prompt: str, system: str | None = None) -> str:
        return prompt


# Single fixed model allowlist, re-exported for the api layer (which must not
# import domain directly). Product decision 2026-11-07: Qwen only, no switching.
VOICE_MODELS: set[str] = set(ALLOWED_VOICE_MODELS)


class _DictMemory:
    def __init__(self) -> None:
        self._transcripts: dict[tuple[str, str], str] = {}

    def get_due_phrases(self, user_id: str, limit: int) -> list[str]:
        return []

    def get_top_habit(self, user_id: str):
        return None

    def record_usage(self, user_id: str, phrase: str) -> None:
        pass

    def record_habit(self, user_id: str, pattern: str, example: str) -> None:
        pass

    def record_pronunciation(
        self, user_id: str, word: str, user_ipa: str, target_ipa: str
    ) -> None:
        pass

    def save_session_transcript(
        self, user_id: str, session_id: str, transcript: str
    ) -> None:
        self._transcripts[(user_id, session_id)] = transcript


@dataclass
class _SessionState:
    user_id: str
    topic_id: str
    briefing: MissionBriefing
    user_texts: list[str] = field(default_factory=list)
    context: Any = None
    last_audio: bytes | None = None
    history: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class ApplicationVoice:
    session_factory: sessionmaker[Session] | Callable[[], Session]
    tts: Any = None
    llm: Any = None
    memory: Any = None
    context: Any = None

    def __post_init__(self) -> None:
        if self.tts is None:
            self.tts = _NullTts()
        if self.llm is None:
            self.llm = _EchoLlm()
        if self.memory is None:
            try:
                from english_learning_api.infra.memory.memory_sqlite import SqliteMemory

                self.memory = SqliteMemory(self.session_factory)
            except Exception:  # pragma: no cover - fallback when db unavailable
                self.memory = _DictMemory()
        self._sessions: dict[str, _SessionState] = {}

    def _new_context(self) -> Any:
        ctx = self.context
        if ctx is None:
            try:
                from english_learning_api.domain.voice import ContextWindow

                return ContextWindow()
            except Exception:
                return None
        if isinstance(ctx, type):
            try:
                return ctx()
            except Exception:
                return None
        try:
            from english_learning_api.domain.voice import ContextWindow

            if isinstance(ctx, ContextWindow):
                return ContextWindow(
                    max_tokens=ctx.max_tokens,
                    window_size=ctx.window_size,
                    summary_max_tokens=ctx.summary_max_tokens,
                )
        except Exception:
            pass
        if callable(ctx):
            try:
                return ctx()
            except Exception:
                return None
        return ctx

    def start_session(self, user_id: str, topic_id: str) -> tuple[MissionBriefing, str]:
        briefing = ServiceVoice(memory=self.memory).generate_briefing(user_id, topic_id)
        session_id = str(uuid.uuid4())
        ctx = self._new_context()
        self._sessions[session_id] = _SessionState(
            user_id=user_id, topic_id=topic_id, briefing=briefing, context=ctx
        )
        _SESSION_TARGETS[session_id] = tuple(briefing.target_phrases)
        return briefing, session_id

    def handle_turn(self, session_id: str, user_text: str, model: str | None = None, speech: bool = False) -> tuple[str, Optional[str]]:
        state = self._sessions.get(session_id)
        if state is None:
            state = _SessionState(
                user_id="", topic_id="", briefing=MissionBriefing(topic="", target_phrases=())
            )
            self._sessions[session_id] = state
        # Build system prompt from Mission Briefing (target phrases + habit warning).
        briefing = state.briefing
        system_parts = ["You are an English conversation tutor. Reply in 1-2 short sentences, then ask one follow-up question."]
        if briefing.target_phrases:
            system_parts.append("Target phrases to use: " + ", ".join(briefing.target_phrases) + ".")
        if briefing.habit_focus:
            system_parts.append("Watch out for: " + briefing.habit_focus + ".")
        system_prompt = " ".join(system_parts)

        if model is not None:
            if isinstance(self.llm, _EchoLlm):
                raise RuntimeError("Voice model server is not configured")
            system_prompt = (
                "You are an English tutor helping a learner talk about travel in London. "
                "Use simple English and respond to their meaning. Give a brief correction "
                "when helpful without changing their meaning, then ask one short question. "
                "If their words are unclear, ask for clarification. Do not claim to detect "
                "pronunciation errors from text."
            )
            reply_text = self.llm.complete(str(user_text or ""), system=system_prompt, model=model, history=state.history)
        else:
            reply_text = self.llm.complete(str(user_text or ""), system=system_prompt)
        state.user_texts.append(user_text)
        result: StructureResult = ServiceVoice(memory=self.memory).enforce_structure(
            user_text
        )
        # I4: close the memory loop — record usage when a target phrase appears.
        if state.user_id:
            for phrase in state.briefing.target_phrases:
                if phrase and phrase.lower() in (user_text or "").lower():
                    try:
                        self.memory.record_usage(state.user_id, phrase)
                    except Exception:
                        pass
        # Context management (Task 15): keep a rolling window + cumulative summary.
        ctx = state.context if getattr(state, "context", None) is not None else self.context
        if ctx is not None:
            try:
                if hasattr(ctx, "add"):
                    ctx.add(user_text)
                elif hasattr(ctx, "add_user"):
                    ctx.add_user(user_text)
                elif hasattr(ctx, "add_turn"):
                    ctx.add_turn(user_text)
                elif hasattr(ctx, "observe"):
                    ctx.observe(user_text)
                if hasattr(ctx, "add_reply"):
                    ctx.add_reply(reply_text)
                elif hasattr(ctx, "add_assistant"):
                    ctx.add_assistant(reply_text)
            except Exception:
                pass
        # TTS: synthesize reply audio (best-effort; never blocks the turn).
        if speech:
            state.last_audio = self.speech.synthesize(reply_text)
        else:
            try:
                state.last_audio = self.tts.synthesize(reply_text) if self.tts is not None else b""
            except Exception:
                state.last_audio = None
        if model is not None:
            state.history.append((user_text, reply_text))
        return reply_text, result.follow_up

    def get_last_audio(self, session_id: str) -> bytes | None:
        state = self._sessions.get(session_id)
        return getattr(state, "last_audio", None) if state is not None else None

    def get_briefing(self, session_id: str) -> MissionBriefing | None:
        """Read-only briefing lookup used to recover an owned active session."""
        state = self._sessions.get(session_id)
        return state.briefing if state is not None else None

    def end_session(self, session_id: str) -> None:
        state = self._sessions.get(session_id)
        user_id = state.user_id if state is not None else ""
        texts = state.user_texts if state is not None else []
        transcript = " ".join(texts)
        self.memory.save_session_transcript(user_id, session_id, transcript)
        # Persist target phrases durably so ApplicationXray can recover them.
        if state is not None:
            try:
                with self.session_factory() as session:
                    try:
                        from db import Session as SessionRow
                    except Exception:
                        SessionRow = None
                    if SessionRow is not None:
                        row = (
                            session.query(SessionRow)
                            .filter(SessionRow.session_id == session_id)
                            .first()
                        )
                        if row is not None:
                            row.audio_manifest = json.dumps(
                                list(state.briefing.target_phrases)
                            )
                            session.commit()
            except Exception:
                pass
        self._sessions.pop(session_id, None)
        _SESSION_TARGETS.pop(session_id, None)
        return None


__all__ = ["ApplicationVoice"]
