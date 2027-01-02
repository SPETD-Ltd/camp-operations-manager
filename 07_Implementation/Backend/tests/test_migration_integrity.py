import re
import uuid

import pytest
from pathlib import Path

from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from app.database import engine
from app.models.safety_incident import SAFETY_INCIDENT_EVENT_TYPES


BACKEND_DIR = Path(__file__).resolve().parents[1]


def test_alembic_revision_history_has_one_head():
    script = ScriptDirectory(str(BACKEND_DIR / "migrations"))

    assert script.get_heads() == ["b7d2e4f6a8c1"]



def test_employee_legacy_employment_compatibility_column_matches_model():
    from app.models import Employee

    columns = {
        column["name"]: column
        for column in inspect(engine).get_columns("employees")
    }
    assert "employment_legacy_compatibility" in columns
    assert "employment_legacy_compatibility" in Employee.__table__.columns
    assert columns["employment_legacy_compatibility"]["nullable"] is False


def test_machinery_breakdown_lifecycle_event_has_company_scoped_identity_constraint():
    constraints = inspect(engine).get_unique_constraints(
        "machinery_breakdown_lifecycle_events"
    )
    assert any(
        constraint["name"] == "uq_machinery_breakdown_event_id_company"
        and constraint["column_names"] == ["id", "company_id"]
        for constraint in constraints
    )


def test_machinery_defect_lifecycle_employee_actor_is_nullable():
    from app.models import MachineryDefectLifecycleEvent

    columns = {
        column["name"]: column
        for column in inspect(engine).get_columns(
            "machinery_defect_lifecycle_events"
        )
    }
    assert columns["recorded_by_employee_id"]["nullable"] is True
    assert (
        MachineryDefectLifecycleEvent.__table__.columns[
            "recorded_by_employee_id"
        ].nullable
        is True
    )


def test_safety_incident_event_type_model_and_database_constraints_match():
    assert len(SAFETY_INCIDENT_EVENT_TYPES) == 25
    assert len(set(SAFETY_INCIDENT_EVENT_TYPES)) == len(SAFETY_INCIDENT_EVENT_TYPES)

    constraints = [
        constraint
        for constraint in inspect(engine).get_check_constraints("safety_incident_events")
        if constraint["name"] == "ck_safety_incident_event_type"
    ]
    assert len(constraints) == 1

    database_event_types = set(re.findall(r"'([^']+)'", constraints[0]["sqltext"]))
    assert database_event_types == set(SAFETY_INCIDENT_EVENT_TYPES)

APPEND_ONLY_HISTORY_TABLES = (
    "audit_logs",
    "sync_outbox_events",
    "attendance_review_events",
    "overtime_review_events",
    "document_scan_attempts",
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
    "safety_hazard_risk_assessment_events",
    "safety_hazard_assignment_events",
    "machinery_maintenance_verifications",
    "machinery_maintenance_findings",
    "machinery_repair_part_dispositions",
    "machinery_repair_labour_entries",
    "project_management_decisions",
    "reference_data_item_versions",
    "machinery_inspection_checklist_templates",
    "machinery_meter_reading_corrections",
    "machinery_external_service_records",
    "safety_emergency_evacuation_arrangement_supersessions",
    "safety_emergency_response_procedure_supersessions",
    "inventory_reorder_alert_events",
    "inventory_tool_events",
    "inventory_tool_missing_investigation_notes",
    "operational_task_progress_updates",
    "safety_emergency_landing_zone_verification_events",
    "safety_emergency_evacuation_arrangement_verification_events",
    "safety_emergency_instruction_events",
)

LIFECYCLE_GUARDED_TABLES = ("document_versions",)


def test_document_versions_have_lifecycle_guard_and_truncate_protection():
    with engine.connect() as connection:
        triggers = connection.execute(
            text(
                """
                SELECT tgname, pg_get_triggerdef(oid)
                FROM pg_trigger
                WHERE tgrelid = 'public.document_versions'::regclass
                  AND NOT tgisinternal
                """
            )
        ).all()

    assert any(name == "trg_document_versions_lifecycle_guard" for name, _ in triggers)
    assert any("TRUNCATE" in definition.upper() for _, definition in triggers)


def test_document_version_runtime_role_has_only_upload_lifecycle_update_columns():
    role_script = (BACKEND_DIR / "scripts" / "production_database_roles.sql").read_text()
    assert "REVOKE UPDATE, DELETE, TRUNCATE" in role_script
    assert "ON TABLE public.document_versions FROM PUBLIC, campops_app;" in role_script
    assert (
        "GRANT UPDATE (\n            mime_type,\n            file_size_bytes,\n            sha256_checksum,\n            upload_status,\n            uploaded_at,\n            uploaded_by_user_id\n        ) ON TABLE public.document_versions TO campops_app;"
        in role_script
    )
    assert "GRANT UPDATE ON TABLE public.document_versions TO campops_app" not in role_script


