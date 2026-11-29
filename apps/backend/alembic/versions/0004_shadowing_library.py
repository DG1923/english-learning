"""Add owner-scoped shadowing saved videos and line progress

Revision ID: 0004_shadowing_library
Revises: 0003_translation_cache
Create Date: 2026-11-29
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_shadowing_library"
down_revision: Union[str, Sequence[str], None] = "0003_translation_cache"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "shadowing_saved_videos",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("owner_id", sa.String(length=128), nullable=False),
        sa.Column("video_id", sa.String(length=11), nullable=False),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "owner_id", "video_id", name="uq_shadowing_saved_owner_video"
        ),
    )
    op.create_table(
        "shadowing_line_progress",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("owner_id", sa.String(length=128), nullable=False),
        sa.Column("video_id", sa.String(length=11), nullable=False),
        sa.Column("sentence_id", sa.String(length=16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "owner_id",
            "video_id",
            "sentence_id",
            name="uq_shadowing_line_owner_video_line",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "video_id"],
            ["shadowing_saved_videos.owner_id", "shadowing_saved_videos.video_id"],
            ondelete="CASCADE",
            name="fk_shadowing_line_saved_video",
        ),
    )


def downgrade() -> None:
    op.drop_table("shadowing_line_progress")
    op.drop_table("shadowing_saved_videos")
