"""#72 — file-backed SQLite concurrency checks for single-use identity writes.

These exercise real threads and a real on-disk SQLite database (not in-memory
StaticPool) so SELECT-then-write races are observable. No auth bypass, no
network, no provider calls.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from english_learning_api.infra.db.models import Base, IdentityOwnerRow
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.shared.exception.exceptions import UnauthorizedException

T = TypeVar("T")

ISSUER = "http://127.0.0.1:8001"


@pytest.fixture
def store(tmp_path) -> SqlAlchemyIdentityStore:  # type: ignore[no-untyped-def]
    engine = create_engine(
        f"sqlite:///{tmp_path / 'identity-race.sqlite3'}",
        connect_args={"check_same_thread": False, "timeout": 30},
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    yield SqlAlchemyIdentityStore(factory)  # type: ignore[misc]
    engine.dispose()


def _race(work: Callable[[], T], count: int = 2) -> list[tuple[str, T | Exception]]:
    barrier = threading.Barrier(count)

    def wrapped() -> T:
        barrier.wait(timeout=15)
        return work()

    outcomes: list[tuple[str, T | Exception]] = []
    with ThreadPoolExecutor(max_workers=count) as pool:
        futures = [pool.submit(wrapped) for _ in range(count)]
        for future in futures:
            try:
                outcomes.append(("ok", future.result(timeout=30)))
            except Exception as exc:  # noqa: BLE001 - collected as an outcome
                outcomes.append(("err", exc))
    return outcomes


def test_pending_login_is_consumed_by_exactly_one_request(
    store: SqlAlchemyIdentityStore,
) -> None:
    now = 1_700_000_000
    store.create_pending("h", "state", "nonce", "verifier", ttl=60, now=now)
    outcomes = _race(lambda: store.consume_pending("h", now))
    winners = [value for kind, value in outcomes if kind == "ok"]
    losers = [value for kind, value in outcomes if kind == "err"]
    assert len(winners) == 1
    assert winners[0].state == "state"
    assert len(losers) == 1
    assert isinstance(losers[0], UnauthorizedException)
    with pytest.raises(UnauthorizedException):
        store.consume_pending("h", now)


def test_concurrent_rotation_has_one_winner_and_replaces_the_token(
    store: SqlAlchemyIdentityStore,
) -> None:
    now = 1_700_000_000
    owner = store.resolve_owner(ISSUER, "subject-rotate")
    old_token = store.create_session(owner, ISSUER, "subject-rotate", ttl=300, now=now)
    outcomes = _race(lambda: store.rotate_session(old_token, now, ttl=300))
    rotated = [value for kind, value in outcomes if kind == "ok" and value is not None]
    no_winner = [value for kind, value in outcomes if kind == "ok" and value is None]
    assert len(rotated) == 1
    assert len(no_winner) == 1
    assert store.get_session(old_token, now) is None
    assert store.get_session(str(rotated[0]), now) is not None


def test_revoke_and_rotate_never_both_succeed(
    store: SqlAlchemyIdentityStore,
) -> None:
    now = 1_700_000_000
    owner = store.resolve_owner(ISSUER, "subject-order")
    token = store.create_session(owner, ISSUER, "subject-order", ttl=300, now=now)
    barrier = threading.Barrier(2)

    def revoke() -> bool:
        barrier.wait(timeout=15)
        return store.revoke_session(token, now)

    def rotate() -> str | None:
        barrier.wait(timeout=15)
        return store.rotate_session(token, now, ttl=300)

    with ThreadPoolExecutor(max_workers=2) as pool:
        revoked = pool.submit(revoke)
        rotated = pool.submit(rotate)
        revoke_result = revoked.result(timeout=30)
        rotate_result = rotated.result(timeout=30)

    assert not (revoke_result and rotate_result)
    if revoke_result:
        assert rotate_result is None
    else:
        assert rotate_result is not None
        assert store.get_session(rotate_result, now) is not None
    assert store.get_session(token, now) is None


def test_concurrent_first_owner_resolution_converges(
    store: SqlAlchemyIdentityStore,
) -> None:
    outcomes = _race(lambda: store.resolve_owner(ISSUER, "shared-subject"), count=4)
    owners = [value for kind, value in outcomes if kind == "ok"]
    assert len(owners) == 4
    assert len(set(owners)) == 1
    assert all(str(owner).startswith("own_") for owner in owners)
    engine = store._factory.kw["bind"]
    with engine.connect() as connection:
        count = connection.execute(
            select(func.count()).select_from(IdentityOwnerRow)
        ).scalar_one()
    assert count == 1
