"""FC-02 app-level authoritative LiveKit turn admission.

Room and sender identity MUST be supplied by the trusted LiveKit SDK,
not copied from a client packet. This gate is per-agent-job, memory-only;
it is not yet a durable production session store or a barge-in detector.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re
from typing import Any

TURN_TOPIC = "voice.turn.v1"
ACK_TOPIC = "voice.ack.v1"
MAX_PACKET_BYTES = 8192
MAX_TEXT_CHARS = 2000
MAX_ACCEPTED_TURNS = 1000
_TURN_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")


@dataclass(frozen=True)
class TurnDecision:
    status: str
    session_id: str
    turn_id: str | None = None
    stt_epoch: int | None = None
    response_epoch: int | None = None
    text: str | None = None  # private for local model only; never sent in ACK

    @property
    def accepted(self) -> bool:
        return self.status == "accepted"

    def ack(self) -> dict[str, str | int | None]:
        return {
            "type": "turn_ack",
            "status": self.status,
            "session_id": self.session_id,
            "turn_id": self.turn_id,
            "stt_epoch": self.stt_epoch,
            "response_epoch": self.response_epoch,
        }


class LiveKitTurnGate:
    """App-level dedupe and room owner check before any model invocation.

    The owner must be derived from signed job metadata and LiveKit participant
    identity, never from JSON in the browser. In a production deployment the
    token issuer must separately authenticate room ownership. This class does
    not solve echo classification or authoritative session wall-clock timing.
    """

    def __init__(self, *, session_id: str, owner_identity: str) -> None:
        if not session_id or not owner_identity:
            raise ValueError("trusted session and owner identity are required")
        self.session_id = session_id
        self.owner_identity = owner_identity
        self._latest_epoch = 0
        self._response_epoch = 0
        self._accepted: dict[tuple[int, str], tuple[str, int]] = {}
        self._ack_published: set[tuple[int, str]] = set()
        self._pending: tuple[int, str, int] | None = None

    def admit(self, payload: bytes, *, sender_identity: str) -> TurnDecision:
        if sender_identity != self.owner_identity:
            return TurnDecision("rejected_owner", self.session_id)
        if not payload or len(payload) > MAX_PACKET_BYTES:
            return TurnDecision("invalid", self.session_id)
        try:
            message: Any = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return TurnDecision("invalid", self.session_id)
        if not isinstance(message, dict) or message.get("type") != "turn_proposed":
            return TurnDecision("invalid", self.session_id)
        if message.get("session_id") != self.session_id:
            return TurnDecision("rejected_session", self.session_id)

        turn_id = message.get("turn_id")
        epoch = message.get("stt_epoch")
        text = message.get("text")
        if (not isinstance(turn_id, str) or not _TURN_ID.fullmatch(turn_id)
                or type(epoch) is not int or not 1 <= epoch <= 2**31 - 1
                or not isinstance(text, str) or not text.strip()
                or len(text) > MAX_TEXT_CHARS
                or message.get("source") != "chrome_web_speech"):
            return TurnDecision("invalid", self.session_id)
        if message.get("overlaps_tutor") is True:
            # Never accept a client-set human_intent_confirmed=true as proof.
            return TurnDecision("echo_unverified", self.session_id, turn_id, epoch)

        key = (epoch, turn_id)
        fingerprint = sha256(text.encode("utf-8")).hexdigest()
        if epoch < self._latest_epoch:
            return TurnDecision("stale_epoch", self.session_id, turn_id, epoch)
        if key in self._accepted:
            stored_hash, stored_response_epoch = self._accepted[key]
            if stored_hash == fingerprint:
                return TurnDecision(
                    "duplicate" if key in self._ack_published else "ack_pending",
                    self.session_id, turn_id, epoch, stored_response_epoch,
                )
            return TurnDecision("replay_conflict", self.session_id, turn_id, epoch)
        if self._pending is not None:
            return TurnDecision("busy", self.session_id, turn_id, epoch)
        if len(self._accepted) >= MAX_ACCEPTED_TURNS:
            return TurnDecision("quota_exceeded", self.session_id, turn_id, epoch)

        self._latest_epoch = epoch
        self._response_epoch += 1
        self._accepted[key] = (fingerprint, self._response_epoch)
        self._pending = (epoch, turn_id, self._response_epoch)
        return TurnDecision(
            "accepted", self.session_id, turn_id, epoch, self._response_epoch,
            text.strip(),
        )

    def mark_ack_published(self, decision: TurnDecision) -> bool:
        """Only a published app ACK allows model dispatch and replay ACKs."""
        key = (decision.stt_epoch, decision.turn_id)
        if (not decision.accepted or self._pending !=
                (decision.stt_epoch, decision.turn_id, decision.response_epoch)):
            return False
        self._ack_published.add(key)
        return True

    def cancel_current(self) -> tuple[int, str, int] | None:
        """Fence an interrupted response so its late completion cannot commit."""
        old = self._pending
        if old is None:
            return None
        self._pending = None
        self._response_epoch += 1
        return old

    def complete(self, *, stt_epoch: int, turn_id: str, response_epoch: int) -> bool:
        if self._pending != (stt_epoch, turn_id, response_epoch):
            return False
        self._pending = None
        return True

    def rollback_before_ack(self, decision: TurnDecision) -> bool:
        """Allow safe re-proposal if outgoing ACK could not be published at all."""
        key = (decision.stt_epoch, decision.turn_id)
        if (not decision.accepted or
                self._pending != (decision.stt_epoch, decision.turn_id,
                                  decision.response_epoch)):
            return False
        self._pending = None
        self._accepted.pop(key, None)
        self._ack_published.discard(key)
        return True


def trusted_owner_from_job(metadata: str, room_name: str) -> str | None:
    """Resolve only signed dispatch metadata and room, fail closed on mismatch."""
    try:
        data = json.loads(metadata)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("session_id") != room_name:
        return None
    user_id = data.get("user_id")
    if (not isinstance(user_id, str) or not user_id
            or len(user_id) > 120 or any(c.isspace() for c in user_id)):
        return None
    return f"user-{user_id}"
