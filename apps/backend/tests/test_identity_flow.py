"""#72 — isolated OIDC login/session/logout verification.

Every case runs against a local synthetic issuer (RS256-signed claims) and the
real Authlib client. No real vendor, no network, no learner data.
"""
from __future__ import annotations

import time
from dataclasses import replace
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from english_learning_api.api.app import create_app
from english_learning_api.api.helpers.exception_handler import register_exception_handlers
from english_learning_api.api.routers.v1.auth_router import router as auth_router
from english_learning_api.application.identity_application import IdentityApplication
from english_learning_api.infra.db import get_session_factory, reset_db_engine_for_tests
from english_learning_api.infra.identity.oidc_client import AuthlibOidcClient
from english_learning_api.infra.identity.session_store import SqlAlchemyIdentityStore
from english_learning_api.shared.settings.identity import IdentitySetting

from tests.fixtures.local_issuer import (
    IssuerConfig,
    create_issuer_app,
    free_port,
    start_issuer,
    stop_issuer,
)

ISSUER = "http://127.0.0.1:8001"  # placeholder; each harness gets a fresh port
REDIRECT = "http://127.0.0.1:8000/api/v1/auth/callback"
ORIGIN = "http://127.0.0.1:8000"

_STOPPERS: list[tuple[object, object]] = []


@pytest.fixture(autouse=True)
def _stop_issuers():
    yield
    while _STOPPERS:
        server, thread = _STOPPERS.pop()
        stop_issuer(server, thread)  # type: ignore[arg-type]


def _setting(**overrides: object) -> IdentitySetting:
    base: dict[str, object] = {
        "enabled": True,
        "issuer": ISSUER,
        "client_id": "s01-app",
        "client_secret": "synthetic-fixture-secret",
        "redirect_uri": REDIRECT,
        "cookie_secure": False,  # loopback dev fixture only
    }
    base.update(overrides)
    return IdentitySetting(**base)  # type: ignore[arg-type]


def _harness(config: IssuerConfig | None = None, **overrides: object):
    reset_db_engine_for_tests()
    port = free_port()
    issuer_url = f"http://127.0.0.1:{port}"
    fixture_config = replace(
        config or IssuerConfig(), issuer=issuer_url, redirect_uri=REDIRECT
    )
    issuer = create_issuer_app(fixture_config)
    server, thread = start_issuer(issuer, port)
    _STOPPERS.append((server, thread))
    issuer_client = TestClient(issuer, follow_redirects=False)
    overrides.setdefault("issuer", issuer_url)
    setting = _setting(**overrides)
    store = SqlAlchemyIdentityStore(get_session_factory())
    application = IdentityApplication(
        setting, store, AuthlibOidcClient(setting)
    )
    app = FastAPI()
    app.state.identity_application = application
    register_exception_handlers(app)
    app.include_router(auth_router)
    client = TestClient(app, follow_redirects=False)
    return client, issuer_client, application, store, setting


def _login(client: TestClient, issuer_client: TestClient, account: str = "a"):
    start = client.get("/api/v1/auth/login")
    assert start.status_code == 302
    location = start.headers["location"]
    issuer_url = client.app.state.identity_application.settings.issuer
    assert location.startswith(f"{issuer_url}/authorize")
    query = parse_qs(urlparse(location).query)
    assert query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"] and query["state"] and query["nonce"]
    chosen = issuer_client.get(
        f"{urlparse(location).path}?{urlparse(location).query}&account={account}"
    )
    assert chosen.status_code == 302
    callback = urlparse(chosen.headers["location"])
    return client.get(f"{callback.path}?{callback.query}"), start, query


def test_login_sets_opaque_cookie_without_any_provider_token() -> None:
    client, issuer_client, *_ = _harness()
    response, _, _ = _login(client, issuer_client, "a")
    assert response.status_code == 302
    cookie_header = response.headers.get("set-cookie", "")
    assert "el_session=" in cookie_header
    assert "HttpOnly" in cookie_header
    assert "SameSite=lax" in cookie_header
    # No ID/access/refresh token is ever placed in a browser cookie.
    for leaked in ("id_token", "synthetic-access", "synthetic-refresh", "eyJ"):
        assert leaked not in cookie_header


