from __future__ import annotations

from fastapi.testclient import TestClient

from english_learning_api.api.main import create_app
from english_learning_api.infra.db import reset_db_engine_for_tests


def test_start_session_returns_briefing_json() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    response = client.post(
        "/api/v1/voice/sessions", json={"user_id": "u1", "topic_id": "travel"}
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
    first = client.post("/api/v1/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert first.status_code == 200
    second = client.post("/api/v1/voice/sessions", json={"user_id": "u2", "topic_id": "work"})
    assert second.status_code == 409


def test_upload_audio_and_end_session() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/api/v1/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    sid = started.json()["session_id"]
    up = client.post(
        f"/api/v1/voice/sessions/{sid}/audio",
        files={"file": ("turn.webm", b"audio-bytes", "audio/webm")},
        params={"turn_index": 0},
    )
    assert up.status_code == 200
    assert up.json()["bytes"] == len(b"audio-bytes")
    end = client.post(f"/api/v1/voice/sessions/{sid}/end")
    assert end.status_code == 200
    assert end.json()["ended"] is True
    # after end, a new session can start
    again = client.post("/api/v1/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    assert again.status_code == 200


def test_websocket_turn() -> None:
    reset_db_engine_for_tests()
    client = TestClient(create_app())
    started = client.post("/api/v1/voice/sessions", json={"user_id": "u1", "topic_id": "travel"})
    sid = started.json()["session_id"]
    with client.websocket_connect(f"/api/v1/voice/sessions/{sid}") as ws:
        ws.send_json({"text": "Hello there."})
        msg = ws.receive_json()
        assert "reply" in msg
    client.post(f"/api/v1/voice/sessions/{sid}/end")
