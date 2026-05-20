"""create agent_spans table

Revision ID: 010
Revises: 009
"""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

from alembic import op

revision = "010"
down_revision = "009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_spans",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("review_id", UUID(as_uuid=True), sa.ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False),
        sa.Column("parent_span_id", sa.String(32), nullable=True),
        sa.Column("otel_span_id", sa.String(32), nullable=False),
        sa.Column("otel_trace_id", sa.String(32), nullable=False),
        sa.Column("node_name", sa.String(64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cost_usd", sa.Numeric(10, 6), nullable=False, server_default="0"),
        sa.Column("input_payload", JSONB(), nullable=True),
        sa.Column("output_payload", JSONB(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="ok"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("attributes", JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_agent_spans_review_id", "agent_spans", ["review_id"])
    op.create_index("ix_agent_spans_node_name", "agent_spans", ["node_name"])
    op.create_index("ix_agent_spans_started_at", "agent_spans", ["started_at"])


def downgrade() -> None:
    op.drop_index("ix_agent_spans_started_at", table_name="agent_spans")
    op.drop_index("ix_agent_spans_node_name", table_name="agent_spans")
    op.drop_index("ix_agent_spans_review_id", table_name="agent_spans")
    op.drop_table("agent_spans")
