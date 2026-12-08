"""add email MFA state and one-time recovery codes

Revision ID: f3c8a9d2b641
Revises: 2a7d6f1c8b40
"""

from alembic import op
import sqlalchemy as sa


revision = "f3c8a9d2b641"
down_revision = "2a7d6f1c8b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("email_mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("users", sa.Column("email_mfa_code_hash", sa.String(length=64), nullable=True))
    op.add_column("users", sa.Column("email_mfa_code_expires_at", sa.DateTime(), nullable=True))
    op.add_column("users", sa.Column("email_mfa_code_sent_at", sa.DateTime(), nullable=True))
    op.add_column(
        "users",
        sa.Column("email_mfa_code_attempts", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "user_recovery_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code_hash"),
    )
    op.create_index(
        op.f("ix_user_recovery_codes_user_id"),
        "user_recovery_codes",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_user_recovery_codes_user_id"), table_name="user_recovery_codes")
    op.drop_table("user_recovery_codes")
    op.drop_column("users", "email_mfa_code_attempts")
    op.drop_column("users", "email_mfa_code_sent_at")
    op.drop_column("users", "email_mfa_code_expires_at")
    op.drop_column("users", "email_mfa_code_hash")
    op.drop_column("users", "email_mfa_enabled")
