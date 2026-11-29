"""#72 — fail-closed configuration for the shared application identity.

Run with:

    uv --directory apps/backend run --frozen --group dev pytest -q tests/test_identity_settings.py
"""
from __future__ import annotations

import pytest

from english_learning_api.shared.settings.identity import IdentitySetting


def test_identity_is_default_off_with_safe_cookie_defaults() -> None:
    setting = IdentitySetting()
    assert setting.enabled is False
    assert setting.cookie_secure is True
    assert setting.cookie_httponly is True
    assert setting.cookie_samesite == "lax"
    # Default-off means validation is a no-op: the app boots unchanged.
    setting.validate_configuration()


@pytest.mark.parametrize(
    "overrides",
    [
        {"enabled": True},
        {"enabled": True, "issuer": "https://issuer.test", "client_id": "app"},
        {"enabled": True, "issuer": "https://issuer.test", "client_id": "app", "client_secret": "s", "redirect_uri": "http://app.test/api/v1/auth/callback"},
    ],
)
def test_enabled_identity_fails_closed_when_configuration_is_incomplete(
    overrides: dict[str, object],
) -> None:
    setting = IdentitySetting(**overrides)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        setting.validate_configuration()


def test_allowed_origin_is_derived_from_fixed_callback() -> None:
    setting = IdentitySetting(
        enabled=True,
        issuer="https://issuer.test",
        client_id="app",
        client_secret="s",
        redirect_uri="https://app.test:8443/api/v1/auth/callback",
        post_login_path="/",
    )
    assert setting.allowed_origin == "https://app.test:8443"
    assert setting.redirect_origin == "https://app.test:8443"


def test_disabled_identity_never_exposes_a_secret() -> None:
    setting = IdentitySetting()
    assert setting.client_secret == ""
    assert "secret" not in setting.public_dict()


def _enabled_base(**overrides: object) -> IdentitySetting:
    base: dict[str, object] = {
        "enabled": True,
        "issuer": "https://issuer.test",
        "client_id": "s01-app",
        "client_secret": "fixture-only",
        "redirect_uri": "https://app.test/api/v1/auth/callback",
    }
    base.update(overrides)
    return IdentitySetting(**base)  # type: ignore[arg-type]


def test_insecure_cookies_rejected_for_non_loopback_https_origin() -> None:
    setting = _enabled_base(cookie_secure=False)
    assert setting.allowed_origin == "https://app.test"
    with pytest.raises(ValueError, match="loopback"):
        setting.validate_configuration()


@pytest.mark.parametrize(
    "origin",
    [
        "http://127.0.0.1:5174",
        "http://localhost:5174",
        "http://[::1]:5174",
        "http://127.0.0.1",
    ],
)
def test_insecure_cookies_allowed_only_for_supported_loopback_origins(origin: str) -> None:
    setting = _enabled_base(issuer=origin, redirect_uri=f"{origin}/api/v1/auth/callback", cookie_secure=False)
    setting.validate_configuration()
    assert setting.cookie_secure is False


@pytest.mark.parametrize(
    "origin",
    ["http://127.0.0.2:5174", "http://app.localhost:5174", "http://app.test:5174"],
)
def test_loopback_lookalikes_are_not_dev_origins(origin: str) -> None:
    setting = _enabled_base(issuer=origin, redirect_uri=f"{origin}/api/v1/auth/callback", cookie_secure=False)
    with pytest.raises(ValueError, match="loopback"):
        setting.validate_configuration()


def test_secure_cookie_is_the_default_for_a_non_loopback_config() -> None:
    setting = _enabled_base()
    assert setting.cookie_secure is True
    setting.validate_configuration()
    assert setting.public_dict()["cookie_secure"] is True
