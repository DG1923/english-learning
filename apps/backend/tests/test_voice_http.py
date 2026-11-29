from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from english_learning_api.api.main import create_app
from english_learning_api.infra.db import reset_db_engine_for_tests


def _end_owned(client, response, sid=None):
    """End with the owner + memory-only document lease issued at start."""
    data = response.json() if hasattr(response, "json") else response
    return client.post(
        f"/voice/sessions/{sid or data['session_id']}/end",
        json={"owner_token": data["owner_token"], "doc_lease": data["doc_lease"]},
    )


def test_start_session_returns_briefing_json() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    response = client.post(
        "/voice/sessions", json={"user_id": "u1", "topic_id": "travel"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert data["session_id"]
    briefing = data.get("briefing", data)
    assert briefing["topic"] == "travel"
    assert "target_phrases" in briefing


def test_single_session_guard_returns_409() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    first = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert first.status_code == 200
    second = client.post("/voice/sessions", json={"user_id": "u2", "topic_id": "work"})
    assert second.status_code == 409


def test_upload_audio_and_end_session() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    sid = started.json()["session_id"]
    up = client.post(
        f"/voice/sessions/{sid}/audio",
        files={"file": ("turn.webm", b"audio-bytes", "audio/webm")},
        params={"turn_index": 0},
    )
    assert up.status_code == 200
    assert up.json()["bytes"] == len(b"audio-bytes")
    end = _end_owned(client, started)
    assert end.status_code == 200
    assert end.json()["ended"] is True
    # after end, a new session can start
    again = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert again.status_code == 200


def test_websocket_turn() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    sid = started.json()["session_id"]
    owner = started.json()["owner_token"]
    doc = started.json()["doc_lease"]
    with client.websocket_connect(f"/voice/sessions/{sid}?owner_token={owner}&doc_lease={doc}") as ws:
        ready = ws.receive_json()
        assert ready["type"] == "session_ready"
        ws.send_json({"text": "Hello there."})
        msg = ws.receive_json()
        assert "reply" in msg
    _end_owned(client, started)


def test_websocket_rejects_unknown_model() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={}).json()
    sid = started["session_id"]
    with client.websocket_connect(
        f"/voice/sessions/{sid}?owner_token={started['owner_token']}&doc_lease={started['doc_lease']}"
    ) as ws:
        ws.receive_json()
        ws.send_json({"text": "Hi", "model": "unapproved"})
        assert ws.receive_json()["error"] == "Unsupported voice model"
    _end_owned(client, started)


def test_websocket_audio_uses_speech_service() -> None:
    import base64

    class Speech:
        def transcribe(self, audio):
            assert audio == b"recording"
            return "London"

        def synthesize(self, text):
            return b"wav"

    class Llm:
        def complete(self, prompt, system=None, *, model, history):
            assert prompt == "London"
            assert model == "qwen2.5:0.5b"
            return "Where in London?"

    reset_db_engine_for_tests()
    app = create_app()
    app.state.application_voice.speech = Speech()
    app.state.application_voice.llm = Llm()
    client = TestClient(app)
    started = client.post("/voice/sessions", json={}).json()
    sid = started["session_id"]
    with client.websocket_connect(
        f"/voice/sessions/{sid}?owner_token={started['owner_token']}&doc_lease={started['doc_lease']}"
    ) as ws:
        ws.receive_json()
        ws.send_json({"audio": base64.b64encode(b"recording").decode(), "model": "qwen2.5:0.5b"})
        result = ws.receive_json()
        assert result["transcript"] == "London"
        assert result["reply"] == "Where in London?"
        assert result["audio_mime"] == "audio/wav"
        assert base64.b64decode(result["audio"]) == b"wav"
    _end_owned(client, started)


def test_ws_join_guard_rejects_stray_session() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert started.status_code == 200
    sid = started.json()["session_id"]
    stray = str(uuid.uuid4())
    assert stray != sid
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/voice/sessions/{stray}"):
            pass  # pragma: no cover - server must deny before accept
    assert exc_info.value.code == 4408
    assert exc_info.value.reason == "SESSION_CLOSED"
    # stray attempt must not free the active slot
    second = client.post("/voice/sessions", json={"user_id": "u2", "topic_id": "work"})
    assert second.status_code == 409
    _end_owned(client, started)


def test_ws_first_frame_is_session_ready_with_policy() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    sid = started.json()["session_id"]
    owner = started.json()["owner_token"]
    doc = started.json()["doc_lease"]
    with client.websocket_connect(f"/voice/sessions/{sid}?owner_token={owner}&doc_lease={doc}") as ws:
        msg = ws.receive_json()
    assert msg["type"] == "session_ready"
    assert msg["session_id"] == sid
    assert msg["protocol_version"] == 1
    assert msg["policy_version"] == 1
    policy = msg["policy"]
    assert policy["silence_normal_ms"] == 700
    assert policy["silence_hesitation_ms"] == 1400
    assert policy["connector_words"] == [
        "and", "but", "so", "because", "or", "if", "when", "while",
        "although", "though", "then", "also", "plus", "since", "unless",
        "until", "however", "therefore", "moreover", "furthermore", "yet",
        "nor", "either", "neither", "both", "well", "like", "um", "uh", "er",
        "ah", "hmm", "think", "mean", "guess", "actually",
    ]
    assert policy["continuation_words"] == [
        "the", "a", "an", "my", "your", "his", "her", "our", "their", "its",
        "of", "to", "in", "on", "at", "for", "with", "from", "about", "into",
        "onto", "that", "which", "who", "what", "where", "when", "how", "why",
    ]
    assert policy["filler_words"] == ["um", "uh", "er", "ah", "hmm", "mm", "mhm"]
    assert policy["min_barge_in_words"] == 2
    assert policy["max_reply_sentences"] == 2
    assert policy["max_reply_words"] == 35
    _end_owned(client, started)


def test_ws_session_end_frees_slot() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert started.status_code == 200
    sid = started.json()["session_id"]
    owner = started.json()["owner_token"]
    doc = started.json()["doc_lease"]
    with client.websocket_connect(f"/voice/sessions/{sid}?owner_token={owner}&doc_lease={doc}") as ws:
        ready = ws.receive_json()
        assert ready["type"] == "session_ready"
        ws.send_json({"type": "session_end"})
        # session_end is not a user turn: server sends no reply, just closes.
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    # slot must be freed like REST end: a fresh session can start.
    again = client.post("/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert again.status_code == 200
    _end_owned(client, again)
