from __future__ import annotations


def test_session_targets_roundtrip() -> None:
    from english_learning_api.domain.voice.ports import InMemorySessionTargets

    t = InMemorySessionTargets()
    t.set("s", ("hello",))
    assert t.get("s") == ("hello",)
    t.pop("s")
    assert t.get("s") == ()


def test_voice_typed_seam() -> None:
    from english_learning_api.application.voice_application import ApplicationVoice

    hints = ApplicationVoice.__dataclass_fields__["tts"].type
    assert "Any" not in str(hints), f"tts seam is Any-typed: {hints}"


def test_xray_does_not_import_voice_private() -> None:
    import pathlib

    src = pathlib.Path(
        "src/english_learning_api/application/xray_application.py"
    ).read_text()
    assert "_SESSION_TARGETS" not in src


def test_voice_exposes_last_audio() -> None:
    from english_learning_api.application.voice_application import ApplicationVoice

    assert hasattr(ApplicationVoice, "get_last_audio")
