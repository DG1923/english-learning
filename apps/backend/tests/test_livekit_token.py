"""LK-1 token endpoint tests (TDD: red before router existed, green after)."""
from __future__ import annotations

import base64
import json

from fastapi.testclient import TestClient

from english_learning_api.api.app import create_app
from english_learning_api.api.routers.v1.livekit_router import mint_livekit_token


def _payload(token: str) -> dict:
    body = token.split(".")[1]
    body += "=" * (-len(body) % 4)
    return json.loads(base64.urlsafe_b64decode(body).decode())


def test_token_endpoint_returns_joinable_jwt(monkeypatch) -> None:
    monkeypatch.setenv("LIVEKIT_API_KEY", "test-key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "test-secret-" + "x" * 32)
    monkeypatch.setenv("LIVEKIT_URL", "wss://test.livekit.cloud")
    client = TestClient(create_app())
    resp = client.post("/livekit/token", json={"user_id": "u1", "room": "session-123"})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["room"] == "session-123"
    assert data["identity"] == "user-u1"
    assert data["url"].startswith("wss://")
    claims = _payload(data["token"])
    assert claims["video"]["roomJoin"] is True
    assert claims["video"]["room"] == "session-123"
    assert claims["roomConfig"]["agents"][0]["agentName"] == "english-voice-tutor"
    assert claims["roomConfig"]["agents"][0]["metadata"] == '{"session_id": "session-123", "user_id": "u1"}'
    assert "grants" not in claims  # legacy shape fails with 401 — never emit it


def test_token_endpoint_requires_user_id_and_room() -> None:
    client = TestClient(create_app())
    assert client.post("/livekit/token", json={}).status_code == 422
    assert (
        client.post("/livekit/token", json={"user_id": "u1"}).status_code == 422
    )


def test_mint_livekit_token_requires_env(monkeypatch) -> None:
    monkeypatch.delenv("LIVEKIT_API_KEY", raising=False)
    monkeypatch.delenv("LIVEKIT_API_SECRET", raising=False)
    try:
        mint_livekit_token("x", "y")
    except ValueError as exc:
        assert "LIVEKIT_API" in str(exc)
    else:
        raise AssertionError("expected ValueError without env")
