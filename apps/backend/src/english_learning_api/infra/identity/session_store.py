"""#72 — opaque, server-side sessions on the existing SQLAlchemy/SQLite stack.

Only SHA-256 digests of session handles are stored. No ID/access/refresh
token, password or caller-selected owner is persisted here. Sessions are
single-purpose: expire, revoke and rotate are explicit operations.
"""
from __future__ import annotations

import hashlib
import secrets
import time
from typing import Callable

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session, sessionmaker

from english_learning_api.domain.identity.models import (
    PendingLogin,
    Principal,
    SessionIdentity,
)
from english_learning_api.infra.db.models import (
    IdentityOwnerRow,
    IdentityPendingRow,
    IdentitySessionRow,
)
from english_learning_api.shared.exception.exceptions import UnauthorizedException


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class SqlAlchemyIdentityStore:
    def __init__(self, session_factory: sessionmaker[Session] | Callable[[], Session]):
        self._factory = session_factory

    def create_pending(
        self, handle: str, state: str, nonce: str, verifier: str, ttl: int, now: int
    ) -> None:
        with self._factory() as session:
            session.add(
                IdentityPendingRow(
                    handle_hash=_digest(handle),
                    state=state,
                    nonce=nonce,
                    code_verifier=verifier,
                    created_at=now,
                    expires_at=now + ttl,
                    consumed_at=None,
                )
            )
            session.commit()

    def consume_pending(self, handle: str, now: int) -> PendingLogin:
        if not handle:
            raise UnauthorizedException("missing pending login")
        digest = _digest(handle)
        # One atomic conditional claim: only one transaction can set
        # consumed_at from NULL, so exactly one caller wins the login.
        claim = (
            update(IdentityPendingRow)
            .where(
                IdentityPendingRow.handle_hash == digest,
                IdentityPendingRow.consumed_at.is_(None),
                IdentityPendingRow.expires_at > now,
            )
            .values(consumed_at=now)
            .returning(
                IdentityPendingRow.state,
                IdentityPendingRow.nonce,
                IdentityPendingRow.code_verifier,
                IdentityPendingRow.created_at,
                IdentityPendingRow.expires_at,
            )
        )
        with self._factory() as session:
            row = session.execute(claim).mappings().one_or_none()
            if row is None:
                raise UnauthorizedException("invalid, expired or reused login")
            session.commit()
            return PendingLogin(
                handle=handle,
                state=row["state"],
                nonce=row["nonce"],
                code_verifier=row["code_verifier"],
                created_at=row["created_at"],
                expires_at=row["expires_at"],
            )

    def resolve_owner(self, issuer: str, subject: str) -> str:
        if not issuer or not subject:
            raise UnauthorizedException("unverified identity cannot be mapped")
        with self._factory() as session:
            row = (
                session.query(IdentityOwnerRow)
                .filter(
                    IdentityOwnerRow.issuer == issuer,
                    IdentityOwnerRow.subject == subject,
                )
                .first()
            )
            if row is not None:
                return row.owner_id
        owner_id = "own_" + secrets.token_hex(16)
        for attempt in range(3):
            try:
                with self._factory() as session:
                    session.add(
                        IdentityOwnerRow(
                            owner_id=owner_id,
                            issuer=issuer,
                            subject=subject,
                            created_at=int(time.time()),
                        )
                    )
                    session.commit()
                    return owner_id
            except IntegrityError:
                # A concurrent first login won UNIQUE(issuer, subject). Read
                # its committed owner rather than surfacing a 500.
                with self._factory() as session:
                    winner = (
                        session.query(IdentityOwnerRow)
                        .filter(
                            IdentityOwnerRow.issuer == issuer,
                            IdentityOwnerRow.subject == subject,
                        )
                        .one_or_none()
                    )
                    if winner is not None:
                        return winner.owner_id
            except OperationalError as exc:
                if "locked" not in str(exc).lower() or attempt == 2:
                    raise
        raise UnauthorizedException("could not resolve a stable owner")

    def create_session(
        self, owner_id: str, issuer: str, subject: str, ttl: int, now: int
    ) -> str:
        token = secrets.token_urlsafe(48)
        with self._factory() as session:
            session.add(
                IdentitySessionRow(
                    token_hash=_digest(token),
                    owner_id=owner_id,
                    issuer=issuer,
                    subject=subject,
                    issued_at=now,
                    expires_at=now + ttl,
                    rotated_at=None,
                    revoked_at=None,
                )
            )
            session.commit()
        return token

    def _active_row(
        self, session: Session, token: str, now: int
    ) -> IdentitySessionRow | None:
        if not token:
            return None
        row = (
            session.query(IdentitySessionRow)
            .filter(IdentitySessionRow.token_hash == _digest(token))
            .first()
        )
        if row is None or row.revoked_at is not None or row.expires_at <= now:
            return None
        return row

    def get_session(self, token: str, now: int) -> Principal | None:
        with self._factory() as session:
            row = self._active_row(session, token, now)
            if row is None:
                return None
            return Principal(
                owner_id=row.owner_id, issuer=row.issuer, subject=row.subject
            )

    def identity_of(self, token: str, now: int) -> SessionIdentity | None:
        with self._factory() as session:
            row = self._active_row(session, token, now)
            if row is None:
                return None
            return SessionIdentity(
                owner_id=row.owner_id, issuer=row.issuer, subject=row.subject
            )

    def revoke_session(self, token: str | None, now: int) -> bool:
        if not token:
            return False
        revoke = (
            update(IdentitySessionRow)
            .where(
                IdentitySessionRow.token_hash == _digest(token),
                IdentitySessionRow.revoked_at.is_(None),
                IdentitySessionRow.expires_at > now,
            )
            .values(revoked_at=now)
        )
        with self._factory() as session:
            result = session.execute(revoke)
            if result.rowcount != 1:
                return False
            session.commit()
            return True

    def rotate_session(self, token: str | None, now: int, ttl: int) -> str | None:
        if not token:
            return None
        new_token = secrets.token_urlsafe(48)
        rotate = (
            update(IdentitySessionRow)
            .where(
                IdentitySessionRow.token_hash == _digest(token),
                IdentitySessionRow.revoked_at.is_(None),
                IdentitySessionRow.expires_at > now,
            )
            .values(
                token_hash=_digest(new_token),
                issued_at=now,
                expires_at=now + ttl,
                rotated_at=now,
            )
        )
        with self._factory() as session:
            result = session.execute(rotate)
            if result.rowcount != 1:
                return None
            session.commit()
            return new_token
