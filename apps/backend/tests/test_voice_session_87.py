"""Issue #87 — owner-scoped legacy demo voice session lifecycle.

These tests pin the recovery contract before the implementation exists:
a lease is owned by an opaque per-tab capability, start is idempotent for its
owner, end is owner-verified, and unknown/foreign ids never write to the DB or
free another caller's slot.  The LiveKit agent's server-to-server end (no
Origin header) is kept working explicitly, not silently.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from english_learning_api.api.main import create_app
from english_learning_api.infra.db import (
    get_session_factory,
    reset_db_engine_for_tests,
)
from db import Session as SessionRow

BROWSER_ORIGIN = "http://127.0.0.1:15175"


def _client() -> TestClient:
    reset_db_engine_for_tests()
    return TestClient(create_app())


def _start(client: TestClient, owner: str, user_id: str = "u87") -> dict:
    response = client.post(
        "/voice/sessions",
        json={"user_id": user_id, "topic_id": "travel", "owner_token": owner},
        headers={"Origin": BROWSER_ORIGIN},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _end(
    client: TestClient,
    sid: str,
    owner: str | None,
    *,
    browser: bool = True,
) -> dict:
    headers = {"Origin": BROWSER_ORIGIN} if browser else {}
    return client.post(
        f"/voice/sessions/{sid}/end",
        json={} if owner is None else {"owner_token": owner},
        headers=headers,
    )


def _session_rows() -> int:
    factory = get_session_factory()
    with factory() as session:
        return session.query(SessionRow).count()


def test_owner_start_is_idempotent_and_other_owner_is_busy() -> None:
    client = _client()
    first = _start(client, "owner-a")
    sid = first["session_id"]
    assert first["owner_token"] == "owner-a"

    again = _start(client, "owner-a")
    assert again["session_id"] == sid, "same owner must recover its own session"

    foreign = client.post(
        "/voice/sessions",
        json={"user_id": "other", "topic_id": "work", "owner_token": "owner-b"},
        headers={"Origin": BROWSER_ORIGIN},
    )
    assert foreign.status_code == 409
    assert "session_id" not in foreign.json(), "busy caller must not learn the sid"


def test_foreign_end_is_denied_without_db_write_or_slot_change() -> None:
    client = _client()
    active = _start(client, "owner-a")
    sid = active["session_id"]
    assert _session_rows() == 0

    denied = _end(client, sid, "owner-b")
    assert denied.status_code == 403, denied.text
    assert _session_rows() == 0, "foreign end must not persist a transcript row"

    still_busy = client.post(
        "/voice/sessions",
        json={"user_id": "other", "owner_token": "owner-b"},
        headers={"Origin": BROWSER_ORIGIN},
    )
    assert still_busy.status_code == 409, "foreign end must not free the slot"

    assert _end(client, sid, "owner-a").status_code == 200


def test_unknown_sid_end_is_not_found_without_db_write_or_slot_change() -> None:
    client = _client()
    active = _start(client, "owner-a")
    sid = active["session_id"]
    unknown = str(uuid.uuid4())

    missing = _end(client, unknown, "owner-a")
    assert missing.status_code == 404, missing.text
    assert _session_rows() == 0, "guessed sid must not create a bogus row"

    still_busy = client.post(
        "/voice/sessions",
        json={"user_id": "other", "owner_token": "owner-b"},
        headers={"Origin": BROWSER_ORIGIN},
    )
    assert still_busy.status_code == 409
    assert _end(client, sid, "owner-a").status_code == 200


def test_browser_end_requires_owner_capability() -> None:
    client = _client()
    active = _start(client, "owner-a")

    denied = _end(client, active["session_id"], None)
    assert denied.status_code == 403, denied.text
    assert _session_rows() == 0

    still_busy = client.post(
        "/voice/sessions", json={"owner_token": "owner-b"}, headers={"Origin": BROWSER_ORIGIN}
    )
    assert still_busy.status_code == 409
    assert _end(client, active["session_id"], "owner-a").status_code == 200


def test_owner_end_frees_slot_once_and_is_idempotent() -> None:
    client = _client()
    first = _start(client, "owner-a")["session_id"]

    assert _end(client, first, "owner-a").status_code == 200
    assert _session_rows() == 1

    repeat = _end(client, first, "owner-a")
    assert repeat.status_code == 200
    assert _session_rows() == 1, "repeat end must not duplicate the transcript row"

    next_session = _start(client, "owner-b")
    assert next_session["session_id"] != first
    assert _end(client, next_session["session_id"], "owner-b").status_code == 200


def test_internal_agent_end_without_origin_still_frees_slot() -> None:
    """The LiveKit agent's server-to-server notification has no Origin header."""
    client = _client()
    active = _start(client, "owner-a")

    ended = _end(client, active["session_id"], None, browser=False)
    assert ended.status_code == 200, ended.text

    fresh = _start(client, "owner-b")
    assert fresh["session_id"] != active["session_id"]


def test_websocket_join_requires_matching_owner_capability() -> None:
    client = _client()
    active = _start(client, "owner-a")
    sid = active["session_id"]

    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect(f"/voice/sessions/{sid}"):
            pass
    assert exc_info.value.code == 4408

    with client.websocket_connect(f"/voice/sessions/{sid}?owner_token=owner-a") as ws:
        ready = ws.receive_json()
    assert ready["session_id"] == sid
    assert _end(client, sid, "owner-a").status_code == 200
