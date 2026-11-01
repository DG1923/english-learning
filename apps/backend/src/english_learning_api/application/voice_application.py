from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.ai_ports import (
    ConversationMemory,
    LanguageModel,
    TextToSpeech,
)
from english_learning_api.domain.voice import MissionBriefing
from english_learning_api.domain.voice import ServiceVoice, StructureResult
from english_learning_api.domain.voice.ports import InMemorySessionTargets, SessionTargets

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


@dataclass
class ApplicationVoice:
    session_factory: sessionmaker[Session] | Callable[[], Session]
    tts: TextToSpeech = field(default_factory=_NullTts)
    llm: LanguageModel = field(default_factory=_EchoLlm)
    memory: ConversationMemory = field(default_factory=_DictMemory)
    context: Any = None
    targets: SessionTargets = field(default_factory=InMemorySessionTargets)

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
        if self.targets is None:
            self.targets = InMemorySessionTargets()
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
        self.targets.set(session_id, tuple(briefing.target_phrases))
        return briefing, session_id

    def handle_turn(self, session_id: str, user_text: str) -> tuple[str, Optional[str]]:
        state = self._sessions.get(session_id)
        if state is None:
            state = _SessionState(
                user_id="", topic_id="", briefing=MissionBriefing(topic="", target_phrases=())
            )
            self._sessions[session_id] = state
        reply_text = self.llm.complete(user_text)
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
        try:
            state.last_audio = self.tts.synthesize(reply_text) if self.tts is not None else b""
        except Exception:
            state.last_audio = None
        return reply_text, result.follow_up

    def get_last_audio(self, session_id: str) -> bytes | None:
        state = self._sessions.get(session_id)
        return getattr(state, "last_audio", None) if state is not None else None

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
        self.targets.pop(session_id)
        return None


__all__ = ["ApplicationVoice"]
