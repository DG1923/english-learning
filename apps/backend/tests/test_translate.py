from __future__ import annotations

import ast
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from english_learning_api.api.main import create_app
from english_learning_api.application.translate_application import ApplicationTranslate
from english_learning_api.infra.db.crud.sentences import load, save, update_vi
from english_learning_api.infra.db.crud.translations import SqlAlchemyTranslationCache
from english_learning_api.domain.translate import (
    TranslateError,
    translate_en_to_vi,
)
from english_learning_api.domain.translate import ServiceTranslate
from english_learning_api.domain.transcript import Sentence
from english_learning_api.infra.db import reset_db_engine_for_tests


def test_service_translate_uses_ports_not_sqlalchemy() -> None:
    import inspect

    hits: dict[str, str] = {}

    class MemCache:
        def get(self, key: str) -> str | None:
            return hits.get(key)

        def set(
            self,
            key: str,
            *,
            source: str,
            target: str,
            text_en: str,
            text_vi: str,
        ) -> None:
            hits[key] = text_vi

    class Once:
        calls = 0

        def translate(self, text: str, *, source: str, target: str) -> str:
            Once.calls += 1
            return "VI"

    svc = ServiceTranslate(translator=Once(), cache=MemCache())
    assert svc.translate_en_to_vi("Hello") == "VI"
    assert svc.translate_en_to_vi("Hello") == "VI"
    assert Once.calls == 1
    source = inspect.getsource(ServiceTranslate)
    assert "infra" not in source
    assert "requests" not in source


class FakeTranslator:
    def __init__(self, *, fail: bool = False) -> None:
        self.calls: list[tuple[str, str, str]] = []
        self.fail = fail

    def translate(self, text: str, *, source: str, target: str) -> str:
        if self.fail:
            raise RuntimeError("provider down")
        self.calls.append((text, source, target))
        return f"VI:{text}"


def test_translate_calls_provider_once_then_cache() -> None:
    session_factory = reset_db_engine_for_tests()
    translator = FakeTranslator()
    text = "Hello everyone."

    with session_factory() as session:
        cache = SqlAlchemyTranslationCache(session)
        first = translate_en_to_vi(text, cache=cache, translator=translator)
        second = translate_en_to_vi(text, cache=cache, translator=translator)

    assert first == "VI:Hello everyone."
    assert second == "VI:Hello everyone."
    assert len(translator.calls) == 1


def test_translate_rejects_empty() -> None:
    session_factory = reset_db_engine_for_tests()
    translator = FakeTranslator()
    with session_factory() as session:
        cache = SqlAlchemyTranslationCache(session)
        with pytest.raises(TranslateError):
            translate_en_to_vi("   ", cache=cache, translator=translator)
    assert translator.calls == []


def test_translate_rejects_oversize() -> None:
    session_factory = reset_db_engine_for_tests()
    translator = FakeTranslator()
    with session_factory() as session:
        cache = SqlAlchemyTranslationCache(session)
        with pytest.raises(TranslateError):
            translate_en_to_vi(
                "x" * 2001,
                cache=cache,
                translator=translator,
                max_chars=2000,
            )
    assert translator.calls == []


def test_update_sentence_vi_persists() -> None:
    session_factory = reset_db_engine_for_tests()
    with session_factory() as session:
        save(
            session,
            "dQw4w9WgXcQ",
            [Sentence(start_ms=0, end_ms=1000, en="Hello.", vi=None)],
        )
        assert update_vi(session, "dQw4w9WgXcQ", "1", "Xin chào.") is True
        loaded = load(session, "dQw4w9WgXcQ")
    assert loaded is not None
    assert loaded[0].vi == "Xin chào."


def test_get_transcript_module_does_not_use_translator() -> None:
    import english_learning_api.application.ytdlp_application as mod

    source = Path(mod.__file__).read_text(encoding="utf-8").lower()
    assert "translate" not in source
    assert not hasattr(mod, "translate_en_to_vi")


