"""add judge columns to reviews and review_comments

Revision ID: 006
Revises: 005
"""

from alembic import op
import sqlalchemy as sa

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("review_comments", sa.Column("confidence_score", sa.Integer(), nullable=True))
    op.add_column("reviews", sa.Column("original_finding_count", sa.Integer(), nullable=True))
    op.add_column("reviews", sa.Column("filtered_finding_count", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("reviews", "filtered_finding_count")
    op.drop_column("reviews", "original_finding_count")
    op.drop_column("review_comments", "confidence_score")
