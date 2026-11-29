"""S04 #35 application boundary: real catalog + domain service + SQLite store.

No HTTP route, shared wiring or fake production principal is involved. The
``VerifiedOwner`` values here are test-created and this file's DB is an
isolated tmp_path SQLite file seeded from the real catalog seed.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.application.review_application import ApplicationReview
from english_learning_api.domain.review import (
    IdempotencyConflictError,
    ReviewSubmissionInput,
    VerifiedOwner,
)
from english_learning_api.domain.vocabulary_catalog import VocabularyCatalogRepository
from english_learning_api.infra.db.catalog_seed import ensure_catalog_seeded
from english_learning_api.infra.db.crud.vocabulary_catalog import (
    SqliteVocabularyCatalogRepository,
)
from english_learning_api.infra.db.models import Base, CatalogWordRow
from english_learning_api.infra.db.review_store import ReviewReceiptRow, SqliteReviewStore
from english_learning_api.shared.exception import (
    InfrastructureException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)

AGENDA = "s04-b1-agenda"
CONFIRM = "s04-b1-confirm"
DEADLINE = "s04-b1-deadline"
UNKNOWN = "s04-b1-not-in-catalog"
KEY_1 = "00000000-0000-4000-8000-000000000001"
KEY_2 = "00000000-0000-4000-8000-000000000002"
KEY_3 = "00000000-0000-4000-8000-000000000003"
KEY_4_UPPER = "00000000-0000-4000-8000-00000000000B"
KEY_4_COMPACT = "0000000000004000800000000000000b"
T0 = datetime(2026, 11, 29, 1, 6, tzinfo=timezone.utc)
LATER = T0 + timedelta(hours=6)


class FixedClock:
    def __init__(self, value: datetime) -> None:
        self.value = value

    def now_utc(self) -> datetime:
        return self.value


class BrokenCatalog:
    """Catalog port that fails, to prove infrastructure error mapping."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_card(self, word_id: str) -> Any:
        from english_learning_api.infra.db.errors import DbApiError

        raise DbApiError("catalog backend failed")

    def query_cards(self, query: Any) -> Any:
        raise AssertionError("query_cards must not be used by review submission")


def _factory(tmp_path: Path) -> sessionmaker[Session]:
    engine = create_engine(f"sqlite:///{tmp_path / 'review-application.db'}", future=True)
    Base.metadata.create_all(
        bind=engine, tables=[ReviewReceiptRow.__table__, CatalogWordRow.__table__]
    )
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with factory() as session:
        ensure_catalog_seeded(session)
    return factory


def _app(
    factory: sessionmaker[Session],
    clock: FixedClock | None = None,
    catalog_factory: Callable[[Session], VocabularyCatalogRepository] = SqliteVocabularyCatalogRepository,
) -> ApplicationReview:
    return ApplicationReview(
        session_factory=factory,
        catalog_repository_factory=catalog_factory,
        store=SqliteReviewStore(factory),
        clock=clock or FixedClock(T0),
    )


def _owner(value: str) -> VerifiedOwner:
    return VerifiedOwner(owner_id=value)


def _submission(
    *, word_id: str = AGENDA, rating: str = "got_it", key: str = KEY_1
) -> ReviewSubmissionInput:
    return ReviewSubmissionInput(word_id=word_id, rating=rating, idempotency_key=key)  # type: ignore[arg-type]


def _review_rows(factory: sessionmaker[Session]) -> list[ReviewReceiptRow]:
    with factory() as session:
        return list(session.scalars(select(ReviewReceiptRow)).all())


# --- real catalog integration --------------------------------------------


def test_known_catalog_word_commits_with_server_utc_dates(tmp_path: Path) -> None:
    result = _app(_factory(tmp_path)).submit(_submission(), owner=_owner("test-verified-A"))

    assert result.outcome == "committed"
    assert result.receipt.word_id == AGENDA
    assert result.receipt.reviewed_at == T0
    assert result.receipt.due_at == T0 + timedelta(days=3)
    assert result.receipt.reviewed_at.utcoffset() == timedelta(0)


def test_unknown_stable_word_id_is_rejected_before_any_write(tmp_path: Path) -> None:
    factory = _factory(tmp_path)

    with pytest.raises(NotFoundException, match="word_id not found in catalog"):
        _app(factory).submit(_submission(word_id=UNKNOWN), owner=_owner("test-verified-A"))

    assert _review_rows(factory) == []


