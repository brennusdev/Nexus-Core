"""add integrations and advanced persistent tables

Revision ID: 2b8f4c1e6a72
Revises: 7c4e1b2a9d30
"""
from alembic import op
import sqlalchemy as sa


revision = "2b8f4c1e6a72"
down_revision = "7c4e1b2a9d30"
branch_labels = None
depends_on = None


def upgrade() -> None:
    tables = {
        "notifications": [
            sa.Column("title", sa.String(200), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("kind", sa.String(50), nullable=False),
            sa.Column("read", sa.Integer(), nullable=False),
        ],
        "analytics_events": [
            sa.Column("event_type", sa.String(100), nullable=False),
            sa.Column("properties", sa.Text(), nullable=True),
        ],
        "sync_states": [
            sa.Column("device_id", sa.String(100), nullable=False),
            sa.Column("resource", sa.String(100), nullable=False),
            sa.Column("revision", sa.Integer(), nullable=False),
            sa.Column("payload", sa.Text(), nullable=False),
        ],
        "audit_events": [
            sa.Column("action", sa.String(100), nullable=False),
            sa.Column("resource", sa.String(100), nullable=True),
            sa.Column("ip_address", sa.String(100), nullable=True),
            sa.Column("details", sa.Text(), nullable=True),
        ],
    }
    for table, extra in tables.items():
        op.create_table(
            table,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            *extra,
            sa.Column("created_at" if table != "sync_states" else "updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index(f"ix_{table}_id", table, ["id"])
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])


def downgrade() -> None:
    for table in ("audit_events", "sync_states", "analytics_events", "notifications"):
        op.drop_index(f"ix_{table}_user_id", table_name=table)
        op.drop_index(f"ix_{table}_id", table_name=table)
        op.drop_table(table)
