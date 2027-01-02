"""Close remaining mutation and TRUNCATE gaps in append-only histories.

Revision ID: d9f4a6c2e810
Revises: c7e9a1b3d5f0
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d9f4a6c2e810"
down_revision: Union[str, Sequence[str], None] = "c7e9a1b3d5f0"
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
    "safety_hazard_risk_assessment_events",
    "safety_hazard_assignment_events",
    "employee_experience_events",
    "machinery_repair_progress_events",
    "machinery_maintenance_verifications",
    "machinery_maintenance_findings",
    "machinery_repair_part_dispositions",
    "machinery_repair_labour_entries",
    "document_versions",
    "project_management_decisions",
    "reference_data_item_versions",
    "machinery_inspection_checklist_templates",
    "machinery_meter_reading_corrections",
    "machinery_external_service_records",
    "safety_emergency_evacuation_arrangement_supersessions",
    "safety_emergency_response_procedure_supersessions",
)


TRUNCATE_ALREADY_GUARDED = {
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
    "document_scan_attempts",
    "safety_hazard_risk_assessment_events",
    "safety_hazard_assignment_events",
}


def upgrade() -> None:
    # Some histories already had row-level UPDATE/DELETE triggers. Statement
    # guards also reject no-op mutations. Six tables already received
    # TRUNCATE guards in their original migrations.
    for table in APPEND_ONLY_TABLES:
        op.execute(
            f"CREATE TRIGGER trg_ao_{table[:48]}_w "
            f"BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH STATEMENT "
            "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
        )
        if table not in TRUNCATE_ALREADY_GUARDED:
            op.execute(
                f"CREATE TRIGGER trg_ao_{table[:48]}_t "
                f"BEFORE TRUNCATE ON {table} "
                "FOR EACH STATEMENT "
                "EXECUTE FUNCTION campops_reject_append_only_history_mutation()"
            )


def downgrade() -> None:
    for table in APPEND_ONLY_TABLES:
        if table not in TRUNCATE_ALREADY_GUARDED:
            op.execute(
                f"DROP TRIGGER IF EXISTS trg_ao_{table[:48]}_t ON {table}"
            )
        op.execute(
            f"DROP TRIGGER IF EXISTS trg_ao_{table[:48]}_w ON {table}"
        )
