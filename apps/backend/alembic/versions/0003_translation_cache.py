"""Add translation_cache table

Revision ID: 0003_translation_cache
Revises: 0002_transcripts
Create Date: 2026-09-13
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_translation_cache"
down_revision: Union[str, Sequence[str], None] = "0002_transcripts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "translation_cache",
        sa.Column("key", sa.String(length=64), primary_key=True),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("target", sa.String(length=16), nullable=False),
        sa.Column("text_en", sa.Text(), nullable=False),
        sa.Column("text_vi", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("translation_cache")
