"""#95 — additive 0006 migration and default-off local-account settings.

SQLite here is the fast RED/GREEN loop; the isolated synthetic PostgreSQL proof
is a separate, explicitly targeted run (the #94 harness). No learner data.
"""
from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from english_learning_api.shared.settings.identity import IdentitySetting

_BACKEND = Path(__file__).resolve().parents[1]
_NEW_TABLES = {"user_profiles", "local_auth_identities", "guest_transfers"}


def _config() -> Config:
    config = Config(str(_BACKEND / "alembic.ini"))
    config.set_main_option("script_location", str(_BACKEND / "alembic"))
    return config


def test_local_account_is_default_off() -> None:
    setting = IdentitySetting()
    assert setting.local_enabled is False
    assert setting.app_origin == ""


def test_0006_is_additive_and_reversible(tmp_path, monkeypatch) -> None:
    url = f"sqlite:///{tmp_path / 'migration.sqlite3'}"
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(_config(), "0005_shadowing_cursor")
    engine = create_engine(url)
    before = set(inspect(engine).get_table_names())
    assert _NEW_TABLES.isdisjoint(before)

    # Pin to this revision: 0007_courses_ingestion is now a later head.
    command.upgrade(_config(), "0006_local_account_identity")
    inspector = inspect(create_engine(url))
    assert set(inspector.get_table_names()) - before == _NEW_TABLES
    assert {c["name"] for c in inspector.get_columns("user_profiles")} == {
        "owner_id",
        "created_at",
    }
    assert {c["name"] for c in inspector.get_columns("local_auth_identities")} == {
        "owner_id",
        "username_norm",
        "password_hash",
        "created_at",
    }
    assert {c["name"] for c in inspector.get_columns("guest_transfers")} == {
        "guest_owner_id",
        "dest_owner_id",
        "created_at",
        "consumed_at",
    }

    command.downgrade(_config(), "0005_shadowing_cursor")
    assert set(inspect(create_engine(url)).get_table_names()) == before
