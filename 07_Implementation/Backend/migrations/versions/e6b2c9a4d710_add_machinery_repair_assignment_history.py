"""add append-only machinery repair assignment history

Revision ID: e6b2c9a4d710
Revises: d7a4c9e1b620
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6b2c9a4d710"
down_revision: Union[str, Sequence[str], None] = "d7a4c9e1b620"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_repair_assignment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("repair_id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("event_type IN ('assigned', 'unassigned')", name="ck_machinery_repair_assignment_event_type"),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_machinery_repair_assignment_event_notes"),
        sa.ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_assignment_event_repair_company",
        ),
        sa.ForeignKeyConstraint(
            ["assignment_id", "company_id"],
            ["machinery_repair_assignments.id", "machinery_repair_assignments.company_id"],
            name="fk_machinery_repair_assignment_event_assignment_company",
        ),
        sa.ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_assignment_event_employee_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_assignment_event_actor_membership",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
            name="fk_machinery_repair_assignment_event_company",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_machinery_repair_assignment_event_time",
        "machinery_repair_assignment_events",
        ["company_id", "repair_id", "recorded_at"],
    )
    op.execute("""
        INSERT INTO machinery_repair_assignment_events
            (id, company_id, repair_id, assignment_id, employee_id, event_type,
             recorded_by_user_id, recorded_at, notes)
        SELECT gen_random_uuid(), company_id, repair_id, id, employee_id, 'assigned',
               assigned_by_user_id, assigned_at, 'Historical assignment recorded during event-history migration.'
        FROM machinery_repair_assignments
    """)
    op.execute("""
        INSERT INTO machinery_repair_assignment_events
            (id, company_id, repair_id, assignment_id, employee_id, event_type,
             recorded_by_user_id, recorded_at, notes)
        SELECT gen_random_uuid(), company_id, repair_id, id, employee_id, 'unassigned',
               NULL, unassigned_at, 'Historical assignment end; original ending actor was not recorded.'
        FROM machinery_repair_assignments
        WHERE unassigned_at IS NOT NULL
    """)
    op.execute("""
        CREATE FUNCTION prevent_machinery_repair_assignment_event_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Machinery repair assignment events are append-only'
                USING ERRCODE = '55000';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_machinery_repair_assignment_events_append_only
        BEFORE UPDATE OR DELETE ON machinery_repair_assignment_events
        FOR EACH ROW EXECUTE FUNCTION prevent_machinery_repair_assignment_event_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_repair_assignment_events_append_only "
        "ON machinery_repair_assignment_events"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_repair_assignment_event_mutation()")
    op.drop_index(
        "ix_machinery_repair_assignment_event_time",
        table_name="machinery_repair_assignment_events",
    )
    op.drop_table("machinery_repair_assignment_events")
