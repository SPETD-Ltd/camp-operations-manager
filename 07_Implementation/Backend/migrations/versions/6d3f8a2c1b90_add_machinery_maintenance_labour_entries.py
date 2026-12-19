"""add machinery maintenance labour entries

Revision ID: 6d3f8a2c1b90
Revises: 47edcc2309de
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6d3f8a2c1b90"
down_revision: Union[str, Sequence[str], None] = "47edcc2309de"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_maintenance_labour_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("maintenance_event_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("worked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("minutes_spent", sa.Integer(), nullable=False),
        sa.Column("work_description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("minutes_spent BETWEEN 1 AND 1440", name="ck_machinery_maintenance_labour_minutes"),
        sa.CheckConstraint("length(trim(work_description)) > 0", name="ck_machinery_maintenance_labour_description"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"]),
        sa.ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_labour_event_company",
        ),
        sa.ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_maintenance_labour_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_labour_actor_membership",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_machinery_maintenance_labour_entries"),
        sa.UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_labour_id_company"),
    )
    op.create_index(
        "ix_machinery_maintenance_labour_time",
        "machinery_maintenance_labour_entries",
        ["company_id", "maintenance_event_id", "worked_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_machinery_maintenance_labour_time", table_name="machinery_maintenance_labour_entries")
    op.drop_table("machinery_maintenance_labour_entries")
