"""Enforce append-only semantics for documented operational histories.

Revision ID: c3a7f9d2e6b1
Revises: f6a9c2d8e4b1
"""
from typing import Sequence, Union

from alembic import op


revision: str = "c3a7f9d2e6b1"
down_revision: Union[str, Sequence[str], None] = "f6a9c2d8e4b1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APPEND_ONLY_TABLES = (
    "employee_authorisation_events",
    "employee_competency_assessments",
    "employee_experience_events",
    "employee_qualification_events",
    "machinery_lifecycle_events",
    "machinery_location_events",
    "machinery_maintenance_labour_entries",
    "machinery_meter_readings",
    "machinery_repair_progress_events",
    "machinery_operational_status_events",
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
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only; % is not permitted',
                TG_TABLE_NAME, TG_OP
                USING ERRCODE = '23514';
        END;
        $$ LANGUAGE plpgsql;
    """)
    for table in APPEND_ONLY_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_hist_{table}_write "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH STATEMENT "
            "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )
        op.execute(
            f"CREATE TRIGGER trg_hist_{table}_truncate "
            f"BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT "
            "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )


def downgrade() -> None:
    for table in APPEND_ONLY_TABLES:
        op.execute(f"DROP TRIGGER IF EXISTS trg_hist_{table}_write ON {table}")
        op.execute(f"DROP TRIGGER IF EXISTS trg_hist_{table}_truncate ON {table}")
    op.execute("DROP FUNCTION IF EXISTS campops_reject_append_only_history_mutation()")
