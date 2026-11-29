"""#95 — local register/login/sign-out application logic (no HTTP, no secrets).

Uses the real SQLAlchemy store, real Argon2id hashing and the reused #72
opaque session store on an isolated in-memory SQLite database.
"""
from __future__ import annotations

import re
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from english_learning_api.application.local_account_application import (
    LocalAccountApplication,
)
from english_learning_api.infra.db import reset_db_engine_for_tests
from english_learning_api.infra.db.models import (
    LocalAuthIdentityRow,
    UserProfileRow,
)
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.infra.local_account.argon2_hasher import Argon2PasswordHasher
from english_learning_api.infra.local_account.local_account_store import (
    SqlAlchemyLocalAccountStore,
)
from english_learning_api.shared.exception.exceptions import (
    DuplicateUsername,
    LocalAccountIntegrityError,
    UnauthorizedException,
    ValidationException,
)
from english_learning_api.shared.settings.identity import IdentitySetting

_PASSWORD = "a long synthetic passphrase"


def _application(url: str | None = None):
    factory = reset_db_engine_for_tests(url or "sqlite:///:memory:")
    setting = IdentitySetting(local_enabled=True, app_origin="http://127.0.0.1:8000")
    application = LocalAccountApplication(
        settings=setting,
        accounts=SqlAlchemyLocalAccountStore(factory),
        hasher=Argon2PasswordHasher(),
        sessions=SqlAlchemyIdentityStore(factory),
    )
    return application, factory


def _rows(factory, model):
    with factory() as session:
        return session.query(model).all()


def test_register_normalizes_username_and_issues_local_session():
    app, factory = _application()
    result = app.register("  Alice  ", _PASSWORD)
    assert re.fullmatch(r"own_[0-9a-f]{32}", result.owner_id)
    assert len(result.owner_id) == 36
    assert result.principal.issuer == "local"
    assert result.principal.subject == "alice"
    assert app.sessions.get_session(result.session_token, int(time.time())) is not None

    identities = _rows(factory, LocalAuthIdentityRow)
    assert len(identities) == 1
    assert identities[0].username_norm == "alice"
    assert identities[0].owner_id == result.owner_id
    assert identities[0].password_hash.startswith("$argon2id$")
    assert _PASSWORD not in identities[0].password_hash
    assert len(_rows(factory, UserProfileRow)) == 1


def test_duplicate_username_variants_leave_no_orphan_profile():
    app, factory = _application()
    app.register("Alice", _PASSWORD)
    with pytest.raises(DuplicateUsername):
        app.register("ALICE", "another synthetic passphrase")
    assert len(_rows(factory, LocalAuthIdentityRow)) == 1
    assert len(_rows(factory, UserProfileRow)) == 1


def test_concurrent_duplicate_registration_has_exactly_one_winner(tmp_path):
    # File-backed DB gives each thread a real connection; the in-memory
    # StaticPool shares one connection and cannot represent concurrent commits.
    app, factory = _application(f"sqlite:///{tmp_path / 'concurrent.sqlite3'}")

    def attempt() -> str:
        try:
            app.register("ALICE", _PASSWORD)
            return "ok"
        except DuplicateUsername:
            return "duplicate"

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(lambda _: attempt(), range(8)))
    assert outcomes.count("ok") == 1
    assert outcomes.count("duplicate") == 7
    assert len(_rows(factory, LocalAuthIdentityRow)) == 1


def test_non_duplicate_integrity_error_is_not_classified_as_duplicate():
    app, _ = _application()
    registered = app.register("alice", _PASSWORD)
    with pytest.raises(LocalAccountIntegrityError) as raised:
        app.accounts.register(
            registered.owner_id,  # existing parent PK, not a username clash
            "someone-else",
            "$argon2id$diagnostic",
            int(time.time()),
        )
    assert not isinstance(raised.value, DuplicateUsername)


def test_login_reuses_owner_and_rejects_wrong_password():
    app, _ = _application()
    registered = app.register("alice", _PASSWORD)
    logged_in = app.login(" ALICE ", _PASSWORD)
    assert logged_in.owner_id == registered.owner_id
    with pytest.raises(UnauthorizedException):
        app.login("alice", "not the password")


def test_sign_out_revokes_the_session():
    app, _ = _application()
    result = app.register("alice", _PASSWORD)
    assert app.sessions.get_session(result.session_token, int(time.time())) is not None
    app.sign_out(result.session_token)
    assert app.sessions.get_session(result.session_token, int(time.time())) is None


def test_weak_password_and_bad_username_are_rejected():
    app, factory = _application()
    with pytest.raises(ValidationException):
        app.register("alice", "short")
    with pytest.raises(ValidationException):
        app.register("a", _PASSWORD)
    assert _rows(factory, UserProfileRow) == []
