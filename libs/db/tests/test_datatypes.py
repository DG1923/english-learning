from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase

from db import GrammarHabit, PronunciationRedflag, Session, VocabCard


def test_models_are_declarative_classes() -> None:
    for model in (VocabCard, GrammarHabit, PronunciationRedflag, Session):
        assert issubclass(model, DeclarativeBase), model
        assert model.__table__.name


def test_public_surface_has_all() -> None:
    import db

    assert "VocabCard" in db.__all__
    assert "Base" in db.__all__