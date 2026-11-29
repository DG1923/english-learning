"""Add an additive click-intent Resume cursor to saved videos

Revision ID: 0005_shadowing_cursor
Revises: 0004_shadowing_library
Create Date: 2026-11-29

Additive only: no line row, owner scope, foreign key or existing column changes.
Existing videos are backfilled from their newest line row so an upgrade keeps
the exact Resume target it had before the cursor columns existed.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_shadowing_cursor"
down_revision: Union[str, Sequence[str], None] = "0004_shadowing_library"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shadowing_saved_videos",
        sa.Column("cursor_line_id", sa.String(length=16), nullable=True),
    )
    op.add_column(
        "shadowing_saved_videos",
        sa.Column("cursor_session_id", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "shadowing_saved_videos",
        sa.Column("cursor_sequence", sa.Integer(), nullable=True),
    )
    op.add_column(
        "shadowing_saved_videos",
        sa.Column("cursor_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute(
        """
        UPDATE shadowing_saved_videos
        SET cursor_line_id = (
                SELECT line.sentence_id
                FROM shadowing_line_progress AS line
                WHERE line.owner_id = shadowing_saved_videos.owner_id
                  AND line.video_id = shadowing_saved_videos.video_id
                ORDER BY line.updated_at DESC, line.id DESC
                LIMIT 1
            ),
            cursor_at = (
                SELECT line.updated_at
                FROM shadowing_line_progress AS line
                WHERE line.owner_id = shadowing_saved_videos.owner_id
                  AND line.video_id = shadowing_saved_videos.video_id
                ORDER BY line.updated_at DESC, line.id DESC
                LIMIT 1
            )
        WHERE EXISTS (
            SELECT 1 FROM shadowing_line_progress AS line
            WHERE line.owner_id = shadowing_saved_videos.owner_id
              AND line.video_id = shadowing_saved_videos.video_id
        )
        """
    )


def downgrade() -> None:
    op.drop_column("shadowing_saved_videos", "cursor_at")
    op.drop_column("shadowing_saved_videos", "cursor_sequence")
    op.drop_column("shadowing_saved_videos", "cursor_session_id")
    op.drop_column("shadowing_saved_videos", "cursor_line_id")
