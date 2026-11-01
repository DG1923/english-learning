from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from db import service as _db
from db import Settings as _DbSettings
from english_learning_api.shared.settings.load import load_settings

_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        url = load_settings().get("database", {}).get(
            "url", "sqlite:///./english_learning.db"
        )
        _engine = _db.build_engine(_DbSettings(database_url=url, echo=False))
        _SessionLocal = _db.session_factory_for(_engine)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    get_engine()
    assert _SessionLocal is not None
    return _SessionLocal


def _create_all(bind) -> None:
    _db.create_all(bind=bind)


def init_db_schema() -> None:
    _create_all(bind=get_engine())


def reset_db_engine_for_tests(url: str = "sqlite:///:memory:") -> sessionmaker[Session]:
    global _engine, _SessionLocal
    from sqlalchemy.pool import StaticPool

    if url == "sqlite:///:memory:" or url.startswith("sqlite:///:memory:"):
        from sqlalchemy import create_engine

        connect_args = {"check_same_thread": False}
        _engine = create_engine(
            url, future=True, connect_args=connect_args, poolclass=StaticPool
        )
    else:
        _engine = _db.build_engine(_DbSettings(database_url=url, echo=False))
    _create_all(bind=_engine)
    _SessionLocal = _db.session_factory_for(_engine)
    return _SessionLocal
