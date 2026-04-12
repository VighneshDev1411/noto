"""replace ivfflat with hnsw index on agent_knowledge

Revision ID: 005
Revises: 004
Create Date: 2026-04-11
"""

from typing import Sequence, Union

from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_index("ix_agent_knowledge_embedding", table_name="agent_knowledge")
    op.execute(
        """
        CREATE INDEX ix_agent_knowledge_embedding
        ON agent_knowledge
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
        """
    )


def downgrade() -> None:
    op.drop_index("ix_agent_knowledge_embedding", table_name="agent_knowledge")
    op.execute(
        """
        CREATE INDEX ix_agent_knowledge_embedding
        ON agent_knowledge
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
        """
    )
