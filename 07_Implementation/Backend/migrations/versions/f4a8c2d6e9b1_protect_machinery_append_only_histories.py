"""Enforce append-only semantics for documented operational histories.

Revision ID: f4a8c2d6e9b1
Revises: e3b7a9c2d5f1
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f4a8c2d6e9b1"
down_revision: Union[str, Sequence[str], None] = "e3b7a9c2d5f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TABLES = (
    "machinery_lifecycle_events",
    "machinery_location_events",
    "machinery_operational_status_events",
    "machinery_maintenance_labour_entries",
    "machinery_meter_readings",
    "machinery_repair_progress_events",
    "employee_authorisation_events",
    "employee_competency_assessments",
    "employee_experience_events",
    "employee_qualification_events",
    "operational_task_assignment_history",
    "operational_task_status_history",
    "project_priority_history",
    "project_status_history",
    "training_participation_events",
    "training_programme_events",
)


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION campops_reject_append_only_history_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only; % is not permitted',
                TG_TABLE_NAME, TG_OP
                USING ERRCODE = '23514';
        END;
        $$
    """)

    for table in TABLES:
        op.execute(
            f"CREATE TRIGGER trg_{table}_reject_mutation "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )
        op.execute(
            f"CREATE TRIGGER trg_{table}_reject_truncate "
            f"BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_reject_mutation ON {table}")
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_reject_truncate ON {table}")
    op.execute("DROP FUNCTION IF EXISTS campops_reject_append_only_history_mutation()")
