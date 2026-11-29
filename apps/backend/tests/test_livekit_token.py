"""LiveKit token issuance is bound to the signed-in account and voice lease."""
from __future__ import annotations

import base64
import json

from fastapi.testclient import TestClient

from english_learning_api.api.app import create_app
from english_learning_api.api.routers.v1.livekit_router import mint_livekit_token
from english_learning_api.infra.db import reset_db_engine_for_tests

ORIGIN = "http://127.0.0.1:8299"
HEADERS = {"Origin": ORIGIN}


def _payload(token: str) -> dict:
    body = token.split(".")[1]
    body += "=" * (-len(body) % 4)
    return json.loads(base64.urlsafe_b64decode(body).decode())


def test_token_endpoint_returns_joinable_jwt_only_to_room_owner(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("LIVEKIT_API_KEY", "test-key")
    monkeypatch.setenv("LIVEKIT_API_SECRET", "test-secret-" + "x" * 32)
    monkeypatch.setenv("LIVEKIT_URL", "wss://test.livekit.cloud")
    monkeypatch.setenv("IDENTITY_ENABLED", "false")
    monkeypatch.setenv("IDENTITY_LOCAL_ENABLED", "true")
    monkeypatch.setenv("IDENTITY_APP_ORIGIN", ORIGIN)
    monkeypatch.setenv("IDENTITY_COOKIE_SECURE", "false")
    db_url = f"sqlite:///{(tmp_path / 'voice-token.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    reset_db_engine_for_tests(db_url)
    app = create_app()
    client = TestClient(app, base_url=ORIGIN)
    other = TestClient(app, base_url=ORIGIN)
    assert client.post("/voice/sessions", json={}, headers=HEADERS).status_code == 401
    for actor, name in ((client, "learner-one"), (other, "learner-two")):
        registered = actor.post("/api/v1/auth/local/register", headers=HEADERS,
                                json={"username": name, "password": "test voice password"})
        assert registered.status_code == 201, registered.text
    account = client.get("/api/v1/auth/me").json()["owner_id"]
    started = client.post("/voice/sessions", headers=HEADERS, json={"user_id": "forged"})
    assert started.status_code == 200, started.text
    session = started.json()
    room = session["session_id"]
    credentials = {name: session[name] for name in ("owner_token", "doc_lease")}
    body = {"room": room, "user_id": "forged", **credentials}
    assert other.post("/livekit/token", headers=HEADERS, json=body).status_code == 404
    assert client.post("/livekit/token", headers={"Origin": "https://example.test"}, json=body).status_code == 401
    assert client.post("/livekit/token", headers=HEADERS, json={**body, "room": "wrong"}).status_code == 404
    assert client.post("/livekit/token", headers=HEADERS, json={**body, "doc_lease": "wrong"}).status_code == 404
    resp = client.post("/livekit/token", json=body, headers=HEADERS)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["room"] == room
    assert data["identity"] == f"user-{account}"
    assert data["url"].startswith("wss://")
    claims = _payload(data["token"])
    assert claims["video"]["roomJoin"] is True
    assert claims["video"]["room"] == room
    assert claims["roomConfig"]["agents"][0]["agentName"] == "english-voice-tutor"
    assert json.loads(claims["roomConfig"]["agents"][0]["metadata"]) == {
        "session_id": room, "user_id": account,
    }
    assert "grants" not in claims  # legacy shape fails with 401 — never emit it
    assert client.post(f"/voice/sessions/{room}/end", json=credentials).status_code == 200
    assert client.post("/livekit/token", headers=HEADERS, json=body).status_code == 404


def test_token_endpoint_rejects_guests() -> None:
    client = TestClient(create_app())
    result = client.post("/livekit/token", headers=HEADERS, json={
        "room": "example", "doc_lease": "example", "owner_token": "example",
    })
    assert result.status_code == 401


def test_mint_livekit_token_requires_env(monkeypatch) -> None:
    monkeypatch.delenv("LIVEKIT_API_KEY", raising=False)
    monkeypatch.delenv("LIVEKIT_API_SECRET", raising=False)
    try:
        mint_livekit_token("x", "y")
    except ValueError as exc:
        assert "LIVEKIT_API" in str(exc)
    else:
        raise AssertionError("expected ValueError without env")
