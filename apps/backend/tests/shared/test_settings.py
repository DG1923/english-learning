from __future__ import annotations

from english_learning_api.shared.base_model import BaseModel
from english_learning_api.shared.exception import ValidationException
from english_learning_api.shared.settings import Settings
from english_learning_api.shared.utils import get_logger


def test_settings_instantiates_with_defaults() -> None:
    settings = Settings()
    assert settings is not None
    assert settings.transcript.max_chars == 140


def test_base_model_subclasses_pydantic() -> None:
    import pydantic

    assert issubclass(BaseModel, pydantic.BaseModel)


def test_validation_exception_carries_message() -> None:
    exc = ValidationException("boom")
    assert str(exc) == "boom"


def test_get_logger_returns_logger() -> None:
    import logging

    logger = get_logger("test")
    assert isinstance(logger, logging.Logger)
