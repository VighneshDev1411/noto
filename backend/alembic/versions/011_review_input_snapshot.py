"""add input_snapshot to reviews and make job_id nullable

Revision ID: 011
Revises: 010
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "011"
down_revision = "010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("reviews", sa.Column("input_snapshot", JSONB, nullable=True))
    op.alter_column("reviews", "job_id", nullable=True)


def downgrade() -> None:
    op.alter_column("reviews", "job_id", nullable=False)
    op.drop_column("reviews", "input_snapshot")
