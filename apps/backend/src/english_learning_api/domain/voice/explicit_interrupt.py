"""FC-03 learner-explicit interrupt admission (NOT acoustic barge-in verification).

The trusted LiveKit data sender is supplied by the SDK. A browser action may
request a speech stop; it never constitutes proof of voice/echo separation or
physical old-audio cessation. No raw audio, transcript or JWT enters this wire.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

INTERRUPT_TOPIC = "voice.interrupt.v1"
INTERRUPT_ACK_TOPIC = "voice.interrupt.ack.v1"
_MAX_BYTES = 1024
_MAX_REQUESTS = 128
_NONCE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")


@dataclass(frozen=True)
class InterruptDecision:
    status: str
    session_id: str
    interrupt_id: str | None = None

    @property
    def accepted(self) -> bool:
        return self.status == "accepted"

    def ack(self) -> dict[str, str | None]:
        return {
            "type": "interrupt_ack",
            "status": self.status,
            "session_id": self.session_id,
            "interrupt_id": self.interrupt_id,
            # In particular, this is NOT "physical_audio_stopped".
        }


class ExplicitInterruptGate:
    """Idempotent control admission, bound to LiveKit participant identity."""

    def __init__(self, *, session_id: str, owner_identity: str) -> None:
        if not session_id or not owner_identity:
            raise ValueError("trusted session and owner required")
        self.session_id = session_id
        self.owner_identity = owner_identity
        self._requests: dict[str, str] = {}

    def admit(self, payload: bytes, *, sender_identity: str) -> InterruptDecision:
        if sender_identity != self.owner_identity:
            return InterruptDecision("rejected_owner", self.session_id)
        if not payload or len(payload) > _MAX_BYTES:
            return InterruptDecision("invalid", self.session_id)
        try:
            data: Any = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            return InterruptDecision("invalid", self.session_id)
        if not isinstance(data, dict) or data.get("type") != "interrupt_requested":
            return InterruptDecision("invalid", self.session_id)
        if data.get("session_id") != self.session_id:
            return InterruptDecision("rejected_session", self.session_id)
        # Unknown keys rejected to prevent unreviewed client "verified" bypasses.
        if set(data) != {"type", "session_id", "interrupt_id", "source"}:
            return InterruptDecision("invalid", self.session_id)
        if data.get("source") != "explicit_control":
            return InterruptDecision("invalid", self.session_id)
        interrupt_id = data.get("interrupt_id")
        if not isinstance(interrupt_id, str) or not _NONCE.fullmatch(interrupt_id):
            return InterruptDecision("invalid", self.session_id)
        if interrupt_id in self._requests:
            return InterruptDecision(self._requests[interrupt_id], self.session_id, interrupt_id)
        if len(self._requests) >= _MAX_REQUESTS:
            return InterruptDecision("quota_exceeded", self.session_id, interrupt_id)
        if "processing" in self._requests.values():
            return InterruptDecision("busy", self.session_id, interrupt_id)
        self._requests[interrupt_id] = "processing"
        return InterruptDecision("accepted", self.session_id, interrupt_id)

    def complete(self, interrupt_id: str, *, outcome: str) -> InterruptDecision:
        if outcome not in {"processed", "no_active_speech", "failed"}:
            raise ValueError("unsupported completion state")
        if self._requests.get(interrupt_id) != "processing":
            raise ValueError("request not pending")
        self._requests[interrupt_id] = outcome
        return InterruptDecision(outcome, self.session_id, interrupt_id)