def test_invalid_owner_and_unbounded_read_do_not_mutate(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    app = _app(factory)

    with pytest.raises(UnauthorizedException):
        app.submit(_submission(), owner="browser-tab-id")  # type: ignore[arg-type]
    with pytest.raises(ValidationException, match="limit"):
        app.list_progress(word_ids=(AGENDA,), owner=_owner("test-verified-A"), limit=51)

    assert _review_rows(factory) == []


def test_catalog_infra_failure_maps_to_infrastructure_exception(tmp_path: Path) -> None:
    factory = _factory(tmp_path)

    with pytest.raises(InfrastructureException, match="catalog backend failed"):
        _app(factory, catalog_factory=BrokenCatalog).submit(
            _submission(), owner=_owner("test-verified-A")
        )

    assert _review_rows(factory) == []


# --- replay preservation after catalog ID disappears ----------------------


def _delist(factory: sessionmaker[Session], word_id: str) -> None:
    with factory() as session:
        row = session.get(CatalogWordRow, word_id)
        assert row is not None
        session.delete(row)
        session.commit()


def test_exact_replay_survives_a_deleted_catalog_word(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    owner = _owner("test-verified-A")
    original = _app(factory).submit(_submission(), owner=owner).receipt
    _delist(factory, AGENDA)

    replay = _app(factory, clock=FixedClock(LATER)).submit(_submission(), owner=owner)

    assert replay.outcome == "replayed"
    assert replay.receipt == original
    assert replay.receipt.due_at == T0 + timedelta(days=3)
    assert len(_review_rows(factory)) == 1


def test_conflicting_payload_after_deletion_is_deterministic_and_unmutated(
    tmp_path: Path,
) -> None:
    factory = _factory(tmp_path)
    owner = _owner("test-verified-A")
    original = _app(factory).submit(_submission(), owner=owner).receipt
    _delist(factory, AGENDA)
    late_app = _app(factory, clock=FixedClock(LATER))

    with pytest.raises(IdempotencyConflictError, match="different payload"):
        late_app.submit(_submission(rating="again"), owner=owner)

    assert len(_review_rows(factory)) == 1
    assert _review_rows(factory)[0].rating == original.rating


def test_delisted_word_with_no_prior_review_stays_not_found(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    _delist(factory, AGENDA)

    with pytest.raises(NotFoundException, match="word_id not found in catalog"):
        _app(factory).submit(_submission(), owner=_owner("test-verified-A"))

    assert _review_rows(factory) == []


# --- cross-owner isolation and contract-shaped reads ----------------------


def test_cross_owner_progress_is_isolated(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    app = _app(factory)
    owner_a = _owner("test-verified-A")
    owner_b = _owner("test-verified-B")
    app.submit(_submission(), owner=owner_a)
    app.submit(_submission(word_id=CONFIRM, key=KEY_2, rating="again"), owner=owner_b)

    with pytest.raises(NotFoundException, match="no review found"):
        app.get_progress(AGENDA, owner=owner_b)
    assert [
        row.word_id
        for row in app.list_progress(word_ids=(AGENDA, CONFIRM), owner=owner_b).items
    ] == [CONFIRM]
    assert app.get_progress(AGENDA, owner=owner_a).rating == "got_it"
    a_page = app.list_progress(
        word_ids=(AGENDA, CONFIRM, DEADLINE), owner=owner_a, limit=50
    )
    assert [row.word_id for row in a_page.items] == [AGENDA]
    assert a_page.total == 1


def test_same_key_across_owners_remains_independent(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    app = _app(factory)

    first = app.submit(_submission(), owner=_owner("test-verified-A"))
    second = app.submit(_submission(), owner=_owner("test-verified-B"))

    assert first.outcome == second.outcome == "committed"
    assert len(_review_rows(factory)) == 2


# --- old receipt bug: keyed receipt read after the catalog ID disappears ----


def _two_reviews_then_delist(factory: sessionmaker[Session]):
    """Commit KEY_1 then a later KEY_2 for the same word, then remove the card."""
    owner = _owner("test-verified-A")
    first = _app(factory).submit(
        _submission(rating="got_it", key=KEY_1), owner=owner
    ).receipt
    second = _app(factory, clock=FixedClock(T0 + timedelta(minutes=1))).submit(
        _submission(rating="again", key=KEY_2), owner=owner
    ).receipt
    assert _app(factory).get_progress(AGENDA, owner=owner).rating == "again"
    _delist(factory, AGENDA)
    return owner, first, second


def test_older_exact_key_replays_its_original_receipt_not_current_progress(
    tmp_path: Path,
) -> None:
    factory = _factory(tmp_path)
    owner, first, second = _two_reviews_then_delist(factory)

    replay = _app(factory, clock=FixedClock(LATER)).submit(
        _submission(rating="got_it", key=KEY_1), owner=owner
    )

    assert replay.outcome == "replayed"
    assert replay.receipt == first
    assert replay.receipt != second
    assert replay.receipt.due_at == T0 + timedelta(days=3)
    assert len(_review_rows(factory)) == 2


def test_older_key_with_different_payload_conflicts_without_a_write(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    owner, _first, _second = _two_reviews_then_delist(factory)

    with pytest.raises(IdempotencyConflictError, match="different payload"):
        _app(factory, clock=FixedClock(LATER)).submit(
            _submission(rating="again", key=KEY_1), owner=owner
        )

    assert len(_review_rows(factory)) == 2


def test_another_owner_cannot_use_or_observe_the_older_key(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    _owner_first, _first, _second = _two_reviews_then_delist(factory)

    with pytest.raises(NotFoundException, match="word_id not found in catalog"):
        _app(factory, clock=FixedClock(LATER)).submit(
            _submission(rating="got_it", key=KEY_1), owner=_owner("test-verified-B")
        )

    assert len(_review_rows(factory)) == 2


def test_unused_key_after_delisting_is_not_found_without_a_write(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    owner, _first, _second = _two_reviews_then_delist(factory)

    with pytest.raises(NotFoundException, match="word_id not found in catalog"):
        _app(factory, clock=FixedClock(LATER)).submit(
            _submission(rating="got_it", key=KEY_3), owner=owner
        )

    assert len(_review_rows(factory)) == 2


def test_canonical_spelling_of_older_key_replays_unchanged(tmp_path: Path) -> None:
    factory = _factory(tmp_path)
    owner = _owner("test-verified-A")
    original = _app(factory).submit(
        _submission(rating="got_it", key=KEY_4_UPPER), owner=owner
    ).receipt
    _delist(factory, AGENDA)

    replay = _app(factory, clock=FixedClock(LATER)).submit(
        _submission(rating="got_it", key=KEY_4_COMPACT), owner=owner
    )

    assert replay.outcome == "replayed"
    assert replay.receipt == original
    assert replay.receipt.idempotency_key == "00000000-0000-4000-8000-00000000000b"
    assert len(_review_rows(factory)) == 1
