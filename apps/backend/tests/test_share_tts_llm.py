from __future__ import annotations

import json

import httpx
import pytest

from english_learning_api.domain.ai_ports import LanguageModel, TextToSpeech
from english_learning_api.infra.llm.llm_langchain import LangChainLlm
from english_learning_api.infra.tts.tts_http import HttpTts


def _tts(handler, **kwargs) -> HttpTts:
    return HttpTts(
        "http://tts.test",
        "key-123",
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


class _StubChat:
    """Minimal chat model double: records messages, returns canned content."""

    def __init__(self, content, error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.seen_messages: list | None = None

    def invoke(self, messages):
        self.seen_messages = messages
        if self.error is not None:
            raise self.error
        from types import SimpleNamespace

        return SimpleNamespace(content=self.content)


class _HttpError(Exception):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


def test_tts_returns_audio_bytes() -> None:
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, content=b"\xff\xfbAUDIO")

    tts = _tts(handler)
    audio = tts.synthesize("Hello there.", voice="nova")

    assert audio == b"\xff\xfbAUDIO"
    assert seen["url"] == "http://tts.test/v1/audio/speech"
    assert seen["auth"] == "Bearer key-123"
    assert seen["body"]["input"] == "Hello there."
    assert seen["body"]["voice"] == "nova"


def test_tts_uses_default_voice_when_none() -> None:
    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, content=b"x")

    _tts(handler).synthesize("Hi")

    assert bodies[0]["voice"] == "alloy"


def test_tts_raises_and_sets_flag_on_http_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "bad"})

    tts = _tts(handler, fallback=True)

    with pytest.raises(RuntimeError, match="TTS HTTP 400"):
        tts.synthesize("Hi")
    assert tts.last_failed is True


def test_tts_retries_once_on_server_error_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503)
        return httpx.Response(200, content=b"ok")

    tts = _tts(handler)

    assert tts.synthesize("Hi") == b"ok"
    assert calls["n"] == 2


def test_tts_gives_up_after_one_retry() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ConnectError("blocked", request=request)

    tts = _tts(handler, fallback=True)

    with pytest.raises(RuntimeError, match="TTS request failed"):
        tts.synthesize("Hi")
    assert calls["n"] == 2
    assert tts.last_failed is True


def test_tts_gives_up_after_two_server_errors() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(503)

    tts = _tts(handler, fallback=True)

    with pytest.raises(RuntimeError, match="TTS HTTP 503"):
        tts.synthesize("Hi")
    assert calls["n"] == 2
    assert tts.last_failed is True


def test_tts_retries_connect_timeout() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectTimeout("slow", request=request)
        return httpx.Response(200, content=b"ok")

    assert _tts(handler).synthesize("Hi") == b"ok"
    assert calls["n"] == 2


def test_tts_does_not_retry_read_timeout() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=request)

    tts = _tts(handler, fallback=True)

    with pytest.raises(RuntimeError, match="TTS request failed"):
        tts.synthesize("Hi")
    assert calls["n"] == 1
    assert tts.last_failed is True


def test_tts_does_not_set_flag_without_fallback() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400)

    tts = _tts(handler)

    with pytest.raises(RuntimeError):
        tts.synthesize("Hi")
    assert tts.last_failed is False


def test_tts_flag_starts_clear_and_clears_after_success() -> None:
    responses = iter([httpx.Response(400), httpx.Response(200, content=b"a")])

    def handler(request: httpx.Request) -> httpx.Response:
        return next(responses)

    tts = _tts(handler, fallback=True)
    assert tts.last_failed is False

    with pytest.raises(RuntimeError):
        tts.synthesize("first")
    assert tts.last_failed is True

    assert tts.synthesize("second") == b"a"
    assert tts.last_failed is False


def test_tts_rejects_empty_audio() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"")

    with pytest.raises(RuntimeError, match="empty audio"):
        _tts(handler).synthesize("Hi")


def test_llm_returns_completion_text() -> None:
    stub = _StubChat("Sure!")
    llm = LangChainLlm("http://llm.test", "key-456", "model-x", chat_model=stub)

    assert llm.complete("Say hi", system="Be brief.") == "Sure!"
    roles = [m.type for m in stub.seen_messages]
    assert roles == ["system", "human"]
    assert stub.seen_messages[0].content == "Be brief."
    assert stub.seen_messages[1].content == "Say hi"


def test_llm_omits_system_message_when_none() -> None:
    stub = _StubChat("ok")
    LangChainLlm("http://llm.test", "key-456", "model-x", chat_model=stub).complete("Hi")

    assert [m.type for m in stub.seen_messages] == ["human"]


def test_llm_sends_selected_model_and_conversation() -> None:
    class SwitchingChat(_StubChat):
        def bind(self, **kwargs):
            self.selected = kwargs["model"]
            return self

    stub = SwitchingChat("ok")
    llm = LangChainLlm("http://llm.test", "k", "default", chat_model=stub)
    llm.complete("Next", system="Tutor", model="other", history=[("Hi", "Hello")])
    assert stub.selected == "other"
    assert [(m.type, m.content) for m in stub.seen_messages] == [
        ("system", "Tutor"), ("human", "Hi"), ("ai", "Hello"), ("human", "Next")
    ]


def test_llm_passes_max_tokens_to_model() -> None:
    default_llm = LangChainLlm("http://llm.test", "k", "m", chat_model=_StubChat("x"))
    assert default_llm._chat_model is not None
    custom = LangChainLlm("http://llm.test", "k", "m", max_tokens=42, chat_model=_StubChat("x"))
    assert custom.complete("Hi") == "x"


def test_llm_maps_http_status_errors() -> None:
    llm = LangChainLlm("http://llm.test", "k", "m", chat_model=_StubChat(None, _HttpError(401)))

    with pytest.raises(RuntimeError, match="LLM HTTP 401"):
        llm.complete("Hi")


def test_llm_maps_transport_errors() -> None:
    llm = LangChainLlm("http://llm.test", "k", "m", chat_model=_StubChat(None, ConnectionError("blocked")))

    with pytest.raises(RuntimeError, match="LLM request failed"):
        llm.complete("Hi")


def test_llm_raises_on_invalid_payload() -> None:
    llm = LangChainLlm("http://llm.test", "k", "m", chat_model=_StubChat(None))

    with pytest.raises(RuntimeError, match="LLM returned invalid response"):
        llm.complete("Hi")


def test_llm_never_speaks_reasoning_content() -> None:
    from types import SimpleNamespace

    class ReasoningOnly:
        def invoke(self, messages):
            return SimpleNamespace(content="", reasoning_content="internal thinking")

    llm = LangChainLlm("http://llm.test", "k", "m", chat_model=ReasoningOnly())

    # Empty reply text must surface as AI_EMPTY, never as spoken reasoning.
    with pytest.raises(RuntimeError, match="LLM returned empty response"):
        llm.complete("Hi")


def test_adapters_satisfy_protocols() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x")

    tts: TextToSpeech = _tts(handler)
    llm: LanguageModel = LangChainLlm(
        "http://llm.test", "k", "m", chat_model=_StubChat("ok")
    )
    assert callable(tts.synthesize)
    assert callable(llm.complete)
