"""Add private Courses ingestion tables (#100)

Revision ID: 0007_courses_ingestion
Revises: 0006_local_account_identity
Create Date: 2026-11-29

Strictly additive: two owner-scoped tables, no existing column, constraint or
row is altered. ``if_not_exists``/``if_exists`` are deliberate: the service also
calls ``Base.metadata.create_all()`` at startup, so these tables may already
exist before Alembic reaches this revision. Downgrade drops exactly these two
tables. No raw document bytes are stored: only the content hash, job state,
lease and extracted text slices.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_courses_ingestion"
down_revision: Union[str, Sequence[str], None] = "0006_local_account_identity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "courses_ingestion_jobs",
        sa.Column("job_id", sa.String(length=32), primary_key=True),
        sa.Column("owner_id", sa.String(length=64), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("client_request_id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("failure_reason", sa.String(length=64), nullable=True),
        sa.Column("item_count", sa.Integer(), nullable=False),
        sa.Column("lease_token", sa.String(length=128), nullable=True),
        sa.Column("lease_expires_at", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "owner_id", "content_sha256", name="uq_courses_ingestion_owner_sha"
        ),
        if_not_exists=True,
    )
    op.create_index(
        "ix_courses_ingestion_jobs_owner_id",
        "courses_ingestion_jobs",
        ["owner_id"],
        unique=False,
        if_not_exists=True,
    )
    op.create_table(
        "courses_ingestion_items",
        sa.Column("job_id", sa.String(length=32), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["job_id"],
            ["courses_ingestion_jobs.job_id"],
            ondelete="CASCADE",
            name="fk_courses_ingestion_item_job",
        ),
        sa.PrimaryKeyConstraint(
            "job_id", "position", name="pk_courses_ingestion_item"
        ),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("courses_ingestion_items", if_exists=True)
    op.drop_index(
        "ix_courses_ingestion_jobs_owner_id",
        table_name="courses_ingestion_jobs",
        if_exists=True,
    )
    op.drop_table("courses_ingestion_jobs", if_exists=True)
