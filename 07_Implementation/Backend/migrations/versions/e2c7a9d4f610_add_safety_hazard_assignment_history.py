"""add safety hazard assignment history

Revision ID: e2c7a9d4f610
Revises: d3a7c9e1b520
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e2c7a9d4f610"
down_revision: Union[str, Sequence[str], None] = "d3a7c9e1b520"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_hazard_assignment_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("hazard_id", sa.Uuid(), nullable=False),
        sa.Column("previous_employee_id", sa.Uuid(), nullable=True),
        sa.Column("new_employee_id", sa.Uuid(), nullable=True),
        sa.Column("event_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("details", sa.Text(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_hazard_assignment_company"),
        sa.ForeignKeyConstraint(["hazard_id", "company_id"], ["safety_hazards.id", "safety_hazards.company_id"], name="fk_safety_hazard_assignment_hazard_company"),
        sa.ForeignKeyConstraint(["previous_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_assignment_previous_employee"),
        sa.ForeignKeyConstraint(["new_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_safety_hazard_assignment_new_employee"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_hazard_assignment_actor_membership"),
        sa.CheckConstraint("previous_employee_id IS DISTINCT FROM new_employee_id", name="ck_safety_hazard_assignment_changed"),
        sa.CheckConstraint("length(trim(details)) > 0", name="ck_safety_hazard_assignment_details_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_hazard_assignment_events"),
    )
    op.create_index(
        "ix_safety_hazard_assignment_timeline",
        "safety_hazard_assignment_events",
        ["company_id", "hazard_id", "event_at", "id"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_hazard_assignment_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Safety hazard assignment history is append-only';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_hazard_assignment_events_append_only
        BEFORE UPDATE OR DELETE ON safety_hazard_assignment_events
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_hazard_assignment_mutation()
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_hazard_assignment_events_no_truncate
        BEFORE TRUNCATE ON safety_hazard_assignment_events
        FOR EACH STATEMENT EXECUTE FUNCTION prevent_safety_hazard_assignment_mutation()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_hazard_assignment_events_no_truncate ON safety_hazard_assignment_events")
    op.execute("DROP TRIGGER IF EXISTS trg_safety_hazard_assignment_events_append_only ON safety_hazard_assignment_events")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_hazard_assignment_mutation()")
    op.drop_index("ix_safety_hazard_assignment_timeline", table_name="safety_hazard_assignment_events")
    op.drop_table("safety_hazard_assignment_events")
