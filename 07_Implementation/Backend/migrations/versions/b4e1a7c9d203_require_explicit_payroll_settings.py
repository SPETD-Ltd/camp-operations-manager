"""Require explicit company payroll settings.

Revision ID: b4e1a7c9d203
Revises: a7b3c9d2e4f6
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b4e1a7c9d203"
down_revision: Union[str, Sequence[str], None] = "a7b3c9d2e4f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve existing company values, but never invent values for future rows.
    op.alter_column(
        "company_payroll_settings",
        "currency_code",
        existing_type=sa.String(length=3),
        existing_nullable=False,
        server_default=None,
    )
    op.alter_column(
        "company_payroll_settings",
        "rain_day_hourly_rate",
        existing_type=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
        server_default=None,
    )


def downgrade() -> None:
    op.alter_column(
        "company_payroll_settings",
        "currency_code",
        existing_type=sa.String(length=3),
        existing_nullable=False,
        server_default="SBD",
    )
    op.alter_column(
        "company_payroll_settings",
        "rain_day_hourly_rate",
        existing_type=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
        server_default="7.50",
    )
