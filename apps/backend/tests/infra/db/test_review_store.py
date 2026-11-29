"""S04 #35 durable ReviewStore adapter: isolated FILE-BACKED SQLite tests.

The table is created explicitly on this test's own Base metadata table list;
no shared DB bootstrap, settings, router, dependency or account-deletion code
is touched. ``VerifiedOwner`` values below are test-only principals constructed
in this file; nothing here is production identity or a public API.

These tests exercise the real SQLAlchemy/SQLite adapter. They do NOT test HTTP,
auth verification or the application layer's catalog-reference check.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.review import (
    IdempotencyConflictError,
    InvalidOwnerError,
    InvalidReviewInputError,
    ReviewSubmissionInput,
    VerifiedOwner,
)
from english_learning_api.infra.db.models import Base
from english_learning_api.infra.db.review_store import ReviewReceiptRow, SqliteReviewStore

AGENDA = "s04-b1-agenda"  # stable catalog word_id from catalog_seed.py
CONFIRM = "s04-b1-confirm"
DEADLINE = "s04-b1-deadline"
ALLOCATE = "s04-b2-allocate"
KEY_V4 = "00000000-0000-4000-8000-000000000001"
KEY_V4_UPPER = "00000000-0000-4000-8000-00000000000A"
KEY_V4_COMPACT = "0000000000004000800000000000000a"
KEY_V1 = "00000000-0000-1000-8000-000000000001"
T0 = datetime(2026, 11, 29, 1, 6, tzinfo=timezone.utc)
LATER = T0 + timedelta(hours=6)


def _engine(tmp_path: Path, name: str = "review.db"):
    engine = create_engine(
        f"sqlite:///{tmp_path / name}", connect_args={"timeout": 15}, future=True
    )
    with engine.begin() as conn:
        conn.exec_driver_sql("PRAGMA journal_mode=WAL")
    return engine


def _factory(engine) -> sessionmaker[Session]:
    Base.metadata.create_all(bind=engine, tables=[ReviewReceiptRow.__table__])
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _store(tmp_path: Path, name: str = "review.db") -> tuple[SqliteReviewStore, sessionmaker[Session]]:
    factory = _factory(_engine(tmp_path, name))
    return SqliteReviewStore(factory), factory


def _owner(value: str) -> VerifiedOwner:
    return VerifiedOwner(owner_id=value)


def _row_count(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        return int(session.scalar(select(func.count()).select_from(ReviewReceiptRow)) or 0)


def _commit(
    store: SqliteReviewStore,
    owner: VerifiedOwner,
    *,
    word_id: str = AGENDA,
    rating: str = "got_it",
    key: str = KEY_V4,
    reviewed_at: datetime = T0,
    due_at: datetime | None = None,
):
    return store.commit(
        owner=owner,
        word_id=word_id,
        rating=rating,  # type: ignore[arg-type]
        idempotency_key=key,
        reviewed_at=reviewed_at,
        due_at=due_at if due_at is not None else reviewed_at + timedelta(days=3),
    )


# --- first write / atomicity ---------------------------------------------


def test_first_write_is_an_atomic_commit_visible_to_a_fresh_session(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    factory = _factory(engine)
    store = SqliteReviewStore(factory)

    result = _commit(store, _owner("test-verified-owner-A"))

    assert result.outcome == "committed"
    assert _row_count(factory) == 1
    with factory() as session:
        row = session.scalar(select(ReviewReceiptRow))
        assert row is not None
        assert (row.word_id, row.rating, row.idempotency_key) == (AGENDA, "got_it", KEY_V4)


def test_failed_conflicting_insert_rolls_back_without_a_partial_row(tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    factory = _factory(engine)
    store = SqliteReviewStore(factory)
    owner = _owner("test-verified-owner-A")
    original = _commit(store, owner).receipt

    with pytest.raises(IdempotencyConflictError):
        _commit(store, owner, rating="again")

    assert _row_count(factory) == 1
    assert store.get_current(owner, AGENDA) == original


# --- idempotency ---------------------------------------------------------


def test_exact_retry_returns_original_timestamps_and_writes_no_second_row(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    first = _commit(store, owner, reviewed_at=T0).receipt

    replay = _commit(store, owner, reviewed_at=LATER)

    assert replay.outcome == "replayed"
    assert replay.receipt == first
    assert replay.receipt.due_at == T0 + timedelta(days=3)
    assert _row_count(factory) == 1


@pytest.mark.parametrize(
    "change",
    [{"rating": "again"}, {"word_id": CONFIRM}],
)
def test_conflicting_payload_is_deterministic_and_leaves_state_unchanged(
    tmp_path: Path, change: dict[str, Any]
) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    original = _commit(store, owner).receipt

    with pytest.raises(IdempotencyConflictError, match="different payload") as exc:
        _commit(store, owner, **change)

    assert str(exc.value) == "idempotency_key already used with different payload"
    assert store.get_current(owner, AGENDA) == original
    assert _row_count(factory) == 1


def test_same_key_is_independent_across_owners(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner_a = _owner("test-verified-owner-A")
    owner_b = _owner("test-verified-owner-B")

    first = _commit(store, owner_a)
    second = _commit(store, owner_b, rating="again")

    assert first.outcome == second.outcome == "committed"
    assert first.receipt.idempotency_key == second.receipt.idempotency_key == KEY_V4
    assert store.get_current(owner_a, AGENDA).rating == "got_it"
    assert store.get_current(owner_b, AGENDA).rating == "again"
    assert _row_count(factory) == 2


# --- canonical UUID ------------------------------------------------------


def test_domain_validator_returns_canonical_uuid_v4_string() -> None:
    submission = ReviewSubmissionInput(
        word_id=AGENDA, rating="got_it", idempotency_key=KEY_V4_UPPER  # type: ignore[arg-type]
    )

    assert submission.idempotency_key == "00000000-0000-4000-8000-00000000000a"


def test_uppercase_and_compact_spellings_cannot_duplicate_one_logical_key(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    first = _commit(store, owner, key=KEY_V4_UPPER).receipt

    replay = _commit(store, owner, key=KEY_V4_COMPACT, reviewed_at=LATER)

    assert replay.outcome == "replayed"
    assert replay.receipt == first
    assert replay.receipt.idempotency_key == "00000000-0000-4000-8000-00000000000a"
    assert _row_count(factory) == 1


@pytest.mark.parametrize("bad_key", ["not-a-uuid", KEY_V1])
def test_non_v4_or_malformed_key_is_rejected_before_any_write(
    tmp_path: Path, bad_key: str
) -> None:
    store, factory = _store(tmp_path)

    with pytest.raises(InvalidReviewInputError, match="UUID v4"):
        _commit(store, _owner("test-verified-owner-A"), key=bad_key)
    with pytest.raises(ValidationError):
        ReviewSubmissionInput(
            word_id=AGENDA, rating="got_it", idempotency_key=bad_key  # type: ignore[arg-type]
        )
    assert _row_count(factory) == 0


# --- persistence / reads / UTC -------------------------------------------


def test_receipt_persists_across_engine_and_session_restart(tmp_path: Path) -> None:
    first_engine = _engine(tmp_path, "review.db")
    first_factory = _factory(first_engine)
    owner = _owner("test-verified-owner-A")
    original = _commit(SqliteReviewStore(first_factory), owner).receipt
    first_engine.dispose()

    restarted_engine = _engine(tmp_path, "review.db")
    restarted_factory = _factory(restarted_engine)
    restarted_store = SqliteReviewStore(restarted_factory)

    assert restarted_store.get_current(owner, AGENDA) == original
    assert _commit(restarted_store, owner).outcome == "replayed"
    assert _row_count(restarted_factory) == 1
    restarted_engine.dispose()


def test_current_read_is_owner_scoped_and_non_disclosing(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner_a = _owner("test-verified-owner-A")
    owner_b = _owner("test-verified-owner-B")
    _commit(store, owner_a, rating="got_it")
    _commit(store, owner_b, rating="again")

    assert store.get_current(owner_a, AGENDA).rating == "got_it"
    assert store.get_current(owner_b, AGENDA).rating == "again"
    assert store.get_current(_owner("test-verified-owner-C"), AGENDA) is None


def test_paginated_list_is_owner_scoped_bounded_and_in_request_order(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner_a = _owner("test-verified-owner-A")
    owner_b = _owner("test-verified-owner-B")
    _commit(store, owner_a, word_id=AGENDA, key=KEY_V4)
    _commit(
        store,
        owner_a,
        word_id=CONFIRM,
        key="00000000-0000-4000-8000-000000000002",
    )
    _commit(
        store,
        owner_a,
        word_id=DEADLINE,
        key="00000000-0000-4000-8000-000000000003",
    )
    _commit(store, owner_b, word_id=CONFIRM, key="00000000-0000-4000-8000-000000000004")

    items, total = store.list_current(
        owner_a, word_ids=(DEADLINE, AGENDA, CONFIRM, ALLOCATE), limit=2
    )

    assert [row.word_id for row in items] == [DEADLINE, AGENDA]
    assert total == 3
    b_items, b_total = store.list_current(owner_b, word_ids=(AGENDA, CONFIRM), limit=10)
    assert [row.word_id for row in b_items] == [CONFIRM]
    assert b_total == 1


def test_utc_round_trip_preserves_aware_utc_timestamps(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    _commit(store, owner, reviewed_at=T0).receipt

    receipt = store.get_current(owner, AGENDA)

    assert receipt is not None
    assert receipt.reviewed_at.tzinfo is not None
    assert receipt.reviewed_at.utcoffset() == timedelta(0)
    assert receipt.reviewed_at == T0
    assert receipt.due_at == T0 + timedelta(days=3)


def test_offset_aware_timestamps_are_normalized_to_utc(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    local = T0.astimezone(timezone(timedelta(hours=7)))

    _commit(store, owner, reviewed_at=local)

    receipt = store.get_current(owner, AGENDA)
    assert receipt is not None
    assert receipt.reviewed_at == T0
    assert receipt.reviewed_at.utcoffset() == timedelta(0)


def test_naive_timestamp_is_rejected_before_any_write(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)

    with pytest.raises(InvalidReviewInputError, match="UTC"):
        _commit(store, _owner("test-verified-owner-A"), reviewed_at=T0.replace(tzinfo=None))
    assert _row_count(factory) == 0


# --- boundaries ----------------------------------------------------------


def test_adapter_rejects_raw_string_identity(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)

    with pytest.raises(InvalidOwnerError):
        store.get_current("browser-tab-id", AGENDA)  # type: ignore[arg-type]


def test_catalog_reference_check_is_not_duplicated_in_the_adapter(tmp_path: Path) -> None:
    """Opaque word_ids are the adapter's concern; catalog validity belongs to the future application."""
    store, factory = _store(tmp_path)

    result = _commit(store, _owner("test-verified-owner-A"), word_id="opaque-unknown-word-id")

    assert result.outcome == "committed"


