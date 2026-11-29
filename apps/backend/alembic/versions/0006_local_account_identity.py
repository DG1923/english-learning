"""Add default-off local account identity tables (#95)

Revision ID: 0006_local_account_identity
Revises: 0005_shadowing_cursor
Create Date: 2026-11-29

Strictly additive: three new tables, no existing column, constraint, index or
row is altered. Guest transfer is a one-time slot marker only; this revision
does not move any guest progress. Downgrade drops exactly these three tables.

`if_not_exists`/`if_exists` are deliberate: this service also calls
``Base.metadata.create_all()`` at startup, so the tables may already exist
before Alembic reaches this revision (both paths must coexist safely).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_local_account_identity"
down_revision: Union[str, Sequence[str], None] = "0005_shadowing_cursor"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("owner_id", sa.String(length=64), primary_key=True),
        sa.Column("created_at", sa.Integer(), nullable=False),
        if_not_exists=True,
    )
    op.create_table(
        "local_auth_identities",
        sa.Column("owner_id", sa.String(length=64), nullable=False),
        sa.Column("username_norm", sa.String(length=128), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["user_profiles.owner_id"],
            ondelete="CASCADE",
            name="fk_local_identity_profile",
        ),
        sa.UniqueConstraint("username_norm", name="uq_local_identity_username_norm"),
        sa.PrimaryKeyConstraint("owner_id", name="pk_local_identity_owner"),
        if_not_exists=True,
    )
    op.create_table(
        "guest_transfers",
        sa.Column("guest_owner_id", sa.String(length=64), primary_key=True),
        sa.Column("dest_owner_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.Integer(), nullable=False),
        sa.Column("consumed_at", sa.Integer(), nullable=True),
        if_not_exists=True,
    )
    op.create_index(
        "ix_guest_transfers_dest",
        "guest_transfers",
        ["dest_owner_id"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_guest_transfers_dest", table_name="guest_transfers", if_exists=True
    )
    op.drop_table("guest_transfers", if_exists=True)
    op.drop_table("local_auth_identities", if_exists=True)
    op.drop_table("user_profiles", if_exists=True)
