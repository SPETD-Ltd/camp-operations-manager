"""Close remaining mutation and TRUNCATE gaps in append-only histories.

Revision ID: d9f4a6c2e810
Revises: c3a7f9d2e6b1, c7e9a1b3d5f0
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d9f4a6c2e810"
down_revision: Union[str, Sequence[str], None] = (
    "c3a7f9d2e6b1",
    "c7e9a1b3d5f0",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


APPEND_ONLY_TABLES = (
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
    "document_scan_attempts",
    "employment_status_events",
    "machinery_breakdown_lifecycle_events",
    "machinery_repair_assignment_events",
    "machinery_repair_labour_approval_events",
    "machinery_defect_lifecycle_events",
    "machinery_defect_assignment_events",
    "safety_incident_events",
    "safety_incident_findings",
    "safety_incident_finding_reviews",
    "safety_incident_finding_supersessions",
    "safety_incident_investigation_conclusions",
    "safety_incident_action_verifications",
    "safety_incident_action_progress_updates",
    "safety_incident_action_assignment_events",
    "safety_incident_action_due_date_revisions",
    "safety_incident_closure_reviews",
    "inventory_reorder_alert_events",
    "inventory_tool_events",
    "inventory_tool_missing_investigation_notes",
    "operational_task_progress_updates",
    "safety_emergency_landing_zone_verification_events",
    "safety_emergency_evacuation_arrangement_verification_events",
    "safety_emergency_instruction_events",
)


TRUNCATE_ALREADY_GUARDED = {
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
    "document_scan_attempts",
}


def upgrade() -> None:
    # Some histories already had row-level UPDATE/DELETE triggers. Statement
    # guards also reject no-op mutations. Four tables already received
    # TRUNCATE guards in f2b8d4a6c910.
    for table in APPEND_ONLY_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_auditguard_{table}_write "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH STATEMENT "
            "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )
        if table not in TRUNCATE_ALREADY_GUARDED:
            op.execute(
                f"CREATE TRIGGER trg_auditguard_{table}_truncate "
                f"BEFORE TRUNCATE ON {table} "
                "FOR EACH STATEMENT "
                "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
            )


def downgrade() -> None:
    for table in APPEND_ONLY_TABLES:
        if table not in TRUNCATE_ALREADY_GUARDED:
            op.execute(
                f"DROP TRIGGER IF EXISTS trg_auditguard_{table}_truncate ON {table}"
            )
        op.execute(
            f"DROP TRIGGER IF EXISTS trg_auditguard_{table}_write ON {table}"
        )
