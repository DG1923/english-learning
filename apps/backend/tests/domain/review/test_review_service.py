"""S04 #35 review domain contract: RED-first, deterministic, no DB or HTTP.

Owner is an explicitly injected ``VerifiedOwner`` value object produced by a
verified credential (#72). These tests use local fakes only: they prove domain
behaviour, not DB atomicity, HTTP status mapping, or end-to-end isolation.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

import pytest
from pydantic import ValidationError

from english_learning_api.domain.review import (
    MAX_PROGRESS_LOOKUP_LIMIT,
    REVIEW_INTERVALS,
    IdempotencyConflictError,
    InvalidOwnerError,
    InvalidReviewInputError,
    ReviewCommitResult,
    ReviewNotFoundError,
    ReviewReceipt,
    ReviewService,
    ReviewStore,
    ReviewSubmissionInput,
    VerifiedOwner,
)

AGENDA = "s04-b1-agenda"  # stable catalog word_id from catalog_seed.py
CONFIRM = "s04-b1-confirm"
DEADLINE = "s04-b1-deadline"
KEY_1 = "00000000-0000-4000-8000-000000000001"
KEY_2 = "00000000-0000-4000-8000-000000000002"
T0 = datetime(2026, 11, 29, 1, 6, tzinfo=timezone.utc)


class FixedClock:
    """Injected UTC clock; deterministic, no wall-clock reads."""

    def __init__(self, value: datetime) -> None:
        self.value = value

    def now_utc(self) -> datetime:
        return self.value


class NaiveClock:
    def now_utc(self) -> datetime:
        return datetime(2026, 11, 29, 1, 6)


class FakeReviewStore:
    """In-memory stand-in for the narrow ``ReviewStore`` port.

    Retains an append-only event list plus per-key receipts and per-owner
    current rows. It models the port's logical rules; it does NOT prove DB
    transaction or concurrency behaviour.
    """

    def __init__(self) -> None:
        self._receipts: dict[tuple[str, str], ReviewReceipt] = {}
        self._current: dict[tuple[str, str], ReviewReceipt] = {}
        self._events: list[ReviewReceipt] = []

    @property
    def events(self) -> tuple[ReviewReceipt, ...]:
        return tuple(self._events)

    def get_current(self, owner: VerifiedOwner, word_id: str) -> ReviewReceipt | None:
        return self._current.get((owner.owner_id, word_id))

    def get_receipt(self, owner: VerifiedOwner, idempotency_key: str) -> ReviewReceipt | None:
        return self._receipts.get((owner.owner_id, idempotency_key))

    def list_current(
        self, owner: VerifiedOwner, word_ids: Sequence[str], limit: int
    ) -> tuple[tuple[ReviewReceipt, ...], int]:
        rows = [
            self._current[(owner.owner_id, word_id)]
            for word_id in word_ids
            if (owner.owner_id, word_id) in self._current
        ]
        return tuple(rows[:limit]), len(rows)

    def commit(
        self,
        *,
        owner: VerifiedOwner,
        word_id: str,
        rating: str,
        idempotency_key: str,
        reviewed_at: datetime,
        due_at: datetime,
    ) -> ReviewCommitResult:
        key = (owner.owner_id, idempotency_key)
        existing = self._receipts.get(key)
        if existing is not None:
            if (existing.word_id, existing.rating) != (word_id, rating):
                raise IdempotencyConflictError("idempotency_key already used with different payload")
            return ReviewCommitResult(outcome="replayed", receipt=existing)

        receipt = ReviewReceipt(
            word_id=word_id,
            rating=rating,  # type: ignore[arg-type]
            reviewed_at=reviewed_at,
            due_at=due_at,
            idempotency_key=idempotency_key,
        )
        self._receipts[key] = receipt
        self._current[(owner.owner_id, word_id)] = receipt
        self._events.append(receipt)
        return ReviewCommitResult(outcome="committed", receipt=receipt)


def _service(clock: FixedClock | None = None, store: FakeReviewStore | None = None) -> ReviewService:
    return ReviewService(store=store or FakeReviewStore(), clock=clock or FixedClock(T0))


def _owner(value: str) -> VerifiedOwner:
    return VerifiedOwner(owner_id=value)


def _submission(
    *, word_id: str = AGENDA, rating: str = "got_it", key: str = KEY_1
) -> ReviewSubmissionInput:
    return ReviewSubmissionInput(word_id=word_id, rating=rating, idempotency_key=key)  # type: ignore[arg-type]


# --- scheduling defaults -------------------------------------------------


def test_first_got_it_submission_commits_with_server_utc_dates() -> None:
    result = _service().process(_submission(rating="got_it"), owner=_owner("owner-A"))

    assert result.outcome == "committed"
    assert result.receipt.reviewed_at == T0
    assert result.receipt.due_at == T0 + timedelta(days=3)


def test_again_uses_ten_minute_default_interval() -> None:
    result = _service().process(_submission(rating="again"), owner=_owner("owner-A"))

    assert result.receipt.due_at == T0 + timedelta(minutes=10)


def test_interval_defaults_are_documented_fixed_values_not_adaptive() -> None:
    assert REVIEW_INTERVALS["again"] == timedelta(minutes=10)
    assert REVIEW_INTERVALS["got_it"] == timedelta(days=3)
    assert set(REVIEW_INTERVALS) == {"again", "got_it"}


# --- idempotency ---------------------------------------------------------


def test_exact_retry_returns_original_dates_and_writes_no_second_event() -> None:
    store = FakeReviewStore()
    later = FixedClock(T0 + timedelta(hours=6))
    first = _service(FixedClock(T0), store).process(_submission(), owner=_owner("owner-A"))
    retry = _service(later, store).process(_submission(), owner=_owner("owner-A"))

    assert retry.outcome == "replayed"
    assert retry.receipt == first.receipt
    assert retry.receipt.due_at == T0 + timedelta(days=3)
    assert len(store.events) == 1


def test_same_key_with_different_rating_conflicts_without_mutating_state() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    owner = _owner("owner-A")
    svc.process(_submission(rating="got_it"), owner=owner)

    with pytest.raises(IdempotencyConflictError):
        svc.process(_submission(rating="again"), owner=owner)

    assert store.events[0].rating == "got_it"
    assert len(store.events) == 1


def test_same_key_with_different_word_conflicts() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    owner = _owner("owner-A")
    svc.process(_submission(word_id=AGENDA), owner=owner)

    with pytest.raises(IdempotencyConflictError):
        svc.process(_submission(word_id=CONFIRM), owner=owner)

    assert store.events[0].word_id == AGENDA
    assert len(store.events) == 1


def test_same_key_value_is_independent_across_verified_owners() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    owner_a = _owner("owner-A")
    owner_b = _owner("owner-B")
    payload = _submission(key=KEY_1)

    first = svc.process(payload, owner=owner_a)
    second = svc.process(payload, owner=owner_b)

    assert first.outcome == "committed"
    assert second.outcome == "committed"
    assert first.receipt.idempotency_key == second.receipt.idempotency_key == KEY_1
    assert len(store.events) == 2


# --- owner-scoped current reads ------------------------------------------


def test_current_read_returns_only_the_injected_owners_record() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    owner_a = _owner("owner-A")
    owner_b = _owner("owner-B")
    svc.process(_submission(rating="got_it"), owner=owner_a)
    svc.process(_submission(rating="again"), owner=owner_b)

    assert svc.get_progress(owner_a, AGENDA).rating == "got_it"
    assert svc.get_progress(owner_b, AGENDA).rating == "again"


def test_other_owner_cannot_read_a_word_and_gets_non_disclosing_not_found() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    svc.process(_submission(), owner=_owner("owner-A"))

    with pytest.raises(ReviewNotFoundError) as exc:
        svc.get_progress(_owner("owner-B"), AGENDA)

    assert "no review found" in str(exc.value)


def test_current_read_stays_stable_after_clock_advances() -> None:
    store = FakeReviewStore()
    original = _service(FixedClock(T0), store).process(_submission(), owner=_owner("owner-A"))
    later_svc = _service(FixedClock(T0 + timedelta(days=1)), store)

    current = later_svc.get_progress(_owner("owner-A"), AGENDA)

    assert current.reviewed_at == original.receipt.reviewed_at
    assert current.due_at == original.receipt.due_at


def test_bounded_list_is_owner_scoped_and_omits_unreviewed_words() -> None:
    store = FakeReviewStore()
    svc = _service(store=store)
    owner_a = _owner("owner-A")
    svc.process(_submission(word_id=AGENDA, key=KEY_1), owner=owner_a)
    svc.process(_submission(word_id=CONFIRM, key=KEY_2), owner=_owner("owner-B"))

    page = svc.list_progress(
        owner_a, word_ids=(AGENDA, CONFIRM, DEADLINE), limit=MAX_PROGRESS_LOOKUP_LIMIT
    )

    assert [row.word_id for row in page.items] == [AGENDA]
    assert page.total == 1
    assert page.limit == MAX_PROGRESS_LOOKUP_LIMIT


def test_bounded_list_rejects_limit_outside_contract_bounds() -> None:
    svc = _service()
    owner = _owner("owner-A")

    with pytest.raises(InvalidReviewInputError):
        svc.list_progress(owner, word_ids=(AGENDA,), limit=MAX_PROGRESS_LOOKUP_LIMIT + 1)
    with pytest.raises(InvalidReviewInputError):
        svc.list_progress(owner, word_ids=(AGENDA,), limit=0)


# --- fail-closed owner and input handling --------------------------------


@pytest.mark.parametrize("raw_owner", ["owner-A", "browser-tab-id", "s04-b1-agenda", "default"])
def test_raw_string_identity_is_never_accepted_as_a_verified_owner(raw_owner: str) -> None:
    store = FakeReviewStore()
    svc = _service(store=store)

    with pytest.raises(InvalidOwnerError):
        svc.process(_submission(), owner=raw_owner)  # type: ignore[arg-type]
    with pytest.raises(InvalidOwnerError):
        svc.get_progress(raw_owner, AGENDA)  # type: ignore[arg-type]
    with pytest.raises(InvalidOwnerError):
        svc.list_progress(raw_owner, word_ids=(AGENDA,), limit=10)  # type: ignore[arg-type]
    assert store.events == ()


@pytest.mark.parametrize("forbidden", ["user_id", "owner", "subject", "account_id"])
def test_caller_supplied_owner_fields_are_rejected_by_the_input_contract(forbidden: str) -> None:
    with pytest.raises(ValidationError):
        ReviewSubmissionInput(
            word_id=AGENDA,
            rating="got_it",  # type: ignore[arg-type]
            idempotency_key=KEY_1,
            **{forbidden: "caller-claimed-owner"},
        )


@pytest.mark.parametrize("bad_key", ["not-a-uuid", "00000000-0000-1000-8000-000000000001"])
def test_idempotency_key_must_be_uuid_v4(bad_key: str) -> None:
    with pytest.raises(ValidationError):
        _submission(key=bad_key)


def test_rating_must_be_exactly_one_of_the_two_documented_values() -> None:
    with pytest.raises(ValidationError):
        _submission(rating="perfect")  # type: ignore[arg-type]


def test_word_id_must_be_non_blank() -> None:
    with pytest.raises(ValidationError):
        _submission(word_id="   ")


def test_clock_must_return_timezone_aware_utc() -> None:
    svc = ReviewService(store=FakeReviewStore(), clock=NaiveClock())  # type: ignore[arg-type]

    with pytest.raises(InvalidReviewInputError):
        svc.process(_submission(), owner=_owner("owner-A"))


# --- port contract documentation (future adapter requirements) -----------


def test_review_store_port_declares_atomic_owner_scoped_transaction() -> None:
    doc = ((ReviewStore.__doc__ or "") + (ReviewStore.commit.__doc__ or "")).lower()

    assert "atomic" in doc
    assert "unique" in doc
    assert "owner" in doc
    assert "replay" in doc
    assert "conflict" in doc


def test_review_store_port_declares_receipt_retention_and_deletion_lifecycle() -> None:
    doc = ((ReviewStore.__doc__ or "") + (ReviewStore.commit.__doc__ or "")).lower()

    assert "retention" in doc
    assert "deletion" in doc
    assert "tombstone" in doc
    assert "replay" in doc
