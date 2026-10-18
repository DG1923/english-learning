from __future__ import annotations

import json

import httpx
import pytest

from english_learning_api.domain.ai_ports import LanguageModel, TextToSpeech
from english_learning_api.infra.llm.llm_http import HttpLlm
from english_learning_api.infra.tts.tts_http import HttpTts


def _tts(handler, **kwargs) -> HttpTts:
    return HttpTts(
        "http://tts.test",
        "key-123",
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


def _llm(handler) -> HttpLlm:
    return HttpLlm(
        "http://llm.test",
        "key-456",
        "model-x",
        transport=httpx.MockTransport(handler),
    )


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
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Sure!"}}]},
        )

    llm = _llm(handler)
    text = llm.complete("Say hi", system="Be brief.")

    assert text == "Sure!"
    assert seen["url"] == "http://llm.test/v1/chat/completions"
    assert seen["auth"] == "Bearer key-456"
    assert seen["body"] == {
        "model": "model-x",
        "messages": [
            {"role": "system", "content": "Be brief."},
            {"role": "user", "content": "Say hi"},
        ],
    }


def test_llm_omits_system_message_when_none() -> None:
    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "ok"}}]}
        )

    _llm(handler).complete("Hi")

    assert bodies[0]["messages"] == [{"role": "user", "content": "Hi"}]


def test_llm_raises_on_http_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "nope"})

    with pytest.raises(RuntimeError, match="LLM HTTP 401"):
        _llm(handler).complete("Hi")


def test_llm_retries_once_on_server_error_then_succeeds() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(500)
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "done"}}]}
        )

    assert _llm(handler).complete("Hi") == "done"
    assert calls["n"] == 2


def test_llm_raises_on_invalid_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    with pytest.raises(RuntimeError, match="LLM returned invalid response"):
        _llm(handler).complete("Hi")


def test_llm_raises_on_non_json_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<html>oops</html>")

    with pytest.raises(RuntimeError, match="LLM returned invalid response"):
        _llm(handler).complete("Hi")


def test_llm_gives_up_after_transport_error() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ConnectError("blocked", request=request)

    with pytest.raises(RuntimeError, match="LLM request failed"):
        _llm(handler).complete("Hi")
    assert calls["n"] == 2


def test_llm_does_not_retry_read_timeout() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(RuntimeError, match="LLM request failed"):
        _llm(handler).complete("Hi")
    assert calls["n"] == 1


def test_adapters_satisfy_protocols() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x")

    tts: TextToSpeech = _tts(handler)
    llm: LanguageModel = _llm(handler)
    assert callable(tts.synthesize)
    assert callable(llm.complete)
