from sqlalchemy.orm import DeclarativeBase

from db.models import GrammarHabit, PronunciationRedflag, Session, VocabCard


def test_voice_agent_models_are_declarative_classes() -> None:
    for model in (VocabCard, GrammarHabit, PronunciationRedflag, Session):
        assert issubclass(model, DeclarativeBase), model
        assert model.__table__.name
