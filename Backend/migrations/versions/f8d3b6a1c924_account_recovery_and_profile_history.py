"""add gradual account deletion and profile history

Revision ID: f8d3b6a1c924
Revises: e7b4c2a9d518
"""

from alembic import op
import sqlalchemy as sa


revision = "f8d3b6a1c924"
down_revision = "e7b4c2a9d518"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("deleted_at", sa.DateTime(), nullable=True))
    op.create_table(
        "profile_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("field_name", sa.String(length=100), nullable=False),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_profile_history_user_id"),
        "profile_history",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_profile_history_user_id"), table_name="profile_history")
    op.drop_table("profile_history")
    op.drop_column("users", "deleted_at")
