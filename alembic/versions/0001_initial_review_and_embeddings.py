"""Initial human_review_queue, review_audit_log, and project_embeddings schema.

Revision ID: 0001_initial_oltp
Revises:
Create Date: 2026-12-31
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_oltp"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "human_review_queue",
        sa.Column("review_id", sa.String(length=64), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("global_id", sa.String(length=128), nullable=True),
        sa.Column("contract_id", sa.String(length=128), nullable=True),
        sa.Column("region_key", sa.String(length=64), nullable=True),
        sa.Column("project_description", sa.Text(), nullable=False),
        sa.Column("predicted_class", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("escalation_reasons_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("resolved_class", sa.String(length=64), nullable=True),
        sa.Column("reviewer_note", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_human_review_queue_status", "human_review_queue", ["status"])
    op.create_index("ix_human_review_queue_created_at", "human_review_queue", ["created_at"])

    op.create_table(
        "review_audit_log",
        sa.Column("audit_id", sa.String(length=64), primary_key=True),
        sa.Column(
            "review_id",
            sa.String(length=64),
            sa.ForeignKey("human_review_queue.review_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("actor", sa.String(length=128), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_review_audit_log_review_id", "review_audit_log", ["review_id"])
    op.create_index("ix_review_audit_log_recorded_at", "review_audit_log", ["recorded_at"])

    op.create_table(
        "project_embeddings",
        sa.Column("contract_id", sa.String(length=128), primary_key=True),
        sa.Column("global_id", sa.String(length=128), nullable=True),
        sa.Column("region_key", sa.String(length=64), nullable=False),
        sa.Column("province_reported", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("municipality_clean", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("project_description", sa.Text(), nullable=False),
        sa.Column("type_of_work", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("contractor_clean", sa.String(length=256), nullable=False, server_default=""),
        sa.Column("infra_year", sa.Integer(), nullable=True),
        sa.Column("contract_cost_php", sa.Float(), nullable=False, server_default="0"),
        sa.Column("embedding_provider", sa.String(length=64), nullable=False),
        sa.Column("embedding_dim", sa.Integer(), nullable=False),
        sa.Column("embedding_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_project_embeddings_region_key", "project_embeddings", ["region_key"])

    if is_postgres:
        op.execute("ALTER TABLE project_embeddings ADD COLUMN IF NOT EXISTS embedding_vec vector(128)")
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_project_embeddings_vec_hnsw "
            "ON project_embeddings USING hnsw (embedding_vec vector_cosine_ops)"
        )


def downgrade() -> None:
    op.drop_index("ix_project_embeddings_region_key", table_name="project_embeddings")
    op.drop_table("project_embeddings")
    op.drop_index("ix_review_audit_log_recorded_at", table_name="review_audit_log")
    op.drop_index("ix_review_audit_log_review_id", table_name="review_audit_log")
    op.drop_table("review_audit_log")
    op.drop_index("ix_human_review_queue_created_at", table_name="human_review_queue")
    op.drop_index("ix_human_review_queue_status", table_name="human_review_queue")
    op.drop_table("human_review_queue")
