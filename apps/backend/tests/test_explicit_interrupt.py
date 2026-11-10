"""FC-03 explicit interruption negative cases; NOT acoustic/physical voice tests."""
import json
import pytest

from english_learning_api.domain.voice.explicit_interrupt import ExplicitInterruptGate


def gate():
    return ExplicitInterruptGate(session_id="room-a", owner_identity="user-1")


def packet(ident="manual_a12345", **kwargs):
    data = {
        "type": "interrupt_requested", "session_id": "room-a",
        "interrupt_id": ident, "source": "explicit_control",
    }
    data.update(kwargs)
    return json.dumps(data).encode()


def test_valid_explicit_interrupt_has_no_false_audio_stopped_claim():
    s = gate()
    admitted = s.admit(packet(), sender_identity="user-1")
    assert admitted.accepted
    assert admitted.ack() == {
        "type": "interrupt_ack", "status": "accepted",
        "session_id": "room-a", "interrupt_id": "manual_a12345",
    }
    assert "audio_stopped" not in admitted.ack()


def test_owner_is_from_sdk_not_json():
    s = gate()
    assert s.admit(packet(), sender_identity="user-other").status == "rejected_owner"
    assert s.admit(packet(owner_identity="user-1"), sender_identity="user-1").status == "invalid"


@pytest.mark.parametrize("payload", [
    b"", b"not-json", b"[]", b"\xff", b"x" * 1025,
    packet(source="voice_detection"),
    packet(session_id="foreign"),
    packet(ident="bad nonce"),
    packet(ident="short"),
    packet(type="turn_proposed"),
    packet(human_intent_confirmed=True),
    packet(audio_stopped=True),
])
def test_rejects_untrusted_or_malformed_intent(payload):
    status = gate().admit(payload, sender_identity="user-1").status
    assert status != "accepted"


def test_idempotent_processing_and_no_double_cancel():
    s = gate()
    assert s.admit(packet(), sender_identity="user-1").status == "accepted"
    assert s.admit(packet(), sender_identity="user-1").status == "processing"
    assert s.admit(packet("manual_b67890"), sender_identity="user-1").status == "busy"
    result = s.complete("manual_a12345", outcome="processed")
    assert result.status == "processed"
    assert s.admit(packet(), sender_identity="user-1").status == "processed"
    assert s.admit(packet("manual_b67890"), sender_identity="user-1").accepted


def test_failure_is_reported_not_silently_confirmed():
    s = gate()
    s.admit(packet(), sender_identity="user-1")
    assert s.complete("manual_a12345", outcome="failed").status == "failed"
    assert s.admit(packet(), sender_identity="user-1").status == "failed"
    with pytest.raises(ValueError):
        s.complete("manual_a12345", outcome="processed")


def test_rejects_invalid_outcome_and_empty_trusted_id():
    with pytest.raises(ValueError):
        ExplicitInterruptGate(session_id="room-a", owner_identity="")
    s = gate()
    s.admit(packet(), sender_identity="user-1")
    with pytest.raises(ValueError):
        s.complete("manual_a12345", outcome="physical_audio_stopped")


def test_quota_is_bounded():
    s = gate()
    s._requests = {f"manual_{i:08d}": "processed" for i in range(128)}
    assert s.admit(packet("manual_newone"), sender_identity="user-1").status == "quota_exceeded"
