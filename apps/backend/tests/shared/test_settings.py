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


def test_root_owns_all_construction() -> None:
    import pathlib

    root = pathlib.Path("src/english_learning_api")
    for rel in [
        "application/voice_application.py",
        "application/xray_application.py",
        "application/translate_application.py",
        "application/ytdlp_application.py",
    ]:
        src = (root / rel).read_text()
        assert "from english_learning_api.infra" not in src, rel
        assert "from english_learning_api.shared.settings.load" not in src, rel


def test_root_wires_translate_default() -> None:
    from english_learning_api.shared.dependencies import get_translate_application

    app = get_translate_application({})
    assert app.default_translator is not None


def test_root_wires_ytdlp_default() -> None:
    from english_learning_api.shared.dependencies import get_ytdlp_application

    app = get_ytdlp_application({})
    assert app.default_fetcher is not None


def test_root_shares_session_targets() -> None:
    from english_learning_api.infra.db import reset_db_engine_for_tests
    from english_learning_api.shared.dependencies import (
        get_voice_application,
        get_xray_application,
    )

    reset_db_engine_for_tests()
    voice_app = get_voice_application({})
    xray_app = get_xray_application({})
    assert voice_app.targets is xray_app.targets
