"""add append-only machinery breakdown lifecycle history

Revision ID: 4c9e7a1d6b30
Revises: 8d2f6a1c4b90
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4c9e7a1d6b30"
down_revision: Union[str, Sequence[str], None] = "8d2f6a1c4b90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_breakdown_lifecycle_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("breakdown_id", sa.Uuid(), nullable=False),
        sa.Column("previous_status", sa.String(length=30), nullable=True),
        sa.Column("new_status", sa.String(length=30), nullable=False),
        sa.Column("recorded_by_employee_id", sa.Uuid(), nullable=True),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "previous_status IS DISTINCT FROM new_status",
            name="ck_machinery_breakdown_event_status_changed",
        ),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_machinery_breakdown_event_notes"),
        sa.ForeignKeyConstraint(
            ["breakdown_id", "company_id"],
            ["machinery_breakdowns.id", "machinery_breakdowns.company_id"],
            name="fk_machinery_breakdown_event_breakdown_company",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_breakdown_event_recorder_company",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_breakdown_event_creator_membership",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"],
            name="fk_machinery_breakdown_event_company",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_machinery_breakdown_event_time",
        "machinery_breakdown_lifecycle_events",
        ["company_id", "breakdown_id", "recorded_at"],
    )
    op.execute("""
    CREATE FUNCTION prevent_machinery_breakdown_lifecycle_event_mutation()
    RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Machinery breakdown lifecycle events are append-only'
            USING ERRCODE = '55000';
    END;
    $$;
    """)
    op.execute("""
    CREATE TRIGGER trg_machinery_breakdown_lifecycle_events_append_only
    BEFORE UPDATE OR DELETE ON machinery_breakdown_lifecycle_events
    FOR EACH ROW EXECUTE FUNCTION prevent_machinery_breakdown_lifecycle_event_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_machinery_breakdown_lifecycle_events_append_only "
        "ON machinery_breakdown_lifecycle_events"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_breakdown_lifecycle_event_mutation()")
    op.drop_index(
        "ix_machinery_breakdown_event_time",
        table_name="machinery_breakdown_lifecycle_events",
    )
    op.drop_table("machinery_breakdown_lifecycle_events")
