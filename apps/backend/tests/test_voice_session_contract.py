"""FC-01/02/06 deterministic, fail-closed session-contract tests (L1 only)."""
import pytest

from english_learning_api.domain.voice.session_contract import (
    FinalTranscript,
    Phase,
    TurnResult,
    VoiceSessionContract,
)


def make_session(**overrides):
    fields = dict(session_id="session-1", owner_id="learner-1", level="A2",
                  duration_minutes=5, topic_id="travel")
    fields.update(overrides)
    return VoiceSessionContract(**fields)


def transcript(s, turn_id="t1", **overrides):
    fields = dict(session_id=s.session_id, owner_id=s.owner_id,
                  stt_epoch=s.stt_epoch, turn_id=turn_id, text="I visited London")
    fields.update(overrides)
    return FinalTranscript(**fields)


@pytest.mark.parametrize("bad", [dict(level="C2"), dict(duration_minutes=7),
                                  dict(session_id=""), dict(owner_id=""),
                                  dict(topic_id="")])
def test_requires_explicit_valid_preflight(bad):
    with pytest.raises(ValueError):
        make_session(**bad)


def test_timer_not_started_by_room_ready_or_unverified_audio():
    s = make_session()
    assert s.advance(1000) == Phase.READY
    assert not s.first_audible(1500, verified=False)
    assert s.remaining_ms == 300_000
    assert s.first_audible(2000, verified=True)
    assert not s.first_audible(2500, verified=True)
    assert s.advance(4000) == Phase.ACTIVE
    assert s.remaining_ms == 298_000


def test_exactly_once_final_and_stale_epoch():
    s = make_session()
    s.first_audible(0, verified=True)
    event = transcript(s)
    accepted = s.propose_final(event, 10)
    assert accepted.result == TurnResult.ACCEPTED
    assert s.propose_final(event, 20).result == TurnResult.DUPLICATE
    assert s.complete_turn("t1", accepted.response_epoch, 30)
    s.next_stt_epoch(40)
    assert s.propose_final(event, 50).result == TurnResult.STALE_EPOCH
    assert s.propose_final(transcript(s, "t2"), 60).result == TurnResult.ACCEPTED


def test_rejects_cross_owner_session_and_invalid_payload_without_marking_duplicate():
    s = make_session()
    s.first_audible(0, verified=True)
    assert s.propose_final(transcript(s, owner_id="attacker"), 1).result == TurnResult.REJECTED_OWNER
    assert s.propose_final(transcript(s, session_id="foreign"), 2).result == TurnResult.REJECTED_SESSION
    assert s.propose_final(transcript(s, text=""), 3).result == TurnResult.INVALID
    assert s.propose_final(transcript(s, source="server_stt"), 4).result == TurnResult.INVALID
    assert s.propose_final(transcript(s, text="x" * 2001), 5).result == TurnResult.INVALID
    assert s.propose_final(transcript(s), 6).result == TurnResult.ACCEPTED


def test_echo_is_not_accepted_without_verified_human_intent():
    s = make_session()
    s.first_audible(0, verified=True)
    echo = transcript(s, overlaps_tutor=True, human_intent_confirmed=False)
    assert s.propose_final(echo, 10).result == TurnResult.NEEDS_INTENT_CONFIRMATION
    assert s.propose_final(transcript(s, overlaps_tutor=True, human_intent_confirmed=True), 20).result == TurnResult.ACCEPTED


def test_only_one_inflight_and_stale_response_cannot_complete_turn():
    s = make_session()
    s.first_audible(0, verified=True)
    a = s.propose_final(transcript(s), 10)
    assert s.propose_final(transcript(s, "t2"), 20).result == TurnResult.BUSY
    assert not s.complete_turn("t1", a.response_epoch + 1, 30)
    assert s.complete_turn("t1", a.response_epoch, 40)
    assert s.propose_final(transcript(s, "t2"), 50).result == TurnResult.ACCEPTED


def test_manual_pause_freezes_timer_and_fences_stale_stt():
    s = make_session()
    s.first_audible(0, verified=True)
    old = transcript(s)
    assert s.pause(60_000)
    assert s.advance(160_000) == Phase.PAUSED
    assert s.remaining_ms == 240_000
    assert s.propose_final(old, 170_000).result == TurnResult.STALE_EPOCH
    assert s.resume(180_000)
    assert s.propose_final(old, 180_001).result == TurnResult.STALE_EPOCH
    assert s.advance(200_000) == Phase.ACTIVE
    assert s.remaining_ms == 220_000


