"""S09 #86 HTTP verification for the owner-scoped shadowing library.

Two synthetic local-OIDC accounts on an isolated SQLite file. No real vendor,
credentials, learner data or audio; no persisted transcript text.
"""
from __future__ import annotations

import sqlite3
import threading
import time
from dataclasses import replace
from typing import Any
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from english_learning_api.api.app import create_app
from english_learning_api.infra.db import reset_db_engine_for_tests

from tests.fixtures.local_issuer import (
    IssuerConfig,
    create_issuer_app,
    free_port,
    start_issuer,
    stop_issuer,
)

PATH = "/api/v1/shadowing/saved-videos"
VIDEO_A = "6C-xmYnZ_Rc"
VIDEO_B = "dQw4w9WgXcQ"
ORIGIN = "http://127.0.0.1:8000"


@pytest.fixture
def harness(tmp_path, monkeypatch):
    port = free_port()
    issuer_url = f"http://127.0.0.1:{port}"
    issuer = create_issuer_app(
        replace(
            IssuerConfig(),
            issuer=issuer_url,
            redirect_uri=f"{ORIGIN}/api/v1/auth/callback",
        )
    )
    server, thread = start_issuer(issuer, port)
    issuer_client = TestClient(issuer, follow_redirects=False)
    db_path = str(tmp_path / "shadowing-library-http.db")
    values = {
        "IDENTITY_ENABLED": "true",
        "IDENTITY_ISSUER": issuer_url,
        "IDENTITY_CLIENT_ID": "s01-app",
        "IDENTITY_CLIENT_SECRET": "synthetic-fixture-secret",
        "IDENTITY_REDIRECT_URI": f"{ORIGIN}/api/v1/auth/callback",
        "IDENTITY_COOKIE_SECURE": "false",
        "DATABASE_URL": f"sqlite:///{db_path}",
    }
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    app = create_app()
    yield app, issuer_client, db_path
    stop_issuer(server, thread)


def _client(app) -> TestClient:
    return TestClient(app, base_url=ORIGIN, follow_redirects=False)


def _login(client: TestClient, issuer: TestClient, account: str) -> None:
    start = client.get("/api/v1/auth/login")
    assert start.status_code == 302
    location = urlparse(start.headers["location"])
    chosen = issuer.get(f"{location.path}?{location.query}&account={account}")
    assert chosen.status_code == 302
    callback = urlparse(chosen.headers["location"])
    done = client.get(f"{callback.path}?{callback.query}")
    assert done.status_code == 302
    assert client.get("/api/v1/auth/me").status_code == 200


def _save(client: TestClient, video_id: str = VIDEO_A, **headers: str):
    request_headers = {"Origin": ORIGIN}
    request_headers.update(headers)
    return client.put(f"{PATH}/{video_id}", headers=request_headers)


def _line(
    client: TestClient,
    video_id: str,
    sentence_id: str,
    body: dict[str, object] | None = None,
    **headers: str,
):
    request_headers = {"Origin": ORIGIN}
    request_headers.update(headers)
    return client.put(
        f"{PATH}/{video_id}/lines/{sentence_id}",
        headers=request_headers,
        json=body if body is not None else {},
    )


def _ids(client: TestClient) -> list[str]:
    body = client.get(PATH).json()
    return [row["video_id"] for row in body["items"]]


# --- guards and stable canonical IDs --------------------------------------


def test_guards_identity_and_canonical_id(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)

    assert client.get(PATH).status_code == 401
    assert client.put(f"{PATH}/{VIDEO_A}", headers={"Origin": ORIGIN}).status_code == 401

    _login(client, issuer, "a")
    # The browser normalizes URLs; the server rejects non-canonical IDs so a
    # URL variant can never become a second record for one video.
    assert _save(client, "6C-xmYnZ_Rcx").status_code == 422
    assert _save(client, "short").status_code == 422
    cross_site = _save(client, Origin="https://attacker.example")
    assert cross_site.status_code == 401

    assert _save(client).status_code == 201
    retry = _save(client)
    assert retry.status_code == 200
    assert retry.json()["replayed"] is True
    assert retry.json()["video_id"] == VIDEO_A
    assert _ids(client).count(VIDEO_A) == 1


