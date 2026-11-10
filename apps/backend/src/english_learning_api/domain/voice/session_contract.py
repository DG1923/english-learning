"""Deterministic Voice Coach session and authoritative turn contract.

Pure domain code: no LiveKit, browser, token minting or TTS side effects.
This is a *foundation slice*, not an assertion that physical audio or
production authentication has been integrated. Event timestamps use one
monotonic clock domain supplied by the caller.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Phase(str, Enum):
    READY = "ready"
    ACTIVE = "active"
    PAUSED = "paused"
    RECOVERING = "recovering"
    EXPIRING = "expiring"
    EXPIRED = "expired"
    ENDED_MANUAL = "ended_manual"
    ENDED_DISCONNECTED = "ended_disconnected"


class TurnResult(str, Enum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    REJECTED_OWNER = "rejected_owner"
    REJECTED_SESSION = "rejected_session"
    STALE_EPOCH = "stale_epoch"
    UNAVAILABLE = "unavailable"
    BUSY = "busy"
    INVALID = "invalid"
    NEEDS_INTENT_CONFIRMATION = "needs_intent_confirmation"


@dataclass(frozen=True)
class TurnAck:
    result: TurnResult
    turn_id: str | None = None
    response_epoch: int | None = None


@dataclass(frozen=True)
class FinalTranscript:
    session_id: str
    owner_id: str
    stt_epoch: int
    turn_id: str
    text: str
    source: str = "chrome_web_speech"
    overlaps_tutor: bool = False
    human_intent_confirmed: bool = False


class VoiceSessionContract:
    """One-session state reducer; caller owns persistence, identity and clock.

    The reducer refuses to treat mere text arrival as barge-in confirmation.
    Its 5s reconnect boundary and physical-audio start are *provisional*
    event contracts; independent QA must validate the external observers.
    """

    LEVELS = frozenset({"A1", "A2", "B1", "B2"})
    DURATIONS = frozenset({5, 10, 15})
    DISCONNECT_GRACE_MS = 5_000
    MAX_TRANSCRIPT_CHARS = 2_000
    TERMINAL = frozenset({Phase.EXPIRED, Phase.ENDED_MANUAL, Phase.ENDED_DISCONNECTED})

    def __init__(self, *, session_id: str, owner_id: str, level: str,
                 duration_minutes: int, topic_id: str) -> None:
        if not session_id.strip() or not owner_id.strip() or not topic_id.strip():
            raise ValueError("session, owner and topic must be nonempty")
        if level not in self.LEVELS or duration_minutes not in self.DURATIONS:
            raise ValueError("level and duration must be explicitly selected")
        self.session_id = session_id
        self.owner_id = owner_id
        self.level = level
        self.duration_ms = duration_minutes * 60_000
        self.topic_id = topic_id
        self.phase = Phase.READY
        self.remaining_ms = self.duration_ms
        self._clock_ms: int | None = None
        self._running_since_ms: int | None = None
        self._disconnect_since_ms: int | None = None
        self._recover_to_paused = False
        self.stt_epoch = 0
        self.response_epoch = 0
        self.pending_turn_id: str | None = None
        self._accepted: set[tuple[int, str]] = set()

    def _clock(self, now_ms: int) -> None:
        if not isinstance(now_ms, int) or now_ms < 0:
            raise ValueError("monotonic now_ms must be a nonnegative integer")
        if self._clock_ms is not None and now_ms < self._clock_ms:
            raise ValueError("out-of-order monotonic time")
        self._clock_ms = now_ms

    def _consume_time(self, now_ms: int) -> None:
        self._clock(now_ms)
        if self._running_since_ms is None:
            return
        self.remaining_ms = max(0, self.remaining_ms - (now_ms - self._running_since_ms))
        self._running_since_ms = now_ms

    def advance(self, now_ms: int) -> Phase:
        """Apply deadlines from a single monotonic clock; no fabricated audio signal."""
        if self.phase in self.TERMINAL:
            self._clock(now_ms)
            return self.phase
        self._consume_time(now_ms)
        if self.phase == Phase.RECOVERING and self._disconnect_since_ms is not None:
            if now_ms - self._disconnect_since_ms >= self.DISCONNECT_GRACE_MS:
                self._finish(Phase.ENDED_DISCONNECTED)
                return self.phase
        if self.phase in (Phase.ACTIVE, Phase.RECOVERING) and self.remaining_ms == 0:
            if self.pending_turn_id is not None:
                self.phase = Phase.EXPIRING
            else:
                self._finish(Phase.EXPIRED)  # invalidate queued audio on expiry
        return self.phase

    def first_audible(self, now_ms: int, *, verified: bool) -> bool:
        """Start clock exactly once when the *external* audible observer confirms."""
        self._clock(now_ms)
        if not verified or self.phase != Phase.READY:
            return False
        self.phase = Phase.ACTIVE
        self._running_since_ms = now_ms
        return True

    def pause(self, now_ms: int) -> bool:
        if self.advance(now_ms) != Phase.ACTIVE:
            return False
        self.phase = Phase.PAUSED
        self._running_since_ms = None
        # Pause cancels any in-progress tutoring turn and audio response;
        # resume must not replay queued content from before the pause.
        self.pending_turn_id = None
        self.response_epoch += 1
        self.stt_epoch += 1
        return True

    def resume(self, now_ms: int) -> bool:
        self._clock(now_ms)
        if self.phase != Phase.PAUSED:
            return False
        self.phase = Phase.ACTIVE
        self._running_since_ms = now_ms
        self.stt_epoch += 1  # stale callbacks from pre-pause recognizer are rejected
        return True

    def lose_network(self, now_ms: int) -> bool:
        if self.advance(now_ms) not in (Phase.ACTIVE, Phase.PAUSED):
            return False
        self._recover_to_paused = self.phase == Phase.PAUSED
        self.phase = Phase.RECOVERING
        self._disconnect_since_ms = now_ms
        # Any in-flight reply is from the old media/turn epoch and MUST NOT
        # play after reconnection. A caller still has to flush real audio.
        self.pending_turn_id = None
        self.response_epoch += 1
        self.stt_epoch += 1
        return True

    def recover_network(self, now_ms: int, *, authenticated: bool) -> bool:
        if self.advance(now_ms) != Phase.RECOVERING or not authenticated:
            return False
        self._disconnect_since_ms = None
        if self._recover_to_paused:
            self.phase = Phase.PAUSED
            self._running_since_ms = None
        else:
            self.phase = Phase.ACTIVE
            self._running_since_ms = now_ms
        self.stt_epoch += 1
        return True

    def next_stt_epoch(self, now_ms: int) -> int:
        self._clock(now_ms)
        self.stt_epoch += 1
        return self.stt_epoch

    def propose_final(self, event: FinalTranscript, now_ms: int) -> TurnAck:
        self.advance(now_ms)
        if event.session_id != self.session_id:
            return TurnAck(TurnResult.REJECTED_SESSION)
        if event.owner_id != self.owner_id:
            return TurnAck(TurnResult.REJECTED_OWNER)
        if event.stt_epoch != self.stt_epoch:
            return TurnAck(TurnResult.STALE_EPOCH)
        key = (event.stt_epoch, event.turn_id)
        if key in self._accepted:
            return TurnAck(TurnResult.DUPLICATE, event.turn_id)
        if self.phase != Phase.ACTIVE:
            return TurnAck(TurnResult.UNAVAILABLE)
        if (event.source != "chrome_web_speech" or not event.turn_id.strip()
                or not event.text.strip() or len(event.text) > self.MAX_TRANSCRIPT_CHARS):
            return TurnAck(TurnResult.INVALID)
        if event.overlaps_tutor and not event.human_intent_confirmed:
            return TurnAck(TurnResult.NEEDS_INTENT_CONFIRMATION)
        if self.pending_turn_id is not None:
            if not (event.overlaps_tutor and event.human_intent_confirmed):
                return TurnAck(TurnResult.BUSY)
            # Verified barge-in supersedes an older response. Response epoch
            # fences all old text/PCM; the caller MUST actually cancel output.
            # Never accept a raw client-provided "confirmed" flag as proof.
        self._accepted.add(key)
        self.pending_turn_id = event.turn_id
        self.response_epoch += 1
        return TurnAck(TurnResult.ACCEPTED, event.turn_id, self.response_epoch)

    def complete_turn(self, turn_id: str, response_epoch: int, now_ms: int) -> bool:
        self.advance(now_ms)
        if self.pending_turn_id != turn_id or self.response_epoch != response_epoch:
            return False
        self.pending_turn_id = None
        if self.phase == Phase.EXPIRING:
            self._finish(Phase.EXPIRED)
        return True

    def manual_end(self, now_ms: int) -> bool:
        self._clock(now_ms)
        if self.phase in self.TERMINAL:
            return False
        self._finish(Phase.ENDED_MANUAL)
        return True

    def confirm_disconnect(self, now_ms: int) -> bool:
        self._clock(now_ms)
        if self.phase in self.TERMINAL:
            return False
        self._finish(Phase.ENDED_DISCONNECTED)
        return True

    @property
    def review_allowed(self) -> bool:
        return self.phase == Phase.EXPIRED

    def _finish(self, phase: Phase) -> None:
        self.phase = phase
        self._running_since_ms = None
        self._disconnect_since_ms = None
        self.pending_turn_id = None
        self.response_epoch += 1  # fence queued response audio after terminal close
