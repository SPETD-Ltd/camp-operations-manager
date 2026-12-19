"""add append-only machinery defect assignment history

Revision ID: 8d2f6a1c4b90
Revises: f3c8a1d6b920
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d2f6a1c4b90"
down_revision: Union[str, Sequence[str], None] = "f3c8a1d6b920"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_defect_assignment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("defect_id", sa.Uuid(), nullable=False),
        sa.Column("previous_assignee_employee_id", sa.Uuid(), nullable=True),
        sa.Column("new_assignee_employee_id", sa.Uuid(), nullable=True),
        sa.Column("recorded_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "previous_assignee_employee_id IS DISTINCT FROM new_assignee_employee_id",
            name="ck_machinery_defect_assignment_changed",
        ),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_machinery_defect_assignment_notes"),
        sa.ForeignKeyConstraint(
            ["defect_id", "company_id"],
            ["machinery_defects.id", "machinery_defects.company_id"],
            name="fk_machinery_defect_assignment_defect_company",
        ),
        sa.ForeignKeyConstraint(
            ["previous_assignee_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_defect_assignment_previous_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["new_assignee_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_defect_assignment_new_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_defect_assignment_recorder_company",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_defect_assignment_creator_membership",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
            name="fk_machinery_defect_assignment_company",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_machinery_defect_assignment_time",
        "machinery_defect_assignment_events",
        ["company_id", "defect_id", "recorded_at"],
    )
    op.execute("""
    CREATE FUNCTION prevent_machinery_defect_assignment_event_mutation()
    RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Machinery defect assignment events are append-only'
            USING ERRCODE = '55000';
    END;
    $$;
    """)
    op.execute("""
    CREATE TRIGGER trg_machinery_defect_assignment_events_append_only
    BEFORE UPDATE OR DELETE ON machinery_defect_assignment_events
    FOR EACH ROW EXECUTE FUNCTION prevent_machinery_defect_assignment_event_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_defect_assignment_events_append_only "
        "ON machinery_defect_assignment_events"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_defect_assignment_event_mutation()")
    op.drop_index(
        "ix_machinery_defect_assignment_time",
        table_name="machinery_defect_assignment_events",
    )
    op.drop_table("machinery_defect_assignment_events")
