"""#95 L2 regressions on isolated, Alembic-schema'd PostgreSQL only.

Set C1_95_TEST_DATABASE_URL to a throwaway postgresql+psycopg URL whose schema
was created by ``alembic upgrade head`` (app startup adds the identity tables).
No direct DB seeding is used for the register proofs: every account is created
through the real HTTP router. Skipped otherwise.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from english_learning_api.api.helpers.exception_handler import register_exception_handlers
from english_learning_api.api.routers.v1.local_auth_router import router as local_router
from english_learning_api.application.identity_application import IdentityApplication
from english_learning_api.application.local_account_application import (
    LocalAccountApplication,
)
from english_learning_api.infra.db.models import Base, LocalAuthIdentityRow, UserProfileRow
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.infra.local_account.argon2_hasher import Argon2PasswordHasher
from english_learning_api.infra.local_account.local_account_store import (
    SqlAlchemyLocalAccountStore,
)
from english_learning_api.shared.exception.exceptions import (
    DuplicateUsername,
    LocalAccountIntegrityError,
)
from english_learning_api.shared.settings.identity import IdentitySetting

URL = os.environ.get("C1_95_TEST_DATABASE_URL", "")
ORIGIN = "http://127.0.0.1:8000"
PASSWORD = "a synthetic postgres passphrase"
pytestmark = pytest.mark.skipif(not URL, reason="isolated C1_95_TEST_DATABASE_URL not provided")


def _app():
    engine = create_engine(URL, pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)  # app-startup schema path, never seeding rows
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    setting = IdentitySetting(
        local_enabled=True, app_origin=ORIGIN, cookie_secure=False
    )
    sessions = SqlAlchemyIdentityStore(factory)
    local = LocalAccountApplication(
        setting, SqlAlchemyLocalAccountStore(factory), Argon2PasswordHasher(), sessions
    )
    app = FastAPI()
    app.state.local_account_application = local
    app.state.identity_application = IdentityApplication(setting, sessions)
    register_exception_handlers(app)
    app.include_router(local_router)
    return app, factory, local


def _client(app: FastAPI) -> TestClient:
    return TestClient(app, follow_redirects=False)


def _register(client: TestClient, username: str) -> tuple[object, str]:
    response = client.post(
        "/api/v1/auth/local/register",
        json={"username": username, "password": PASSWORD},
        headers={"origin": ORIGIN},
    )
    return response, response.headers.get("set-cookie", "")


def test_first_signup_via_http_succeeds_on_postgres() -> None:
    app, factory, _ = _app()
    with factory() as session:
        profiles_before = session.query(UserProfileRow).count()
        identities_before = session.query(LocalAuthIdentityRow).count()
    name = "pgfirst-" + uuid.uuid4().hex[:12]
    response, cookie = _register(_client(app), name)
    assert response.status_code == 201, response.text
    assert re.fullmatch(r"own_[0-9a-f]{32}", response.json()["owner_id"])
    assert "el_session=" in cookie
    with factory() as session:
        assert session.query(UserProfileRow).count() == profiles_before + 1
        assert session.query(LocalAuthIdentityRow).count() == identities_before + 1


def test_concurrent_normalized_duplicates_one_success_one_conflict() -> None:
    app, factory, _ = _app()
    stem = "pgdup-" + uuid.uuid4().hex[:12]
    with factory() as session:
        before = session.query(UserProfileRow).count()

    def post(username: str) -> int:
        return _register(_client(app), username)[0].status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(
            pool.map(lambda name: post(name), [f" {stem} ", stem.upper()])
        )
    assert sorted(statuses) == [201, 409]
    with factory() as session:
        # exactly one committed account; the loser's parent row rolled back
        assert session.query(UserProfileRow).count() == before + 1
        assert (
            session.query(LocalAuthIdentityRow)
            .filter(LocalAuthIdentityRow.username_norm == stem)
            .count()
            == 1
        )


def test_non_duplicate_integrity_failure_is_distinct() -> None:
    app, factory, local = _app()
    name = "pgint-" + uuid.uuid4().hex[:12]
    response, _ = _register(_client(app), name)
    assert response.status_code == 201
    owner_id = response.json()["owner_id"]
    with pytest.raises(LocalAccountIntegrityError) as raised:
        local.accounts.register(
            owner_id,  # existing primary key -> parent PK violation, not a name clash
            "other-" + uuid.uuid4().hex[:12],
            "$argon2id$diagnostic",
            int(time.time()),
        )
    assert not isinstance(raised.value, DuplicateUsername)


def test_persist_before_restart() -> None:
    if os.environ.get("C1_95_PERSIST_PHASE") != "before":
        pytest.skip("restart phase=after")
    path = Path(os.environ["C1_95_PERSIST_FILE"])
    app, _, _ = _app()
    response, cookie = _register(_client(app), "pgrestart-" + uuid.uuid4().hex[:12])
    assert response.status_code == 201, response.text
    path.write_text(
        json.dumps(
            {
                "owner_id": response.json()["owner_id"],
                "cookie": cookie.split(";")[0],
                "username": response.json()["username"],
            }
        ),
        encoding="utf-8",
    )


def test_persist_after_restart() -> None:
    if os.environ.get("C1_95_PERSIST_PHASE") != "after":
        pytest.skip("restart phase=before")
    path = Path(os.environ["C1_95_PERSIST_FILE"])
    saved = json.loads(path.read_text(encoding="utf-8"))
    app, _, _ = _app()  # brand-new process/app on the restarted database
    client = _client(app)
    client.cookies.set("el_session", saved["cookie"].split("=", 1)[1])
    me = client.get("/api/v1/auth/local/me")
    assert me.status_code == 200, me.text
    assert me.json()["owner_id"] == saved["owner_id"]
    login = client.post(
        "/api/v1/auth/local/login",
        json={"username": saved["username"], "password": PASSWORD},
        headers={"origin": ORIGIN},
    )
    assert login.status_code == 200
    assert login.json()["owner_id"] == saved["owner_id"]
