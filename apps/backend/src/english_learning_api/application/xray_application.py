from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.voice.ports import InMemorySessionTargets, SessionTargets
from english_learning_api.domain.xray import Scorecard
from english_learning_api.domain.transcript import Cue
from english_learning_api.domain.xray import ServiceXray


@dataclass
class ApplicationXray:
    session_factory: sessionmaker[Session] | Callable[[], Session]
    g2p: Optional[Callable[[str], str]] = None
    memory: Any = None
    targets: SessionTargets = field(default_factory=InMemorySessionTargets)

    def __post_init__(self) -> None:
        if self.g2p is None:
            try:
                from english_learning_api.infra.ipa.ipa_g2p import g2p as _g2p

                self.g2p = _g2p
            except Exception:  # pragma: no cover - fallback when share unavailable
                self.g2p = lambda word: word
        if self.memory is None:
            try:
                from english_learning_api.infra.memory.memory_sqlite import SqliteMemory

                self.memory = SqliteMemory(self.session_factory)
            except Exception:  # pragma: no cover
                self.memory = None
        # In-process targets captured by ApplicationVoice (same process),
        # injected as a port instead of a private cross-module import.
        if self.targets is None:
            self.targets = InMemorySessionTargets()

    def build_scorecard(self, session_id: str) -> Scorecard:
        transcript_text = ""
        target_phrases: tuple[str, ...] = ()

        try:
            from db import Session as SessionRow
        except Exception:
            SessionRow = None

        if SessionRow is not None:
            try:
                with self.session_factory() as session:
                    row = (
                        session.query(SessionRow)
                        .filter(SessionRow.session_id == session_id)
                        .order_by(SessionRow.id.desc())
                        .first()
                    )
                    if row is not None:
                        transcript_text = getattr(row, "transcript", "") or ""
                        manifest = getattr(row, "audio_manifest", None)
                        if manifest:
                            try:
                                target_phrases = tuple(json.loads(manifest))
                            except (ValueError, TypeError):
                                target_phrases = ()
            except Exception:
                pass

        if not target_phrases:
            target_phrases = self.targets.get(session_id)

        cues = (
            [Cue(start_ms=0, end_ms=0, text=transcript_text)]
            if transcript_text
            else []
        )

        scorecard = ServiceXray().build_scorecard(
            session_id, cues, list(target_phrases), self.g2p
        )

        # I4: persist grammar habits and pronunciation red-flags to memory.
        user_id = ""
        try:
            from db import Session as SessionRow

            with self.session_factory() as session:
                row = (
                    session.query(SessionRow)
                    .filter(SessionRow.session_id == session_id)
                    .order_by(SessionRow.id.desc())
                    .first()
                )
                if row is not None:
                    user_id = getattr(row, "user_id", "") or ""
        except Exception:
            user_id = ""

        if user_id and self.memory is not None:
            try:
                for habit in getattr(scorecard, "grammar_habits", ()) or ():
                    self.memory.record_habit(
                        user_id, getattr(habit, "pattern", str(habit)), getattr(habit, "example", "")
                    )
            except Exception:
                pass
            try:
                for flag in getattr(scorecard, "pronunciation_redflags", ()) or ():
                    self.memory.record_pronunciation(
                        user_id,
                        getattr(flag, "word", ""),
                        getattr(flag, "user_ipa", ""),
                        getattr(flag, "target_ipa", ""),
                    )
            except Exception:
                pass

        return scorecard


__all__ = ["ApplicationXray", "Scorecard"]
