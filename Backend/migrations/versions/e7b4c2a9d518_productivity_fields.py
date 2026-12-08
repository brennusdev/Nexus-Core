"""add task productivity and project collaboration fields

Revision ID: e7b4c2a9d518
Revises: d6a2f8c4e731
"""

from alembic import op
import sqlalchemy as sa


revision = "e7b4c2a9d518"
down_revision = "d6a2f8c4e731"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("priority", sa.String(length=20), nullable=False, server_default="normal"))
    op.add_column("tasks", sa.Column("labels", sa.Text(), nullable=True))
    op.add_column("tasks", sa.Column("due_at", sa.DateTime(), nullable=True))
    op.add_column("tasks", sa.Column("depends_on", sa.Text(), nullable=True))
    op.add_column("tasks", sa.Column("pomodoro_seconds", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("projects", sa.Column("shared_with", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("projects", "shared_with")
    op.drop_column("tasks", "pomodoro_seconds")
    op.drop_column("tasks", "depends_on")
    op.drop_column("tasks", "due_at")
    op.drop_column("tasks", "labels")
    op.drop_column("tasks", "priority")
