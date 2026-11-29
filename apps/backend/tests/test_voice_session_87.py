"""Issue #87 L2 — uniform owner/document lease enforcement.

Abuse cases pinned here: a caller without browser metadata, a caller with a
document lease copied from sessionStorage, a stale pagehide after an explicit
resume, a terminal session still shown as active, and the server-to-server
agent callback with/without its explicit credential.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from english_learning_api.api.main import create_app
from english_learning_api.api.routers.v1 import voice_router
from english_learning_api.infra.db import (
    get_session_factory,
    reset_db_engine_for_tests,
)
from db import Session as SessionRow

BROWSER_ORIGIN = "http://127.0.0.1:15175"
AGENT_ENV = voice_router.AGENT_TOKEN_ENV
AGENT_HEADER = voice_router.AGENT_TOKEN_HEADER


def _client() -> TestClient:
    reset_db_engine_for_tests()
    return TestClient(create_app())


def _start(
    client: TestClient,
    owner: str | None = None,
    doc: str | None = None,
    *,
    browser: bool = True,
) -> dict:
    owner = owner or f"owner-{uuid.uuid4().hex[:8]}"
    doc = doc or f"doc-{uuid.uuid4().hex[:8]}"
    response = client.post(
        "/voice/sessions",
        json={"user_id": "u87", "topic_id": "travel", "owner_token": owner, "doc_lease": doc},
        headers={"Origin": BROWSER_ORIGIN} if browser else {},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["owner_token"] == owner
    assert data["doc_lease"] == doc
    return data


def _end(
    client: TestClient,
    sid: str,
    owner: str | None,
    doc: str | None,
    *,
    browser: bool = True,
):
    body = {}
    if owner is not None:
        body["owner_token"] = owner
    if doc is not None:
        body["doc_lease"] = doc
    return client.post(
        f"/voice/sessions/{sid}/end",
        json=body,
        headers={"Origin": BROWSER_ORIGIN} if browser else {},
    )


def _rows() -> int:
    with get_session_factory()() as session:
        return session.query(SessionRow).count()


def test_public_end_requires_owner_and_document_with_or_without_browser_metadata() -> None:
    client = _client()

    for browser in (True, False):
        lease = _start(client, browser=browser)
        sid, owner, doc = lease["session_id"], lease["owner_token"], lease["doc_lease"]
        rows_before = _rows()

        no_doc = _end(client, sid, owner, None, browser=browser)
        assert no_doc.status_code == 403, no_doc.text
        no_owner = _end(client, sid, None, doc, browser=browser)
        assert no_owner.status_code == 403, no_owner.text
        assert _rows() == rows_before, "denied ends must not write a transcript row"

        busy = client.post(
            "/voice/sessions",
            json={"owner_token": "other", "doc_lease": "other-doc"},
            headers={"Origin": BROWSER_ORIGIN} if browser else {},
        )
        assert busy.status_code == 409
        assert "session_id" not in busy.json()

        assert _end(client, sid, owner, doc, browser=browser).status_code == 200


def test_copied_session_storage_cannot_end_or_take_over_original() -> None:
    client = _client()
    lease = _start(client)
    sid, owner, doc = lease["session_id"], lease["owner_token"], lease["doc_lease"]

    # A duplicated tab inherits sessionStorage (owner) but not the memory-only
    # document lease, and a guessed doc lease is equally useless.
    assert _end(client, sid, owner, None).status_code == 403
    assert _end(client, sid, owner, str(uuid.uuid4())).status_code == 403
    assert _rows() == 0

    resume = client.post("/voice/sessions/resume", json={"owner_token": owner})
    assert resume.status_code == 409, "original document is still live"
    assert "doc_lease" not in resume.json()

    assert client.post(
        f"/voice/sessions/{sid}/heartbeat", json={"owner_token": owner, "doc_lease": "copied"}
    ).json()["active"] is False
    assert client.post(
        f"/voice/sessions/{sid}/heartbeat", json={"owner_token": owner, "doc_lease": doc}
    ).json()["active"] is True

    assert _end(client, sid, owner, doc).status_code == 200


def test_resume_after_stale_document_rejects_stale_pagehide_and_is_idempotent() -> None:
    client = _client()
    lease = _start(client)
    sid, owner, doc = lease["session_id"], lease["owner_token"], lease["doc_lease"]
    # Simulate the original document disappearing (pagehide beacon lost).
    client.app.state.active_session_last_seen = 0.0

    resumed = client.post("/voice/sessions/resume", json={"owner_token": owner})
    assert resumed.status_code == 200
    new_lease = resumed.json()
    assert new_lease["session_id"] == sid, "resume is non-destructive"
    assert new_lease["doc_lease"] != doc

    stale = _end(client, sid, owner, doc)
    assert stale.status_code == 403, "stale pagehide must not end a resumed session"
    assert _rows() == 0
    assert client.post(
        "/voice/sessions", json={"owner_token": "other", "doc_lease": "other-doc"}
    ).status_code == 409

    new_doc = new_lease["doc_lease"]
    assert _end(client, sid, owner, new_doc).status_code == 200
    assert _rows() == 1
    repeat = _end(client, sid, owner, new_doc)
    assert repeat.status_code == 200
    assert _rows() == 1, "repeat end must not duplicate the transcript row"


def test_websocket_join_requires_owner_and_document_lease() -> None:
    client = _client()
    lease = _start(client)
    sid, owner, doc = lease["session_id"], lease["owner_token"], lease["doc_lease"]

    with pytest.raises(WebSocketDisconnect) as exc:
        with client.websocket_connect(f"/voice/sessions/{sid}?owner_token={owner}"):
            pass
    assert exc.value.code == 4408

    with client.websocket_connect(
        f"/voice/sessions/{sid}?owner_token={owner}&doc_lease={doc}"
    ) as ws:
        ready = ws.receive_json()
        assert ready["session_id"] == sid
        ws.send_json({"type": "session_end"})
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()
    assert _end(client, sid, owner, doc).status_code in (200, 404)


def test_agent_callback_is_explicit_and_disabled_without_credential(monkeypatch) -> None:
    client = _client()
    lease = _start(client)
    sid = lease["session_id"]

    assert client.post(f"/voice/sessions/{sid}/end-agent").status_code == 404
    assert client.post(
        "/voice/sessions", json={"owner_token": "other", "doc_lease": "other-doc"}
    ).status_code == 409

    monkeypatch.setenv(AGENT_ENV, "agent-only-secret")
    assert client.post(
        f"/voice/sessions/{sid}/end-agent", headers={AGENT_HEADER: "wrong"}
    ).status_code == 403
    assert client.post(
        "/voice/sessions", json={"owner_token": "other", "doc_lease": "other-doc"}
    ).status_code == 409

    ended = client.post(
        f"/voice/sessions/{sid}/end-agent", headers={AGENT_HEADER: "agent-only-secret"}
    )
    assert ended.status_code == 200 and ended.json()["ended"] is True
    assert client.post(
        f"/voice/sessions/{sid}/heartbeat",
        json={"owner_token": lease["owner_token"], "doc_lease": lease["doc_lease"]},
    ).json()["active"] is False
    assert client.post(
        "/voice/sessions", json={"owner_token": "next", "doc_lease": "next-doc"}
    ).status_code == 200


def test_unknown_and_foreign_sid_end_never_write_or_free_the_slot() -> None:
    client = _client()
    lease = _start(client)
    sid = lease["session_id"]

    unknown = client.post(
        "/voice/sessions/11111111-2222-3333-4444-555555555555/end",
        json={"owner_token": lease["owner_token"], "doc_lease": lease["doc_lease"]},
        headers={"Origin": BROWSER_ORIGIN},
    )
    assert unknown.status_code == 404
    assert client.post(
        "/voice/sessions", json={"owner_token": "other", "doc_lease": "other-doc"}
    ).status_code == 409
    assert _rows() == 0

    foreign = _end(client, sid, "foreign-owner", "foreign-doc")
    assert foreign.status_code == 403
    assert client.post(
        "/voice/sessions", json={"owner_token": "other", "doc_lease": "other-doc"}
    ).status_code == 409
    assert _rows() == 0
    assert _end(client, sid, lease["owner_token"], lease["doc_lease"]).status_code == 200
