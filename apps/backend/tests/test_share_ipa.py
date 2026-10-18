from __future__ import annotations

import pytest

from english_learning_api.infra.ipa.ipa_g2p import backend_available, g2p


pytestmark = pytest.mark.skipif(
    not backend_available(), reason="no G2P backend available"
)


def test_g2p_think_contains_theta() -> None:
    assert "θ" in g2p("think")


def test_g2p_hello_world_returns_two_tokens() -> None:
    assert len(g2p("hello world").split()) == 2


def test_g2p_empty_returns_empty() -> None:
    assert g2p("") == ""
    assert g2p("   ") == ""


def test_g2p_never_raises_on_bad_input() -> None:
    # Should not raise even for weird input.
    assert isinstance(g2p(""), str)
