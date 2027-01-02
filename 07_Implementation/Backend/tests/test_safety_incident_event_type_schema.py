import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import CheckConstraint, func, inspect, select, text

pytest_plugins = ("test_api",)

from app.database import SessionLocal, engine
from app.models import Employee, SafetyIncident, SafetyIncidentEvent
from app.models.safety_incident import (
    SAFETY_INCIDENT_EVENT_TYPES,
    SAFETY_INCIDENT_EVENT_TYPE_CHECK,
)


def test_alembic_migration_graph_has_one_head():
    config_path = Path(__file__).resolve().parents[1] / "alembic.ini"
    script = ScriptDirectory.from_config(Config(str(config_path)))

    assert script.get_heads() == ["d8f4c2a6e9b1"]


def test_safety_incident_event_check_matches_database_and_model():
    model_constraint = next(
        constraint
        for constraint in SafetyIncidentEvent.__table__.constraints
        if isinstance(constraint, CheckConstraint)
        and constraint.name == "ck_safety_incident_event_type"
    )
    model_types = set(re.findall(r"'([^']+)'", str(model_constraint.sqltext)))
    expected_types = set(SAFETY_INCIDENT_EVENT_TYPES)

    assert len(expected_types) == 25
    assert model_types == expected_types
    assert SAFETY_INCIDENT_EVENT_TYPE_CHECK == str(model_constraint.sqltext)

    database_constraint = next(
        constraint
        for constraint in inspect(engine).get_check_constraints("safety_incident_events")
        if constraint["name"] == "ck_safety_incident_event_type"
    )
    database_types = set(re.findall(r"'([^']+)'", database_constraint["sqltext"]))

    assert database_types == expected_types


def test_database_accepts_every_safety_incident_event_type(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        employee = Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"EVT-{uuid.uuid4().hex[:10].upper()}",
            first_name="Event",
            last_name="Schema",
            is_active=True,
        )
        db.add(employee)
        db.flush()

        incident = SafetyIncident(
            id=incident_id,
            company_id=company_id,
            incident_code=f"EVT-{uuid.uuid4().hex[:12].upper()}",
            occurred_at=now,
            reported_at=now,
            reported_by_employee_id=employee_id,
            category="schema_test",
            severity="low",
            status="reported",
            description="Safety incident event type schema coverage.",
            created_by_user_id=user_id,
        )
        db.add(incident)
        db.flush()

        db.add_all(
            SafetyIncidentEvent(
                company_id=company_id,
                incident_id=incident_id,
                event_type=event_type,
                event_at=now + timedelta(microseconds=index),
                recorded_by_user_id=user_id,
                details=f"Schema acceptance test for {event_type}.",
            )
            for index, event_type in enumerate(SAFETY_INCIDENT_EVENT_TYPES)
        )
        db.commit()

        persisted_count = db.scalar(
            select(func.count()).select_from(SafetyIncidentEvent).where(
                SafetyIncidentEvent.company_id == company_id,
                SafetyIncidentEvent.incident_id == incident_id,
            )
        )

    assert persisted_count == len(SAFETY_INCIDENT_EVENT_TYPES)


def test_documented_append_only_histories_have_update_delete_and_truncate_guards():
    tables = (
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
    statement = text("""
        SELECT
            relation.relname,
            bool_or((trigger.tgtype & 26) = 26) AS mutation_guard,
            bool_or((trigger.tgtype & 34) = 34) AS truncate_guard
        FROM pg_trigger AS trigger
        JOIN pg_class AS relation ON relation.oid = trigger.tgrelid
        JOIN pg_namespace AS namespace ON namespace.oid = relation.relnamespace
        WHERE namespace.nspname = 'public'
          AND relation.relname IN (
              'machinery_lifecycle_events',
              'machinery_location_events',
              'machinery_operational_status_events',
              'machinery_maintenance_labour_entries',
              'machinery_meter_readings',
              'machinery_repair_progress_events',
              'employee_authorisation_events',
              'employee_competency_assessments',
              'employee_experience_events',
              'employee_qualification_events',
              'operational_task_assignment_history',
              'operational_task_status_history',
              'project_priority_history',
              'project_status_history',
              'training_participation_events',
              'training_programme_events'
          )
          AND NOT trigger.tgisinternal
        GROUP BY relation.relname
    """)

    with engine.connect() as connection:
        guards = {
            row.relname: (row.mutation_guard, row.truncate_guard)
            for row in connection.execute(statement)
        }

    assert set(guards) == set(tables)
    assert all(mutation_guard and truncate_guard for mutation_guard, truncate_guard in guards.values())


def test_production_runtime_role_is_read_insert_only_for_append_only_histories():
    backend_root = Path(__file__).resolve().parents[1]
    role_script = (backend_root / "scripts" / "production_database_roles.sql").read_text()
    tables = (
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

    assert "REVOKE UPDATE, DELETE, TRUNCATE ON TABLE public.%I FROM PUBLIC, campops_app" in role_script
    assert "GRANT SELECT, INSERT ON TABLE public.%I TO campops_app" in role_script
    assert "REVOKE TRUNCATE ON TABLE public.operational_plan_revisions FROM PUBLIC, campops_app" in role_script
    assert all(f"'{table}'" in role_script for table in tables)
