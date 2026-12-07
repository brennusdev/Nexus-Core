"""add refresh token state to auth sessions

Revision ID: 6e5a1c9d2f47
Revises: 4d9e1a7c5b21, 9f31bc8e4d62
"""

from alembic import op
import sqlalchemy as sa


revision = "6e5a1c9d2f47"
down_revision = ("4d9e1a7c5b21", "9f31bc8e4d62")
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("auth_sessions", sa.Column("refresh_token_hash", sa.String(length=64), nullable=True))
    op.add_column("auth_sessions", sa.Column("refresh_expires_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("auth_sessions", "refresh_expires_at")
    op.drop_column("auth_sessions", "refresh_token_hash")
