"""#95 — SQLAlchemy adapter for local accounts.

Profile and credential rows are committed together; the UNIQUE constraint on
`username_norm` is the atomic duplicate guard on both SQLite and PostgreSQL.
"""
from __future__ import annotations

from typing import Callable

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.local_account.errors import DuplicateUsername
from english_learning_api.infra.db.models import LocalAuthIdentityRow, UserProfileRow


class SqlAlchemyLocalAccountStore:
    def __init__(self, session_factory: sessionmaker[Session] | Callable[[], Session]):
        self._factory = session_factory

    def register(
        self, owner_id: str, username_norm: str, password_hash: str, now: int
    ) -> None:
        with self._factory() as session:
            session.add(UserProfileRow(owner_id=owner_id, created_at=now))
            session.add(
                LocalAuthIdentityRow(
                    owner_id=owner_id,
                    username_norm=username_norm,
                    password_hash=password_hash,
                    created_at=now,
                )
            )
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise DuplicateUsername("username already registered") from exc

    def authenticate(self, username_norm: str) -> tuple[str, str] | None:
        with self._factory() as session:
            row = (
                session.query(LocalAuthIdentityRow)
                .filter(LocalAuthIdentityRow.username_norm == username_norm)
                .one_or_none()
            )
            return (row.owner_id, row.password_hash) if row is not None else None

    def update_password_hash(self, owner_id: str, password_hash: str) -> None:
        with self._factory() as session:
            result = session.execute(
                update(LocalAuthIdentityRow)
                .where(LocalAuthIdentityRow.owner_id == owner_id)
                .values(password_hash=password_hash)
            )
            if result.rowcount != 1:
                raise DuplicateUsername("local account no longer exists")
            session.commit()