def test_reconnect_recovers_before_5_seconds_not_at_boundary():
    s = make_session()
    s.first_audible(0, verified=True)
    assert s.lose_network(10_000)
    assert s.propose_final(transcript(s), 11_000).result == TurnResult.UNAVAILABLE
    assert s.recover_network(14_999, authenticated=True)
    assert s.phase == Phase.ACTIVE
    s.lose_network(20_000)
    assert not s.recover_network(25_000, authenticated=True)
    assert s.phase == Phase.ENDED_DISCONNECTED
    assert not s.review_allowed


def test_unauthenticated_recovery_not_allowed_and_paused_recovery_stays_paused():
    s = make_session()
    s.first_audible(0, verified=True)
    s.pause(1000)
    s.lose_network(2000)
    assert not s.recover_network(3000, authenticated=False)
    assert s.recover_network(4000, authenticated=True)
    assert s.phase == Phase.PAUSED
    assert s.remaining_ms == 299_000


def test_expiry_blocks_new_turn_and_waits_for_current_bounded_turn():
    s = make_session()
    s.first_audible(0, verified=True)
    a = s.propose_final(transcript(s), 299_900)
    assert a.result == TurnResult.ACCEPTED
    assert s.advance(300_000) == Phase.EXPIRING
    assert s.propose_final(transcript(s, "t2"), 300_001).result == TurnResult.UNAVAILABLE
    assert s.complete_turn("t1", a.response_epoch, 300_002)
    assert s.phase == Phase.EXPIRED
    assert s.review_allowed


def test_early_stop_and_disconnect_never_auto_report():
    s = make_session()
    s.first_audible(0, verified=True)
    assert s.manual_end(100)
    assert not s.review_allowed
    assert s.phase == Phase.ENDED_MANUAL
    assert not s.manual_end(101)
    assert s.propose_final(transcript(s), 102).result == TurnResult.UNAVAILABLE
    s2 = make_session()
    s2.first_audible(0, verified=True)
    assert s2.confirm_disconnect(100)
    assert not s2.review_allowed
    assert not s2.recover_network(200, authenticated=True)


def test_clock_regression_fails_closed():
    s = make_session()
    s.first_audible(2000, verified=True)
    with pytest.raises(ValueError):
        s.advance(1999)


def test_confirmed_interrupt_supersedes_pending_old_epoch():
    s = make_session()
    s.first_audible(0, verified=True)
    old = s.propose_final(transcript(s, "original"), 10)
    assert old.result == TurnResult.ACCEPTED
    assert s.propose_final(
        transcript(s, "barge", overlaps_tutor=True, human_intent_confirmed=False), 20
    ).result == TurnResult.NEEDS_INTENT_CONFIRMATION
    new = s.propose_final(
        transcript(s, "barge", overlaps_tutor=True, human_intent_confirmed=True), 30
    )
    assert new.result == TurnResult.ACCEPTED
    assert new.response_epoch > old.response_epoch
    assert not s.complete_turn("original", old.response_epoch, 40)
    assert s.complete_turn("barge", new.response_epoch, 50)


def test_pause_invalidates_pending_turn_and_output_epoch():
    s = make_session()
    s.first_audible(0, verified=True)
    old = s.propose_final(transcript(s, "old"), 10)
    assert old.result == TurnResult.ACCEPTED
    assert s.pause(20)
    assert not s.complete_turn("old", old.response_epoch, 30)
    assert s.pending_turn_id is None
    assert s.response_epoch > old.response_epoch
    assert s.resume(40)
    assert s.propose_final(transcript(s, "new"), 50).result == TurnResult.ACCEPTED


def test_disconnect_invalidates_pending_response_and_blocks_stale_output():
    s = make_session()
    s.first_audible(0, verified=True)
    old = s.propose_final(transcript(s, "old"), 10)
    assert s.lose_network(20)
    assert s.pending_turn_id is None
    assert not s.complete_turn("old", old.response_epoch, 30)
    assert s.recover_network(100, authenticated=True)
    assert s.propose_final(transcript(s, "new"), 120).result == TurnResult.ACCEPTED


def test_expiry_without_current_turn_clears_output_state_and_allows_visual_review():
    s = make_session()
    s.first_audible(0, verified=True)
    old_epoch = s.response_epoch
    assert s.advance(300_000) == Phase.EXPIRED
    assert s.review_allowed
    assert s.response_epoch > old_epoch
    assert s.pending_turn_id is None
    assert s.propose_final(transcript(s), 300_001).result == TurnResult.UNAVAILABLE