def test_secure_cookie_attributes_are_emitted_when_configured() -> None:
    client, issuer_client, *_ = _harness(cookie_secure=True)
    # A Secure cookie is only replayed by the browser over https; use an
    # https base URL so the pending cookie survives the callback round trip.
    secure_client = TestClient(client.app, base_url="https://testserver", follow_redirects=False)
    response, _, _ = _login(secure_client, issuer_client, "a")
    assert response.status_code == 302
    header = response.headers.get("set-cookie", "")
    assert "Secure" in header
    assert "HttpOnly" in header
    assert "SameSite=lax" in header


def test_two_synthetic_accounts_are_stable_and_isolated() -> None:
    client_a, issuer_a, app_a, _, _ = _harness()
    result_a, _, _ = _login(client_a, issuer_a, "a")
    assert result_a.status_code == 302
    me_a = client_a.get("/api/v1/auth/me").json()
    assert me_a["authenticated"] is True
    assert me_a["subject"] == "synthetic-owner-a"
    # Reload/current-session keeps the same owner.
    assert client_a.get("/api/v1/auth/me").json()["owner_id"] == me_a["owner_id"]

    client_b, issuer_b, _, _, _ = _harness()
    result_b, _, _ = _login(client_b, issuer_b, "b")
    assert result_b.status_code == 302
    me_b = client_b.get("/api/v1/auth/me").json()
    assert me_b["subject"] == "synthetic-owner-b"
    assert me_b["owner_id"] != me_a["owner_id"]
    assert app_a.settings.enabled is True


def test_caller_supplied_owner_cannot_select_an_owner() -> None:
    client, issuer_client, *_ = _harness()
    assert _login(client, issuer_client, "a")[0].status_code == 302
    original = client.get("/api/v1/auth/me").json()["owner_id"]
    injected = client.get(
        "/api/v1/auth/me", params={"owner_id": "own-attacker", "user_id": "attacker"}
    ).json()["owner_id"]
    posted = client.request(
        "GET",
        "/api/v1/auth/me",
        json={"owner": "own-attacker", "account_id": "attacker"},
    ).json()["owner_id"]
    assert injected == original
    assert posted == original


def test_logout_revokes_session_and_requires_same_origin() -> None:
    client, issuer_client, *_ = _harness()
    assert _login(client, issuer_client, "a")[0].status_code == 302
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.post("/api/v1/auth/logout").status_code == 401
    assert client.post(
        "/api/v1/auth/logout", headers={"Origin": "https://attacker.example"}
    ).status_code == 401
    response = client.post("/api/v1/auth/logout", headers={"Origin": ORIGIN})
    assert response.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_rotation_invalidates_previous_session_token() -> None:
    client, issuer_client, _, _, setting = _harness()
    assert _login(client, issuer_client, "a")[0].status_code == 302
    old = client.cookies.get(setting.cookie_name)
    rotated = client.post("/api/v1/auth/rotate", headers={"Origin": ORIGIN})
    assert rotated.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200
    assert client.cookies.get(setting.cookie_name) != old
    stale = TestClient(
        client.app, follow_redirects=False
    )
    stale.cookies.set(setting.cookie_name, old)
    assert stale.get("/api/v1/auth/me").status_code == 401


def test_expired_and_revoked_sessions_are_rejected_at_the_store() -> None:
    _, _, _, store, _ = _harness()
    owner = store.resolve_owner(ISSUER, "subject-a")
    short = store.create_session(owner, ISSUER, "subject-a", ttl=1, now=0)
    assert store.get_session(short, now=0) is not None
    assert store.get_session(short, now=2) is None
    long = store.create_session(owner, ISSUER, "subject-a", ttl=100, now=0)
    assert store.revoke_session(long, now=1) is True
    assert store.get_session(long, now=1) is None