def test_list_has_no_invented_metadata(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    assert _save(client).status_code == 201
    row = client.get(PATH).json()["items"][0]
    assert set(row) == {"video_id", "saved_at", "lines_practiced", "last_line_id"}
    assert row["lines_practiced"] == 0
    assert row["last_line_id"] is None
    assert row["saved_at"].endswith("Z")


# --- two-account isolation -------------------------------------------------


def test_two_accounts_are_isolated(harness) -> None:
    app, issuer, _ = harness
    client_a = _client(app)
    client_b = _client(app)
    _login(client_a, issuer, "a")
    _login(client_b, issuer, "b")
    owner_a = client_a.get("/api/v1/auth/me").json()["owner_id"]
    owner_b = client_b.get("/api/v1/auth/me").json()["owner_id"]
    assert owner_a != owner_b

    assert _save(client_a, VIDEO_A).status_code == 201
    assert _save(client_b, VIDEO_B).status_code == 201
    assert _ids(client_a) == [VIDEO_A]
    assert _ids(client_b) == [VIDEO_B]

    # A caller-supplied owner selector must not widen the visible account.
    assert _ids(client_b) == [VIDEO_B]
    assert client_b.get(f"{PATH}?owner_id={owner_a}").json()["items"][0][
        "video_id"
    ] == VIDEO_B

    # B cannot practice a line of A's video, nor read its progress.
    assert _line(client_b, VIDEO_A, "1").status_code == 404
    assert client_b.get(f"{PATH}/{VIDEO_A}/progress").status_code == 404
    assert client_a.get(f"{PATH}/{VIDEO_A}/progress").json()["lines_practiced"] == 0


# --- retries and real progress --------------------------------------------


def test_line_retries_converge_and_progress_is_real(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    assert _save(client).status_code == 201

    first = _line(client, VIDEO_A, "2")
    assert first.status_code == 201
    assert first.json()["saved"] is True
    retry = _line(client, VIDEO_A, "2")
    assert retry.status_code == 200
    assert retry.json()["replayed"] is True

    second = _line(client, VIDEO_A, "5")
    assert second.status_code == 201
    assert _line(client, VIDEO_A, "5").status_code == 200

    progress = client.get(f"{PATH}/{VIDEO_A}/progress").json()
    assert progress == {
        "video_id": VIDEO_A,
        "lines_practiced": 2,
        "last_line_id": "5",
    }
    listed = client.get(PATH).json()["items"][0]
    assert listed["lines_practiced"] == 2
    assert listed["last_line_id"] == "5"
    assert _line(client, VIDEO_A, "0").status_code == 422
    assert _line(client, VIDEO_A, "abc").status_code == 422


def test_revisiting_a_counted_line_moves_resume_and_survives_reopen(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    assert _save(client).status_code == 201

    assert _line(client, VIDEO_A, "2").status_code == 201
    assert _line(client, VIDEO_A, "5").status_code == 201
    revisit = _line(client, VIDEO_A, "2")
    assert revisit.status_code == 200
    assert revisit.json()["replayed"] is True

    progress = client.get(f"{PATH}/{VIDEO_A}/progress").json()
    assert progress["lines_practiced"] == 2
    assert progress["last_line_id"] == "2"
    assert client.get(PATH).json()["items"][0]["last_line_id"] == "2"

    # A fresh client with the same verified cookie sees the persisted cursor.
    reopened = _client(app)
    reopened.cookies.update(client.cookies)
    assert reopened.get(f"{PATH}/{VIDEO_A}/progress").json() == progress


# --- referential integrity -------------------------------------------------


def test_delayed_earlier_click_keeps_later_intent_as_resume(harness) -> None:
    """Server arrival order is not client intent order.

    Click A (line 2, sequence 1) is issued first and deliberately delayed past
    click B (line 9, sequence 2). The recorded arrival log proves the inversion;
    the persisted cursor must still follow B with no double count.
    """
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    assert _save(client).status_code == 201

    arrivals: list[str] = []
    application = app.state.shadowing_library_application
    original_record_line = application.record_line

    def traced(video_id, sentence_id, owner, *args, **kwargs):
        arrivals.append(sentence_id)
        return original_record_line(video_id, sentence_id, owner, *args, **kwargs)

    application.record_line = traced  # type: ignore[method-assign]

    result: list[int] = []

    def delayed_earlier_click() -> None:
        time.sleep(0.2)
        result.append(
            _line(client, VIDEO_A, "2", {"session_id": "sess-0001", "sequence": 1}).status_code
        )

    thread = threading.Thread(target=delayed_earlier_click)
    thread.start()
    later_click = _line(client, VIDEO_A, "9", {"session_id": "sess-0001", "sequence": 2})
    thread.join()

    assert later_click.status_code == 201
    assert result == [201]
    # Arrivals are inverted (9 before 2), so arrival order alone would pick 2.
    assert arrivals == ["9", "2"]
    progress = client.get(f"{PATH}/{VIDEO_A}/progress").json()
    assert progress == {
        "video_id": VIDEO_A,
        "lines_practiced": 2,
        "last_line_id": "9",
    }
    assert client.get(PATH).json()["items"][0]["last_line_id"] == "9"


def test_sequence_tokens_are_validated_and_legacy_body_still_works(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    assert _save(client).status_code == 201

    assert _line(client, VIDEO_A, "1").status_code == 201  # legacy {} body
    assert _line(
        client, VIDEO_A, "2", {"session_id": "sess-0001", "sequence": 0}
    ).status_code == 201
    assert _line(client, VIDEO_A, "3", {"session_id": "sess-0001", "sequence": -1}).status_code == 422
    assert _line(client, VIDEO_A, "4", {"sequence": 7}).status_code == 422
    assert client.get(f"{PATH}/{VIDEO_A}/progress").json()["last_line_id"] == "2"


def test_line_requires_saved_video_and_db_enforces_fk(harness) -> None:
    app, issuer, db_path = harness
    client = _client(app)
    _login(client, issuer, "a")

    assert _line(client, VIDEO_A, "1").status_code == 404
    assert _save(client).status_code == 201

    connection = sqlite3.connect(db_path)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO shadowing_line_progress "
                "(owner_id, video_id, sentence_id, updated_at) "
                "VALUES (?, ?, ?, ?)",
                ("orphan-owner", VIDEO_A, "9", "2026-11-29T00:00:00+00:00"),
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO shadowing_saved_videos "
                "(owner_id, video_id, saved_at) VALUES (?, ?, ?)",
                (client.get("/api/v1/auth/me").json()["owner_id"], VIDEO_A,
                 "2026-11-29T00:00:00+00:00"),
            )
    finally:
        connection.close()

    assert client.get(f"{PATH}/{VIDEO_A}/progress").json()["lines_practiced"] == 0
