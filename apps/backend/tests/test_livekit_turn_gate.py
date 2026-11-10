"""FC-02 L1 admission: sender identity from SDK, not user-provided JSON."""
from __future__ import annotations

import json

import pytest

from english_learning_api.domain.voice.livekit_turn_gate import (
    LiveKitTurnGate,
    trusted_owner_from_job,
)


def make_gate() -> LiveKitTurnGate:
    return LiveKitTurnGate(session_id="room-one", owner_identity="user-1")


def packet(turn_id="chrome:1:0", epoch=1, text="I visited London", **changes):
    data = dict(
        type="turn_proposed", source="chrome_web_speech",
        session_id="room-one", turn_id=turn_id, stt_epoch=epoch, text=text,
    )
    data.update(changes)
    return json.dumps(data).encode()


def test_accept_and_ack_contains_no_transcript():
    gate = make_gate()
    decision = gate.admit(packet(), sender_identity="user-1")
    assert decision.accepted
    ack = decision.ack()
    assert ack == {
        "type": "turn_ack", "status": "accepted", "session_id": "room-one",
        "turn_id": "chrome:1:0", "stt_epoch": 1, "response_epoch": 1,
    }
    assert "I visited London" not in json.dumps(ack)


def test_duplicates_do_not_invoke_second_reply():
    gate = make_gate()
    first = gate.admit(packet(), sender_identity="user-1")
    assert first.accepted
    assert gate.admit(packet(), sender_identity="user-1").status == "ack_pending"
    assert gate.mark_ack_published(first)
    duplicate = gate.admit(packet(), sender_identity="user-1")
    assert duplicate.status == "duplicate"
    assert duplicate.response_epoch == first.response_epoch
    assert gate.complete(stt_epoch=1, turn_id="chrome:1:0", response_epoch=1)
    assert gate.admit(packet(), sender_identity="user-1").status == "duplicate"
    assert not gate.complete(stt_epoch=1, turn_id="chrome:1:0", response_epoch=1)


def test_same_turn_id_modified_text_is_replay_conflict():
    gate = make_gate()
    assert gate.admit(packet(), sender_identity="user-1").accepted
    assert gate.admit(packet(text="different"), sender_identity="user-1").status == "replay_conflict"


def test_foreign_sender_cannot_claim_owner_in_json():
    gate = make_gate()
    assert gate.admit(packet(owner_id="user-1"), sender_identity="user-attacker").status == "rejected_owner"
    assert gate.admit(packet(session_id="foreign"), sender_identity="user-1").status == "rejected_session"


@pytest.mark.parametrize("payload", [
    b"",
    b"\xff",
    b"{",
    b"[]",
    b"x" * 8193,
    packet(turn_id=""),
    packet(text=""),
    packet(text="a" * 2001),
    packet(epoch=True),
    packet(epoch=0),
    packet(epoch=-1),
    packet(epoch=2**31),
    packet(source="server_stt"),
    packet(type="lk.chat"),
    packet(turn_id="a b"),
])
def test_invalid_packets_fail_closed(payload):
    assert make_gate().admit(payload, sender_identity="user-1").status == "invalid"


def test_rejects_overlap_client_flag_without_verified_echo_detection():
    gate = make_gate()
    assert gate.admit(packet(overlaps_tutor=True, human_intent_confirmed=True), sender_identity="user-1").status == "echo_unverified"


def test_enforces_one_pending_response_then_allows_new_turn():
    gate = make_gate()
    first = gate.admit(packet(), sender_identity="user-1")
    assert first.accepted
    assert gate.admit(packet("chrome:1:1"), sender_identity="user-1").status == "busy"
    assert gate.complete(stt_epoch=1, turn_id="chrome:1:0", response_epoch=1)
    second = gate.admit(packet("chrome:1:1"), sender_identity="user-1")
    assert second.accepted
    assert second.response_epoch == 2


def test_stale_epoch_after_restart_rejected():
    gate = make_gate()
    assert gate.admit(packet(), sender_identity="user-1").accepted
    gate.complete(stt_epoch=1, turn_id="chrome:1:0", response_epoch=1)
    assert gate.admit(packet("chrome:2:0", epoch=2), sender_identity="user-1").accepted
    assert gate.admit(packet("chrome:1:1", epoch=1), sender_identity="user-1").status == "stale_epoch"


def test_failure_to_publish_ack_can_release_and_retry_safely():
    gate = make_gate()
    before = gate.admit(packet(), sender_identity="user-1")
    assert gate.rollback_before_ack(before)
    assert not gate.rollback_before_ack(before)
    after = gate.admit(packet(), sender_identity="user-1")
    assert after.accepted and after.response_epoch > before.response_epoch


def test_rejects_unauthorized_metadata_and_mismatched_room():
    assert trusted_owner_from_job('{"session_id":"room-one","user_id":"1"}', "room-one") == "user-1"
    assert trusted_owner_from_job('{"session_id":"other","user_id":"1"}', "room-one") is None
    assert trusted_owner_from_job('{"user_id":"1"}', "room-one") is None
    assert trusted_owner_from_job('{"session_id":"room-one","user_id":"1 2"}', "room-one") is None
    assert trusted_owner_from_job("not-json", "room-one") is None
    assert trusted_owner_from_job("", "room-one") is None


def test_deny_when_quota_exhausted_even_without_pending():
    gate = make_gate()
    gate._accepted = {(1, f"t{i}"): "hash" for i in range(1000)}
    assert gate.admit(packet("new"), sender_identity="user-1").status == "quota_exceeded"


def test_stale_ack_publish_cannot_confirm_another_turn():
    gate = make_gate()
    first = gate.admit(packet(), sender_identity="user-1")
    assert gate.rollback_before_ack(first)
    next_turn = gate.admit(packet("chrome:1:1"), sender_identity="user-1")
    assert not gate.mark_ack_published(first)
    assert gate.mark_ack_published(next_turn)
    assert gate.admit(packet("chrome:1:1"), sender_identity="user-1").status == "duplicate"


def test_interrupted_response_is_fenced_from_late_completion():
    gate = make_gate()
    accepted = gate.admit(packet(), sender_identity="user-1")
    assert gate.mark_ack_published(accepted)
    old = gate.cancel_current()
    assert old == (1, "chrome:1:0", 1)
    assert not gate.complete(stt_epoch=1, turn_id="chrome:1:0", response_epoch=1)
    assert gate.cancel_current() is None
    # Old accepted turn never generates twice even after interruption.
    repeat = gate.admit(packet(), sender_identity="user-1")
    assert repeat.status == "duplicate"
    assert repeat.response_epoch == 1
    next_turn = gate.admit(packet("chrome:1:1"), sender_identity="user-1")
    assert next_turn.accepted and next_turn.response_epoch > 1
