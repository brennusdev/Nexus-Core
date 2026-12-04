"""add persistent OAuth integration connections

Revision ID: 9f31bc8e4d62
Revises: 4d9e1a7c5b21
"""
from alembic import op
import sqlalchemy as sa


revision = "9f31bc8e4d62"
down_revision = "4d9e1a7c5b21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "integration_connections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("provider_user_id", sa.String(length=100), nullable=True),
        sa.Column("access_token", sa.Text(), nullable=True),
        sa.Column("refresh_token", sa.Text(), nullable=True),
        sa.Column("scopes", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_integration_connections_id", "integration_connections", ["id"])
    op.create_index("ix_integration_connections_user_id", "integration_connections", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_integration_connections_user_id", table_name="integration_connections")
    op.drop_index("ix_integration_connections_id", table_name="integration_connections")
    op.drop_table("integration_connections")
