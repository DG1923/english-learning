"""#95 — SQLAlchemy adapter for local accounts.

The profile (parent) is explicitly flushed before the credential (child) in
one transaction. On PostgreSQL SQLAlchemy's unit-of-work otherwise attempted
the child INSERT first, producing a false `DuplicateUsername` from the FK
violation on a learner's *first* signup. Only the real username UNIQUE
violation is classified as a duplicate; every other integrity failure stays
distinct as ``LocalAccountIntegrityError``.
"""
from __future__ import annotations

from typing import Callable

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.infra.db.models import LocalAuthIdentityRow, UserProfileRow
from english_learning_api.shared.exception.exceptions import (
    DuplicateUsername,
    LocalAccountIntegrityError,
)

_DUPLICATE_CONSTRAINT = "uq_local_identity_username_norm"


def _is_duplicate_username(exc: IntegrityError) -> bool:
    """Classify by the actual constraint, never by every IntegrityError."""
    original = exc.orig
    constraint = getattr(getattr(original, "diag", None), "constraint_name", None)
    if constraint:
        return constraint == _DUPLICATE_CONSTRAINT
    message = str(original).upper()
    return "LOCAL_AUTH_IDENTITIES.USERNAME_NORM" in message and "UNIQUE" in message


class SqlAlchemyLocalAccountStore:
    def __init__(self, session_factory: sessionmaker[Session] | Callable[[], Session]):
        self._factory = session_factory

    def register(
        self, owner_id: str, username_norm: str, password_hash: str, now: int
    ) -> None:
        with self._factory() as session:
            try:
                session.add(UserProfileRow(owner_id=owner_id, created_at=now))
                session.flush()  # parent first, same transaction
                session.add(
                    LocalAuthIdentityRow(
                        owner_id=owner_id,
                        username_norm=username_norm,
                        password_hash=password_hash,
                        created_at=now,
                    )
                )
                session.flush()
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                if _is_duplicate_username(exc):
                    raise DuplicateUsername("username already registered") from exc
                raise LocalAccountIntegrityError("local account insert failed") from exc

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
                raise LocalAccountIntegrityError("local account no longer exists")
            session.commit()
