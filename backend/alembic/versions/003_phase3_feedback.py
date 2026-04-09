"""phase 3: feedback loop, incremental review, suppression

Revision ID: 003
Revises: 002
Create Date: 2026-04-09
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("reviews", sa.Column("head_sha", sa.String(40), nullable=True))

    op.add_column("agent_knowledge", sa.Column("suppressed", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_agent_knowledge_suppressed", "agent_knowledge", ["suppressed"])

    op.create_table(
        "review_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("review_comment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("review_comments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("review_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False),
        sa.Column("repository_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("github_comment_id", sa.BigInteger(), nullable=False),
        sa.Column("signal", sa.String(32), nullable=False),
        sa.Column("feedback_text", sa.Text(), nullable=True),
        sa.Column("developer_login", sa.String(256), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_review_feedback_github_comment_id", "review_feedback", ["github_comment_id"])
    op.create_index("ix_review_feedback_repository_id", "review_feedback", ["repository_id"])
    op.create_index("ix_review_feedback_review_id", "review_feedback", ["review_id"])


def downgrade() -> None:
    op.drop_index("ix_review_feedback_review_id", table_name="review_feedback")
    op.drop_index("ix_review_feedback_repository_id", table_name="review_feedback")
    op.drop_index("ix_review_feedback_github_comment_id", table_name="review_feedback")
    op.drop_table("review_feedback")

    op.drop_index("ix_agent_knowledge_suppressed", table_name="agent_knowledge")
    op.drop_column("agent_knowledge", "suppressed")

    op.drop_column("reviews", "head_sha")
