"""store user agent metadata for authenticated sessions

Revision ID: 2a7d6f1c8b40
Revises: 6e5a1c9d2f47
"""

from alembic import op
import sqlalchemy as sa


revision = "2a7d6f1c8b40"
down_revision = "6e5a1c9d2f47"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("auth_sessions", sa.Column("user_agent", sa.String(length=512), nullable=True))


def downgrade() -> None:
    op.drop_column("auth_sessions", "user_agent")
