"""#95 — local account HTTP boundary: flag, CSRF, session, duplicate safety.

Loopback synthetic origin only. No UI, no real provider, no learner data.
"""
from __future__ import annotations

import re
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from english_learning_api.api.helpers.exception_handler import register_exception_handlers
from english_learning_api.api.routers.v1.auth_router import router as shared_router
from english_learning_api.api.routers.v1.local_auth_router import router as local_router
from english_learning_api.application.identity_application import IdentityApplication
from english_learning_api.application.local_account_application import (
    LocalAccountApplication,
)
from english_learning_api.infra.db import reset_db_engine_for_tests
from english_learning_api.infra.db.models import (
    GuestTransferRow,
    IdentitySessionRow,
)
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.infra.local_account.argon2_hasher import Argon2PasswordHasher
from english_learning_api.infra.local_account.local_account_store import (
    SqlAlchemyLocalAccountStore,
)
from english_learning_api.shared.settings.identity import IdentitySetting

ORIGIN = "http://127.0.0.1:8000"
PASSWORD = "a long synthetic passphrase"
BANNED = ("user_id", "owner", "owner_id", "subject", "account_id", "guest_owner_id")


def _harness(local_enabled: bool = True, **overrides: object):
    factory = reset_db_engine_for_tests()
    setting = IdentitySetting(
        local_enabled=local_enabled,
        app_origin=ORIGIN,
        cookie_secure=False,
        **overrides,  # type: ignore[arg-type]
    )
    sessions = SqlAlchemyIdentityStore(factory)
    local = LocalAccountApplication(
        setting,
        SqlAlchemyLocalAccountStore(factory),
        Argon2PasswordHasher(),
        sessions,
    )
    app = FastAPI()
    app.state.local_account_application = local
    app.state.identity_application = IdentityApplication(setting, sessions)
    register_exception_handlers(app)
    app.include_router(local_router)
    app.include_router(shared_router)
    return TestClient(app, follow_redirects=False), factory, setting


def _register(client: TestClient, username: str = "alice", password: str = PASSWORD):
    return client.post(
        "/api/v1/auth/local/register",
        json={"username": username, "password": password},
        headers={"origin": ORIGIN},
    )


def test_local_routes_are_404_when_flag_is_off():
    client, *_ = _harness(local_enabled=False)
    assert _register(client).status_code == 404


def test_register_sets_opaque_cookie_and_a_server_owner():
    client, *_ = _harness()
    response = _register(client)
    assert response.status_code == 201
    body = response.json()
    assert re.fullmatch(r"own_[0-9a-f]{32}", body["owner_id"])
    cookie = response.headers.get("set-cookie", "")
    assert "el_session=" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    # owner_id IS intentionally returned; other caller-identity keys are not.
    for field in ("user_id", "owner", "subject", "account_id", "guest_owner_id"):
        assert f'"{field}":' not in response.text
    for leaked in (PASSWORD, "$argon2id$"):
        assert leaked not in cookie and leaked not in response.text


def test_duplicate_registration_is_409():
    client, *_ = _harness()
    assert _register(client, "Alice").status_code == 201
    dup = _register(client, " ALICE ")
    assert dup.status_code == 409
    assert dup.json()["detail"] == "username already registered"


def test_local_only_account_can_use_shared_session_lookup():
    client, *_ = _harness(enabled=False)
    assert client.get("/api/v1/auth/me").status_code == 401
    created = _register(client)
    assert created.status_code == 201
    shared = client.get("/api/v1/auth/me")
    assert shared.status_code == 200
    assert shared.json()["owner_id"] == created.json()["owner_id"]
    assert shared.json()["issuer"] == "local"
    assert client.post("/api/v1/auth/local/logout", headers={"origin": ORIGIN}).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


@pytest.mark.parametrize("field", BANNED)
def test_caller_supplied_owner_fields_are_422(field: str):
    client, factory, _ = _harness()
    response = client.post(
        "/api/v1/auth/local/register",
        json={"username": "alice", "password": PASSWORD, field: "own_attacker"},
        headers={"origin": ORIGIN},
    )
    assert response.status_code == 422
    assert "owner identity fields" in response.text


def test_state_changing_request_with_foreign_origin_is_denied():
    client, factory, _ = _harness()
    response = client.post(
        "/api/v1/auth/local/register",
        json={"username": "alice", "password": PASSWORD},
        headers={"origin": "http://evil.example", "sec-fetch-site": "cross-site"},
    )
    assert response.status_code in (401, 403)
    with factory() as session:
        assert session.query(IdentitySessionRow).count() == 0


def test_login_and_sign_out_revoke_the_session():
    client, *_ = _harness()
    first = _register(client)
    owner_id = first.json()["owner_id"]
    login = client.post(
        "/api/v1/auth/local/login",
        json={"username": " ALICE ", "password": PASSWORD},
        headers={"origin": ORIGIN},
    )
    assert login.status_code == 200
    assert login.json()["owner_id"] == owner_id
    assert client.get("/api/v1/auth/local/me").json()["owner_id"] == owner_id
    logout = client.post("/api/v1/auth/local/logout", headers={"origin": ORIGIN})
    assert logout.status_code == 200
    assert logout.json()["authenticated"] is False
    assert client.get("/api/v1/auth/local/me").status_code == 401


def test_expired_session_is_denied():
    client, factory, setting = _harness(session_ttl_seconds=1)
    assert _register(client).status_code == 201
    with factory() as session:
        for row in session.query(IdentitySessionRow).all():
            row.expires_at = int(time.time()) - 1
        session.commit()
    denied = client.get("/api/v1/auth/local/me")
    assert denied.status_code == 401


def test_guest_transfer_slot_is_never_written_or_moved():
    client, factory, _ = _harness()
    with factory() as session:
        session.add(
            GuestTransferRow(
                guest_owner_id="own_" + "a" * 32,
                dest_owner_id=None,
                created_at=int(time.time()),
                consumed_at=None,
            )
        )
        session.commit()
    assert _register(client).status_code == 201
    assert client.post(
        "/api/v1/auth/local/guest-link",
        json={},
        headers={"origin": ORIGIN},
    ).status_code == 404
    with factory() as session:
        rows = session.query(GuestTransferRow).all()
        assert len(rows) == 1
        assert rows[0].dest_owner_id is None and rows[0].consumed_at is None
