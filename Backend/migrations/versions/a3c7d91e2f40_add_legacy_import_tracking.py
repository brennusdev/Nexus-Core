"""add idempotent legacy import tracking

Revision ID: a3c7d91e2f40
Revises: 8f2a1c4d9b7e
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a3c7d91e2f40"
down_revision: Union[str, Sequence[str], None] = "8f2a1c4d9b7e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "legacy_imports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("client_id", sa.String(length=36), nullable=False),
        sa.Column("resource", sa.String(length=20), nullable=False),
        sa.Column("imported_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "user_id",
            "client_id",
            "resource",
            name="uq_legacy_import_user_client_resource",
        ),
    )
    op.create_index("ix_legacy_imports_user_id", "legacy_imports", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_legacy_imports_user_id", table_name="legacy_imports")
    op.drop_table("legacy_imports")
