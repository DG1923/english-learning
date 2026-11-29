"""S09 #86 adapter-level verification for owner-scoped line progress.

Standalone file-backed SQLite: no HTTP, auth or composition-root code. These
tests pin the two invariants that a real Studio revisit/overlap can break:
distinct lines are counted once, and the newest purposeful selection owns the
Resume cursor even when requests arrive out of order. They also exercise the
runtime referential-integrity guard on this adapter's own sessions.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.shadowing_library import LibraryOwner
from english_learning_api.infra.db.models import Base
from english_learning_api.infra.db.shadowing_library_store import (
    SavedVideoRow,
    ShadowingLineProgressRow,
    SqliteShadowingLibraryStore,
)

OWNER = LibraryOwner(owner_id="store-owner")
VIDEO = "6C-xmYnZ_Rc"
T0 = datetime(2026, 11, 29, 1, 0, tzinfo=timezone.utc)


def _factory(tmp_path: Path, name: str = "shadowing-store.db") -> sessionmaker[Session]:
    engine = create_engine(f"sqlite:///{tmp_path / name}", future=True)
    Base.metadata.create_all(
        bind=engine,
        tables=[SavedVideoRow.__table__, ShadowingLineProgressRow.__table__],
    )
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _store(tmp_path: Path) -> tuple[SqliteShadowingLibraryStore, sessionmaker[Session]]:
    factory = _factory(tmp_path)
    return SqliteShadowingLibraryStore(factory), factory


def test_newest_purposeful_selection_wins_over_delayed_older_request(tmp_path: Path) -> None:
    store, _ = _store(tmp_path)
    assert store.save_video(OWNER, VIDEO, T0)[1] is True

    # Line 2 was practiced first; line 5 is the newest purposeful selection.
    assert store.record_line(OWNER, VIDEO, "2", T0 + timedelta(minutes=1))[1] is True
    assert store.record_line(OWNER, VIDEO, "5", T0 + timedelta(minutes=3))[1] is True
    assert store.get_progress(OWNER, VIDEO).last_line_id == "5"

    # A delayed request for the older line 2 arrives after line 5 committed.
    # It is still an exact retry (no new row) and must not rewind the cursor.
    stale = store.record_line(OWNER, VIDEO, "2", T0 + timedelta(minutes=2))
    assert stale[1] is False
    assert store.get_progress(OWNER, VIDEO).last_line_id == "5"

    # Revisiting line 2 with a newer timestamp moves Resume without counting
    # a second line, and further exact retries preserve that decision.
    revisit = store.record_line(OWNER, VIDEO, "2", T0 + timedelta(minutes=4))
    assert revisit[1] is False
    assert store.record_line(OWNER, VIDEO, "2", T0 + timedelta(minutes=5))[1] is False
    summary = store.get_progress(OWNER, VIDEO)
    assert summary.lines_practiced == 2
    assert summary.last_line_id == "2"
    assert store.line_ids(OWNER, VIDEO) == ("2", "5")


def test_runtime_session_enforces_composite_fk_and_cascade(tmp_path: Path) -> None:
    store, factory = _store(tmp_path)
    assert store.save_video(OWNER, VIDEO, T0)[1] is True
    assert store.record_line(OWNER, VIDEO, "1", T0)[1] is True

    with store._session() as session:
        # The invariant is enforced by the adapter's real session, not by a
        # separately configured sqlite3 connection in the test.
        with pytest.raises(IntegrityError):
            session.execute(
                text(
                    "INSERT INTO shadowing_line_progress "
                    "(owner_id, video_id, sentence_id, updated_at) "
                    "VALUES (:owner, :video, '9', :ts)"
                ),
                {"owner": "orphan-owner", "video": VIDEO, "ts": T0},
            )
        session.rollback()
        with pytest.raises(IntegrityError):
            session.execute(
                text(
                    "INSERT INTO shadowing_line_progress "
                    "(owner_id, video_id, sentence_id, updated_at) "
                    "VALUES (:owner, :video, '9', :ts)"
                ),
                {"owner": "other-owner", "video": VIDEO, "ts": T0},
            )
        session.rollback()
        session.execute(
            text("DELETE FROM shadowing_saved_videos WHERE owner_id = :owner AND video_id = :video"),
            {"owner": OWNER.owner_id, "video": VIDEO},
        )
        session.commit()

    assert store.line_ids(OWNER, VIDEO) == ()
    with factory() as session:
        rows = session.scalars(select(ShadowingLineProgressRow)).all()
        assert rows == []
