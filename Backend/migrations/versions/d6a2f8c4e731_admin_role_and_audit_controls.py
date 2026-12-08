"""add administrator role for administrative audit controls

Revision ID: d6a2f8c4e731
Revises: c5e7f9a1b263
"""

from alembic import op
import sqlalchemy as sa


revision = "d6a2f8c4e731"
down_revision = "c5e7f9a1b263"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("users", "is_admin")
