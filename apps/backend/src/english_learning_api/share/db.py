from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.settings.load import load_settings
from english_learning_api.share.models import Base

_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = load_settings().get("database", {}).get(
            "url", "sqlite:///./english_learning.db"
        )
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        _engine = create_engine(url, future=True, connect_args=connect_args)
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    get_engine()
    assert _SessionLocal is not None
    return _SessionLocal


def init_db_schema() -> None:
    Base.metadata.create_all(bind=get_engine())


def reset_db_engine_for_tests(url: str = "sqlite:///:memory:") -> sessionmaker[Session]:
    global _engine, _SessionLocal
    from sqlalchemy.pool import StaticPool

    connect_args = {"check_same_thread": False}
    engine_kwargs: dict = {"future": True, "connect_args": connect_args}
    if url == "sqlite:///:memory:" or url.startswith("sqlite:///:memory:"):
        engine_kwargs["poolclass"] = StaticPool
    _engine = create_engine(url, **engine_kwargs)
    Base.metadata.create_all(bind=_engine)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)
    return _SessionLocal