def test_post_translate_api_persists_and_caches(monkeypatch: pytest.MonkeyPatch) -> None:
    session_factory = reset_db_engine_for_tests()
    translator = FakeTranslator()

    with session_factory() as session:
        save(
            session,
            "dQw4w9WgXcQ",
            [Sentence(start_ms=0, end_ms=1000, en="Hello everyone.", vi=None)],
        )

    app = create_app()
    app.state.application_translate = ApplicationTranslate(
        session_factory=session_factory,
        default_translator=translator,
        make_cache=SqlAlchemyTranslationCache,
        on_saved=update_vi,
    )
    client = TestClient(app)
    response = client.post(
        "translate",
        json={
            "text": "Hello everyone.",
            "source": "en",
            "target": "vi",
            "video_id": "dQw4w9WgXcQ",
            "sentence_id": "1",
        },
    )
    assert response.status_code == 200
    assert response.json()["vi"] == "VI:Hello everyone."
    assert len(translator.calls) == 1

    again = client.post(
        "translate",
        json={
            "text": "Hello everyone.",
            "source": "en",
            "target": "vi",
            "video_id": "dQw4w9WgXcQ",
            "sentence_id": "1",
        },
    )
    assert again.status_code == 200
    assert len(translator.calls) == 1

    with session_factory() as session:
        loaded = load(session, "dQw4w9WgXcQ")
    assert loaded is not None
    assert loaded[0].vi == "VI:Hello everyone."


def test_post_translate_invalid_video_id() -> None:
    client = TestClient(create_app())
    response = client.post(
        "translate",
        json={
            "text": "Hello",
            "source": "en",
            "target": "vi",
            "video_id": "bad",
            "sentence_id": "1",
        },
    )
    assert response.status_code == 422


def test_post_translate_provider_error(monkeypatch: pytest.MonkeyPatch) -> None:
    session_factory = reset_db_engine_for_tests()
    translator = FakeTranslator(fail=True)

    app = create_app()
    app.state.application_translate = ApplicationTranslate(
        session_factory=session_factory,
        default_translator=translator,
        make_cache=SqlAlchemyTranslationCache,
        on_saved=update_vi,
    )
    client = TestClient(app)
    response = client.post(
        "translate",
        json={"text": "Hello", "source": "en", "target": "vi"},
    )
    assert response.status_code == 502


def test_post_translate_maps_provider_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    session_factory = reset_db_engine_for_tests()

    class BoomTranslator:
        def translate(self, text: str, *, source: str, target: str) -> str:
            raise Exception("No translation was found using the current translator")

    app = create_app()
    app.state.application_translate = ApplicationTranslate(
        session_factory=session_factory,
        default_translator=BoomTranslator(),
        make_cache=SqlAlchemyTranslationCache,
        on_saved=update_vi,
    )
    client = TestClient(app)
    response = client.post(
        "translate",
        json={"text": "Hello", "source": "en", "target": "vi"},
    )
    assert response.status_code == 502
    assert (
        "translation" in response.json()["detail"].lower()
        or "translator" in response.json()["detail"].lower()
    )


def test_routers_do_not_import_share_db() -> None:
    routers_dir = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "english_learning_api"
        / "api"
        / "routers"
        / "v1"
    )
    for path in routers_dir.glob("*.py"):
        src = path.read_text(encoding="utf-8")
        assert "infra.db" not in src
        assert "english_learning_api.domain" not in src


def test_routers_import_application_only() -> None:
    routers_dir = (
        Path(__file__).resolve().parents[1]
        / "src"
        / "english_learning_api"
        / "api"
        / "routers"
        / "v1"
    )
    for path in routers_dir.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("english_learning_api.domain")
                assert "yt_dlp" not in node.module
                assert "translate_gtx" not in node.module
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert "yt_dlp" not in alias.name
                    assert "translate_gtx" not in alias.name

