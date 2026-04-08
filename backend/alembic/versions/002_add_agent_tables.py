"""add agent knowledge table

Revision ID: 002
Revises: 001
Create Date: 2026-04-08
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agent_knowledge",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("uuid_generate_v4()"),
        ),
        sa.Column(
            "repository_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("repositories.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "review_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("reviews.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("domain", sa.String(32), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("pattern_text", sa.Text(), nullable=False),
        sa.Column("file_extension", sa.String(16), nullable=True),
        sa.Column("embedding", Vector(1024), nullable=False),
        sa.Column("usage_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.execute(
        """
        CREATE INDEX ix_agent_knowledge_embedding
        ON agent_knowledge
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
        """
    )
    op.create_index("ix_agent_knowledge_domain", "agent_knowledge", ["domain"])
    op.create_index("ix_agent_knowledge_severity", "agent_knowledge", ["severity"])
    op.create_index("ix_agent_knowledge_repo_id", "agent_knowledge", ["repository_id"])


def downgrade() -> None:
    op.drop_index("ix_agent_knowledge_repo_id", table_name="agent_knowledge")
    op.drop_index("ix_agent_knowledge_severity", table_name="agent_knowledge")
    op.drop_index("ix_agent_knowledge_domain", table_name="agent_knowledge")
    op.drop_index("ix_agent_knowledge_embedding", table_name="agent_knowledge")
    op.drop_table("agent_knowledge")
