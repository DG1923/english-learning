"""#72 — fail-closed configuration for the shared application identity.

TDD RED file: these tests describe the required settings contract before any
identity module exists. Run with:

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
