
"""Add shared database-backed login rate limits

Revision ID: 7d4e9a2c1b60
Revises: 6b8f2c1d9a40
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7d4e9a2c1b60"
down_revision: Union[str, Sequence[str], None] = "6b8f2c1d9a40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "login_rate_limits",
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "window_started_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "attempts",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "blocked_until",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.CheckConstraint(
            "attempts >= 0",
            name="ck_login_rate_limits_attempts_nonnegative",
        ),
        sa.PrimaryKeyConstraint("key_hash"),
    )
    op.create_index(
        "ix_login_rate_limits_blocked_until",
        "login_rate_limits",
        ["blocked_until"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_login_rate_limits_blocked_until",
        table_name="login_rate_limits",
    )
    op.drop_table("login_rate_limits")