def test_append_only_history_trigger_names_fit_postgresql_identifier_limit():
    for table in APPEND_ONLY_HISTORY_TABLES:
        write_trigger = f"trg_ao_{table[:48]}_w"
        truncate_trigger = f"trg_ao_{table[:48]}_t"
        assert len(write_trigger) <= 63
        assert len(truncate_trigger) <= 63
        assert write_trigger != truncate_trigger


def test_append_only_history_tables_reject_update_delete_and_truncate():
    with engine.connect() as connection:
        for table in APPEND_ONLY_HISTORY_TABLES:
            statements = (
                f"UPDATE {table} SET id = id WHERE false",
                f"DELETE FROM {table} WHERE false",
                f"TRUNCATE TABLE {table} CASCADE",
            )
            for statement in statements:
                savepoint = connection.begin_nested()
                try:
                    try:
                        connection.execute(text(statement))
                    except DBAPIError as error:
                        message = str(error).lower()
                        expected_messages = (
                            ("append-only", "audit log records cannot be changed or deleted")
                            if table == "audit_logs"
                            else ("append-only",)
                        )
                        assert any(expected in message for expected in expected_messages), (
                            f"{table} rejected {statement!r} for an unexpected reason: {error}"
                        )
                    else:
                        pytest.fail(
                            f"{table} allowed a forbidden append-only mutation: {statement}"
                        )
                finally:
                    savepoint.rollback()

def test_sync_device_authorization_precedes_row_lock_and_hides_existence(monkeypatch):
    import importlib
    from types import SimpleNamespace
    from unittest.mock import Mock

    from fastapi import HTTPException

    sync_auth = importlib.import_module("app.services.sync_auth")

    company_id = uuid.uuid4()
    device_id = uuid.uuid4()
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    db = Mock()
    db.scalar.return_value = company_id

    def deny_company_access(*args, **kwargs):
        raise HTTPException(status_code=403, detail="Not authorised")

    monkeypatch.setattr(sync_auth, "require_company_permission", deny_company_access)

    with pytest.raises(HTTPException) as error:
        sync_auth.authenticate_sync_device(
            db, auth, device_id, "test-device-credential", SimpleNamespace(headers={})
        )
    assert error.value.status_code == 404
    assert error.value.detail == "Device not found."
    # Only the non-locking company-scope lookup occurs before authorization.
    assert db.scalar.call_count == 1


def test_inventory_location_scope_denial_is_normalized_to_not_found(monkeypatch):
    import importlib
    from fastapi import HTTPException

    inventory_api = importlib.import_module("app.api.inventory")

    def deny_location_access(*args, **kwargs):
        raise HTTPException(status_code=403, detail="Not authorised")

    monkeypatch.setattr(
        inventory_api, "_require_inventory_location_permission", deny_location_access
    )
    with pytest.raises(HTTPException) as error:
        inventory_api._require_inventory_location_permission_or_404(
            None, None, uuid.uuid4(), None, "inventory.counts.create",
            "Stock count not found.",
        )
    assert error.value.status_code == 404
    assert error.value.detail == "Stock count not found."

def test_submitted_operational_plan_revisions_reject_truncate():
    with engine.connect() as connection:
        savepoint = connection.begin_nested()
        try:
            with pytest.raises(DBAPIError) as error:
                connection.execute(text("TRUNCATE TABLE operational_plan_revisions CASCADE"))
            assert "cannot be truncated" in str(error.value).lower()
        finally:
            savepoint.rollback()

def test_runtime_role_script_protects_append_only_history_tables():
    role_script = (BACKEND_DIR / "scripts" / "production_database_roles.sql").read_text()
    for table in APPEND_ONLY_HISTORY_TABLES:
        if table == "audit_logs":
            assert "REVOKE ALL PRIVILEGES ON TABLE public.audit_logs FROM campops_app" in role_script
            continue
        assert f"'{table}'" in role_script
    assert "REVOKE UPDATE, DELETE, TRUNCATE ON TABLE public.%I FROM PUBLIC, campops_app" in role_script
    assert (
        "REVOKE TRUNCATE ON TABLE public.operational_plan_revisions FROM PUBLIC, campops_app"
        in role_script
    )


def test_test_database_migration_script_uses_single_alembic_head():
    migration_script = (BACKEND_DIR / "scripts" / "migrate_test_database.sh").read_text()
    assert "alembic upgrade head" in migration_script
    assert "alembic upgrade heads" not in migration_script

