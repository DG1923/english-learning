from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .datatypes import Base
from .settings import Settings

__all__ = ["build_engine", "create_all", "session_factory_for"]


def build_engine(settings: Settings) -> Engine:
    """Build an engine from an explicit ``Settings`` object.

    The lib never reads the environment itself; the consuming service maps
    env to ``Settings`` and passes it in.
    """
    url = settings.database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, future=True, connect_args=connect_args)


def session_factory_for(engine: Engine) -> sessionmaker[Session]:
    """Build a session factory bound to ``engine``."""
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def create_all(bind: Engine) -> None:
    """Create every table registered on the shared ``Base`` metadata."""
    Base.metadata.create_all(bind=bind)
