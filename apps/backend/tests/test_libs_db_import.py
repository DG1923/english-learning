from sqlalchemy.orm import DeclarativeBase

from db import GrammarHabit, PronunciationRedflag, Session, VocabCard


def test_voice_agent_models_are_declarative_classes() -> None:
    for model in (VocabCard, GrammarHabit, PronunciationRedflag, Session):
        assert issubclass(model, DeclarativeBase), model
        assert model.__table__.name


def test_single_base() -> None:
    from english_learning_api.infra.db.models import Base as InfraBase
    from db import Base as DbBase

    assert InfraBase is DbBase


def test_no_silent_db_guards() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "src" / "english_learning_api"
    for rel in [
        "infra/db/db.py",
        "infra/memory/memory_sqlite.py",
        "application/voice_application.py",
        "application/xray_application.py",
    ]:
        src = (root / rel).read_text(encoding="utf-8")
        assert "DbBase = None" not in src, rel
        assert "SessionRow = None" not in src, rel


def test_db_service_owns_session_interface() -> None:
    from db import service

    assert callable(getattr(service, "create_all", None))
    assert callable(getattr(service, "build_engine", None))