def test_concurrent_exact_duplicates_converge_to_one_row(tmp_path: Path) -> None:
    """Real threads/engines: the composite UNIQUE key decides the winner."""
    engine_a = _engine(tmp_path, "review.db")
    engine_b = _engine(tmp_path, "review.db")
    factory_a = _factory(engine_a)
    factory_b = _factory(engine_b)
    owner = _owner("test-verified-owner-A")
    barrier = Barrier(2)

    def submit(factory: sessionmaker[Session]):
        barrier.wait()
        return _commit(SqliteReviewStore(factory), owner)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, (factory_a, factory_b)))

    assert {result.outcome for result in results} == {"committed", "replayed"}
    assert results[0].receipt == results[1].receipt
    assert _row_count(factory_a) == 1
    engine_a.dispose()
    engine_b.dispose()


# --- internal owner+key receipt read --------------------------------------


def test_get_receipt_returns_original_keyed_receipt_not_current_progress(
    tmp_path: Path,
) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    first = _commit(store, owner, key=KEY_V4, rating="got_it").receipt
    second = _commit(store, owner, key=KEY_V4_UPPER, rating="again").receipt

    assert store.get_receipt(owner, KEY_V4) == first
    assert store.get_receipt(owner, KEY_V4_UPPER) == second
    assert store.get_receipt(owner, KEY_V4_COMPACT) == second
    assert _row_count(factory) == 2


def test_get_receipt_is_owner_scoped_and_never_discloses_key_existence(
    tmp_path: Path,
) -> None:
    store, factory = _store(tmp_path)
    owner = _owner("test-verified-owner-A")
    _commit(store, owner)

    assert store.get_receipt(_owner("test-verified-owner-B"), KEY_V4) is None
    assert store.get_receipt(owner, "00000000-0000-4000-8000-0000000000ff") is None
    with pytest.raises(InvalidOwnerError):
        store.get_receipt("browser-tab-id", KEY_V4)  # type: ignore[arg-type]
    assert _row_count(factory) == 1
