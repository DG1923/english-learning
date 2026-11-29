from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.shared.settings.load import load_settings
from .models import Base as ShareBase

try:
    from db import Base as DbBase
except Exception:  # pragma: no cover - db package optional at import time
    DbBase = None

_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = load_settings().database_url or "sqlite:///./english_learning.db"
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, future=True, connect_args=connect_args)
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    get_engine()
    assert _SessionLocal is not None
    return _SessionLocal


def _create_all(bind) -> None:
    # Import registers the additive review, shadowing-library and courses tables.
    from english_learning_api.infra.db import (
        courses_ingestion_store,
        review_store,
        shadowing_library_store,
    )

    ShareBase.metadata.create_all(bind=bind)
    if DbBase is not None:
        DbBase.metadata.create_all(bind=bind)


def init_db_schema() -> None:
    _create_all(bind=get_engine())


def reset_db_engine_for_tests(url: str = "sqlite:///:memory:") -> sessionmaker[Session]:
    global _engine, _SessionLocal
    from sqlalchemy.pool import StaticPool

    connect_args = {"check_same_thread": False}
    engine_kwargs: dict = {"future": True, "connect_args": connect_args}
    if url == "sqlite:///:memory:" or url.startswith("sqlite:///:memory:"):
        engine_kwargs["poolclass"] = StaticPool
    _engine = create_engine(url, **engine_kwargs)
    _create_all(bind=_engine)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _SessionLocal
