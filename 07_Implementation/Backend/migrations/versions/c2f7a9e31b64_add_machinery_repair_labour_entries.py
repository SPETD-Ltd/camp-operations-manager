"""add attributable machinery repair labour entries

Revision ID: c2f7a9e31b64
Revises: b93c5698c056
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c2f7a9e31b64"
down_revision: Union[str, Sequence[str], None] = "b93c5698c056"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_repair_labour_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("repair_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("worked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("minutes_spent", sa.Integer(), nullable=False),
        sa.Column("work_description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_repair_labour_minutes",
        ),
        sa.CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_repair_labour_description",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
        ),
        sa.ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_repair_company",
        ),
        sa.ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_actor_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_machinery_repair_labour_time",
        "machinery_repair_labour_entries",
        ["company_id", "repair_id", "worked_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_machinery_repair_labour_time",
        table_name="machinery_repair_labour_entries",
    )
    op.drop_table("machinery_repair_labour_entries")
