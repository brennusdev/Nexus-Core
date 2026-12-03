"""create phase 2 resource tables

Revision ID: 8f2a1c4d9b7e
Revises: 503c9107fef8
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "8f2a1c4d9b7e"
down_revision: Union[str, Sequence[str], None] = "503c9107fef8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table, columns in {
        "tasks": [sa.Column("title", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=True), sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false())],
        "goals": [sa.Column("title", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=True), sa.Column("completed", sa.Boolean(), nullable=False, server_default=sa.false())],
        "notes": [sa.Column("title", sa.String(200), nullable=False), sa.Column("content", sa.Text(), nullable=False)],
        "projects": [sa.Column("name", sa.String(200), nullable=False), sa.Column("description", sa.Text(), nullable=True)],
    }.items():
        op.create_table(table, sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), *columns, sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("updated_at", sa.DateTime(), nullable=False))
        op.create_index(f"ix_{table}_id", table, ["id"])
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])


def downgrade() -> None:
    for table in ("projects", "notes", "goals", "tasks"):
        op.drop_index(f"ix_{table}_user_id", table_name=table)
        op.drop_index(f"ix_{table}_id", table_name=table)
        op.drop_table(table)
