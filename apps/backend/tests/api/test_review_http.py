"""S04 #35/#62 HTTP verification with the real #72 signed local issuer.

Isolated file-backed SQLite DB and synthetic local OIDC issuer. No real vendor,
credentials, browser identity or learner data; no shared app path is changed.
"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from english_learning_api.api.app import create_app
from english_learning_api.infra.db import (
    get_session_factory,
    init_db_schema,
    reset_db_engine_for_tests,
)
from english_learning_api.infra.db.review_store import ReviewReceiptRow

from tests.fixtures.local_issuer import (
    IssuerConfig,
    create_issuer_app,
    free_port,
    start_issuer,
    stop_issuer,
)

PATH = "/api/v1/vocabulary/review"
AGENDA = "s04-b1-agenda"
CONFIRM = "s04-b1-confirm"
KEY = "00000000-0000-4000-8000-000000000001"
ORIGIN = "http://127.0.0.1:8000"
ACCOUNT_A = "synthetic-owner-a"
ACCOUNT_B = "synthetic-owner-b"


def _set_env(monkeypatch: pytest.MonkeyPatch, issuer: str, db_path: str, **extra: str) -> None:
    values = {
        "IDENTITY_ENABLED": "true",
        "IDENTITY_ISSUER": issuer,
        "IDENTITY_CLIENT_ID": "s01-app",
        "IDENTITY_CLIENT_SECRET": "synthetic-fixture-secret",
        "IDENTITY_REDIRECT_URI": f"{ORIGIN}/api/v1/auth/callback",
        "IDENTITY_COOKIE_SECURE": "false",
        "REVIEW_ENABLED": "true",
        "DATABASE_URL": f"sqlite:///{db_path}",
    }
    values.update(extra)
    for key, value in values.items():
        monkeypatch.setenv(key, value)


@pytest.fixture
def harness(tmp_path, monkeypatch):
    port = free_port()
    issuer_url = f"http://127.0.0.1:{port}"
    issuer = create_issuer_app(replace(IssuerConfig(), issuer=issuer_url, redirect_uri=f"{ORIGIN}/api/v1/auth/callback"))
    server, thread = start_issuer(issuer, port)
    issuer_client = TestClient(issuer, follow_redirects=False)
    db_path = str(tmp_path / "review-http.db")
    _set_env(monkeypatch, issuer_url, db_path)
    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    app = create_app()
    yield app, issuer_client, db_path
    stop_issuer(server, thread)


def _client(app) -> TestClient:
    return TestClient(app, base_url=ORIGIN, follow_redirects=False)


def _login(client: TestClient, issuer_client: TestClient, account: str = "a") -> None:
    start = client.get("/api/v1/auth/login")
    assert start.status_code == 302
    location = urlparse(start.headers["location"])
    chosen = issuer_client.get(
        f"{location.path}?{location.query}&account={account}"
    )
    assert chosen.status_code == 302
    callback = urlparse(chosen.headers["location"])
    done = client.get(f"{callback.path}?{callback.query}")
    assert done.status_code == 302
    assert client.get("/api/v1/auth/me").status_code == 200


def _post(client: TestClient, *, word_id: str = AGENDA, rating: str = "got_it", key: str = KEY, **extra: Any):
    body: dict[str, Any] = {
        "word_id": word_id,
        "rating": rating,
        "idempotency_key": key,
    }
    body.update(extra)
    return client.post(PATH, json=body, headers={"Origin": ORIGIN})


def _z(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _row_count() -> int:
    with get_session_factory()() as session:
        return int(session.scalar(select(func.count()).select_from(ReviewReceiptRow)) or 0)


# --- guard and status mapping --------------------------------------------


def test_guarded_post_statuses_and_no_client_selected_owner(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)

    assert client.post(PATH, json={}).status_code == 401
    _login(client, issuer, "a")
    me = client.get("/api/v1/auth/me").json()

    created = _post(client)
    assert created.status_code == 201
    body = created.json()
    assert body["saved"] is True
    assert body["idempotency_key"] == KEY
    assert body["word_id"] == AGENDA
    assert body["rating"] == "got_it"
    reviewed_at = _z(body["reviewed_at"])
    due_at = _z(body["due_at"])
    assert due_at == reviewed_at + timedelta(days=3)
    assert body["reviewed_at"].endswith("Z") and body["due_at"].endswith("Z")

    replay = _post(client)
    assert replay.status_code == 200
    assert replay.json() == body

    conflict = _post(client, rating="again")
    assert conflict.status_code == 409
    assert conflict.json()["detail"] == "idempotency_key already used with different payload"

    unknown = _post(client, word_id="s04-b1-not-in-catalog", key="00000000-0000-4000-8000-0000000000ff")
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == "word_id not found in catalog"

    injected = _post(client, user_id="attacker", key="00000000-0000-4000-8000-0000000000fe")
    assert injected.status_code == 422
    assert injected.json()["detail"] == "request body must not contain owner identity fields"

    cross_site = client.post(
        PATH,
        json={"word_id": AGENDA, "rating": "got_it", "idempotency_key": KEY},
        headers={"Origin": "https://attacker.example"},
    )
    assert cross_site.status_code == 401
    assert client.get("/api/v1/auth/me").json()["owner_id"] == me["owner_id"]
    assert _row_count() == 1


# --- two logins / cross-account isolation --------------------------------


def test_two_logins_same_key_independent_and_no_cross_account_read(harness) -> None:
    app, issuer, _ = harness
    client_a = _client(app)
    client_b = _client(app)
    _login(client_a, issuer, "a")
    _login(client_b, issuer, "b")
    owner_a = client_a.get("/api/v1/auth/me").json()["owner_id"]
    owner_b = client_b.get("/api/v1/auth/me").json()["owner_id"]
    assert owner_a != owner_b

    assert _post(client_a, key=KEY, rating="got_it").status_code == 201
    assert _post(client_b, key=KEY, rating="again").status_code == 201
    assert _post(
        client_a, word_id=CONFIRM, key="00000000-0000-4000-8000-000000000002"
    ).status_code == 201

    # Each account sees only its own record for the shared word.
    assert client_a.get(f"{PATH}/{AGENDA}").json()["rating"] == "got_it"
    assert client_b.get(f"{PATH}/{AGENDA}").json()["rating"] == "again"
    # A word reviewed only by A is a non-disclosing 404 for B.
    assert client_b.get(f"{PATH}/{CONFIRM}").status_code == 404

    listed_b = client_b.get(PATH, params={"word_ids": f"{AGENDA},{CONFIRM}"})
    assert listed_b.status_code == 200
    assert [item["word_id"] for item in listed_b.json()["items"]] == [AGENDA]

    page_a = client_a.get(PATH, params={"word_ids": f"{AGENDA},{CONFIRM}", "limit": 50})
    assert [item["word_id"] for item in page_a.json()["items"]] == [AGENDA, CONFIRM]
    assert page_a.json()["total"] == 2
    assert _row_count() == 3


def test_progress_read_bounds_and_reload_stability(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    first = _post(client).json()

    assert client.get(PATH, params={"word_ids": AGENDA, "limit": 51}).status_code == 422
    assert client.get(PATH, params={"word_ids": AGENDA, "limit": 0}).status_code == 422
    again = _client(app)
    again.cookies.update(client.cookies)
    second = again.get(f"{PATH}/{AGENDA}")
    assert second.status_code == 200
    assert second.json()["due_at"] == first["due_at"]
    assert second.json()["reviewed_at"] == first["reviewed_at"]


# --- concurrency and restart ---------------------------------------------


def test_same_owner_key_race_converges(harness) -> None:
    app, issuer, _ = harness
    client = _client(app)
    _login(client, issuer, "a")
    shared_cookie = client.cookies.get("el_session")
    barrier = threading.Barrier(2)

    def submit(_: int) -> int:
        other = _client(app)
        other.cookies.set("el_session", shared_cookie)
        barrier.wait()
        return _post(other).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = sorted(pool.map(submit, (0, 1)))

    assert statuses == [200, 201]
    assert _row_count() == 1


def test_restart_over_the_same_db_preserves_receipt(harness) -> None:
    app, issuer, db_path = harness
    client = _client(app)
    _login(client, issuer, "a")
    original = _post(client).json()
    cookie = client.cookies.get("el_session")

    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    restarted = _client(create_app())
    restarted.cookies.set("el_session", cookie)
    read = restarted.get(f"{PATH}/{AGENDA}")
    assert read.status_code == 200
    assert read.json()["due_at"] == original["due_at"]
    assert _post(restarted).status_code == 200


# --- fail closed / rollback ----------------------------------------------


def test_identity_disabled_fails_closed(tmp_path, monkeypatch) -> None:
    db_path = str(tmp_path / "no-identity.db")
    _set_env(monkeypatch, "http://127.0.0.1:1", db_path, IDENTITY_ENABLED="false")
    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    client = _client(create_app())

    assert _post(client).status_code == 401
    assert client.get(f"{PATH}/{AGENDA}").status_code == 401
    assert _row_count() == 0


def test_review_flag_disabled_keeps_routes_unregistered(tmp_path, monkeypatch) -> None:
    db_path = str(tmp_path / "review-disabled.db")
    _set_env(
        monkeypatch,
        "http://127.0.0.1:1",
        db_path,
        REVIEW_ENABLED="false",
        IDENTITY_ENABLED="false",
    )
    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    client = _client(create_app())

    assert _post(client).status_code == 404
    assert client.get(PATH).status_code == 404


def test_init_db_schema_registers_additive_review_table(tmp_path, monkeypatch) -> None:
    db_path = str(tmp_path / "schema.db")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    reset_db_engine_for_tests(f"sqlite:///{db_path}")
    from sqlalchemy import inspect

    engine = get_session_factory().kw["bind"]
    ReviewReceiptRow.__table__.drop(engine)
    assert not inspect(engine).has_table("review_receipts")
    init_db_schema()
    assert inspect(engine).has_table("review_receipts")
