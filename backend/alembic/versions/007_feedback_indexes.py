"""add performance indexes for feedback queries

Revision ID: 007
Revises: 006
"""

from alembic import op

revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_review_feedback_repo_signal", "review_feedback", ["repository_id", "signal"])
    op.create_index("ix_review_feedback_created_at", "review_feedback", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_review_feedback_created_at", table_name="review_feedback")
    op.drop_index("ix_review_feedback_repo_signal", table_name="review_feedback")
