"""link machinery fuel issues to repair work orders

Revision ID: c61a8f3d2e90
Revises: 8a6d3c2e9f41
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c61a8f3d2e90"
down_revision: Union[str, Sequence[str], None] = "8a6d3c2e9f41"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "machinery_fuel_issues",
        sa.Column("repair_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_machinery_fuel_issue_repair_asset_company",
        "machinery_fuel_issues",
        "machinery_repairs",
        ["repair_id", "company_id", "machinery_asset_id"],
        ["id", "company_id", "machinery_asset_id"],
    )
    op.create_index(
        "ix_machinery_fuel_issue_repair_time",
        "machinery_fuel_issues",
        ["company_id", "repair_id", "issued_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_machinery_fuel_issue_repair_time", table_name="machinery_fuel_issues")
    op.drop_constraint(
        "fk_machinery_fuel_issue_repair_asset_company",
        "machinery_fuel_issues",
        type_="foreignkey",
    )
    op.drop_column("machinery_fuel_issues", "repair_id")