@pytest.mark.parametrize(
    "config,expected",
    [
        (IssuerConfig(issuer=ISSUER, bad_nonce=True), 401),
        (IssuerConfig(issuer=ISSUER, omit_nonce_claim=True), 401),
        (IssuerConfig(issuer=ISSUER, bad_audience=True), 401),
        (IssuerConfig(issuer=ISSUER, bad_issuer=True), 401),
        (IssuerConfig(issuer=ISSUER, expired_token=True), 401),
    ],
)
def test_untrusted_identity_claims_are_rejected(
    config: IssuerConfig, expected: int
) -> None:
    client, issuer_client, *_ = _harness(config)
    response, _, _ = _login(client, issuer_client, "a")
    assert response.status_code == expected
    if expected == 401:
        assert client.get("/api/v1/auth/me").status_code == 401


def test_state_is_single_use_and_bound_to_the_login() -> None:
    client, issuer_client, _, _, setting = _harness()
    start = client.get("/api/v1/auth/login")
    chosen = issuer_client.get(
        f"{urlparse(start.headers['location']).path}?"
        f"{urlparse(start.headers['location']).query}&account=a"
    )
    callback = urlparse(chosen.headers["location"])
    params = parse_qs(callback.query)
    params["state"] = ["attacker-state"]
    tampered = client.get(
        f"{callback.path}?{urlencode_params(params)}"
    )
    assert tampered.status_code == 401
    # The legitimate state is now unusable because pending login was consumed.
    replay = client.get(f"{callback.path}?{callback.query}")
    assert replay.status_code == 401
    assert setting.cookie_name not in replay.headers.get("set-cookie", "")


def urlencode_params(params: dict[str, list[str]]) -> str:
    from urllib.parse import urlencode

    return urlencode({key: values[0] for key, values in params.items()})


def test_no_tokens_are_written_to_logs(caplog: pytest.LogCaptureFixture) -> None:
    client, issuer_client, *_ = _harness()
    with caplog.at_level("DEBUG"):
        response, _, _ = _login(client, issuer_client, "a")
    assert response.status_code == 302
    captured = caplog.text
    for leaked in ("synthetic-access-", "synthetic-refresh-", "id_token"):
        assert leaked not in captured


def test_default_off_app_keeps_public_routes_and_reports_disabled() -> None:
    reset_db_engine_for_tests()
    app = create_app()
    client = TestClient(app, follow_redirects=False)
    assert client.get("/api/v1/auth/config").json()["enabled"] is False
    assert client.get("/api/v1/auth/login").status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401
    # Public shadowing/catalog surfaces are unaffected.
    assert client.get("/api/v1/health").status_code == 200


def test_enabled_without_configuration_fails_closed_at_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reset_db_engine_for_tests()
    monkeypatch.setenv("IDENTITY_ENABLED", "true")
    monkeypatch.delenv("IDENTITY_ISSUER", raising=False)
    with pytest.raises(ValueError, match="missing configuration"):
        create_app()


def test_pending_login_expires() -> None:
    _, _, _, store, _ = _harness()
    owner = store.resolve_owner(ISSUER, "subject-a")
    assert owner.startswith("own_")
    store.create_pending("h", "s", "n", "v", ttl=1, now=0)
    with pytest.raises(Exception):
        store.consume_pending("h", now=2)


def test_utc_clock_constants_are_not_used_for_session_expiry() -> None:
    # Regression guard: expiry must use an injected `now`, not wall-clock reads.
    _, _, _, store, _ = _harness()
    owner = store.resolve_owner(ISSUER, "subject-a")
    token = store.create_session(owner, ISSUER, "subject-a", ttl=5, now=0)
    assert store.get_session(token, now=4) is not None
    assert store.get_session(token, now=6) is None
    assert time.time() > 0
