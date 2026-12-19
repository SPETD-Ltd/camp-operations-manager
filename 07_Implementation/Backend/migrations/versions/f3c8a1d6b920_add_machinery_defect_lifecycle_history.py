"""add append-only machinery defect lifecycle history

Revision ID: f3c8a1d6b920
Revises: e4b7c2d9a610
Create Date: 2026-12-19
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "f3c8a1d6b920"
down_revision: Union[str, Sequence[str], None] = "e4b7c2d9a610"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "machinery_defect_lifecycle_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("defect_id", sa.Uuid(), nullable=False),
        sa.Column("recorded_by_employee_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("previous_status", sa.String(length=30), nullable=False),
        sa.Column("new_status", sa.String(length=30), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("previous_status IN ('open','assessed','repair_planned','in_repair','resolved','accepted_risk','closed')", name="ck_machinery_defect_event_previous_status"),
        sa.CheckConstraint("new_status IN ('assessed','repair_planned','in_repair','resolved','accepted_risk','closed')", name="ck_machinery_defect_event_new_status"),
        sa.CheckConstraint("length(trim(notes)) > 0", name="ck_machinery_defect_event_notes"),
        sa.ForeignKeyConstraint(["defect_id","company_id"],["machinery_defects.id","machinery_defects.company_id"],name="fk_machinery_defect_event_defect_company"),
        sa.ForeignKeyConstraint(["recorded_by_employee_id","company_id"],["employees.id","employees.company_id"],name="fk_machinery_defect_event_employee_company"),
        sa.ForeignKeyConstraint(["created_by_user_id","company_id"],["company_memberships.user_id","company_memberships.company_id"],name="fk_machinery_defect_event_creator_membership"),
        sa.ForeignKeyConstraint(["company_id"],["companies.id"],name="fk_machinery_defect_event_company"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_machinery_defect_lifecycle_time","machinery_defect_lifecycle_events",["company_id","defect_id","recorded_at"])
    op.execute("""
    CREATE FUNCTION prevent_machinery_defect_lifecycle_event_mutation()
    RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Machinery defect lifecycle events are append-only'
            USING ERRCODE = '55000';
    END;
    $$;
    CREATE TRIGGER trg_machinery_defect_lifecycle_events_append_only
    BEFORE UPDATE OR DELETE ON machinery_defect_lifecycle_events
    FOR EACH ROW EXECUTE FUNCTION prevent_machinery_defect_lifecycle_event_mutation();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_machinery_defect_lifecycle_events_append_only ON machinery_defect_lifecycle_events")
    op.execute("DROP FUNCTION IF EXISTS prevent_machinery_defect_lifecycle_event_mutation()")
    op.drop_index("ix_machinery_defect_lifecycle_time", table_name="machinery_defect_lifecycle_events")
    op.drop_table("machinery_defect_lifecycle_events")
