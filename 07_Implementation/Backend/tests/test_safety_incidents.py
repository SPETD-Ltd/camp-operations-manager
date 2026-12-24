import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

pytest_plugins = ("test_api",)

from app.database import SessionLocal
from app.models import Employee, SafetyIncident, SafetyIncidentEvent


def test_safety_incident_record_preserves_company_scope_and_append_only_timeline(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        employee = Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"INC-{uuid.uuid4().hex[:10].upper()}",
            first_name="Safety",
            last_name="Reporter",
            is_active=True,
        )
        db.add(employee)
        db.flush()

        incident = SafetyIncident(
            id=incident_id,
            company_id=company_id,
            incident_code=f"INC-{uuid.uuid4().hex[:12].upper()}",
            occurred_at=now,
            reported_at=now + timedelta(minutes=5),
            reported_by_employee_id=employee_id,
            category="machinery",
            severity="high",
            status="reported",
            description="A factual test incident record.",
            immediate_response="Work stopped and the area was isolated.",
            created_by_user_id=user_id,
        )
        db.add(incident)
        db.flush()

        event = SafetyIncidentEvent(
            company_id=company_id,
            incident_id=incident_id,
            event_type="reported",
            event_at=now + timedelta(minutes=5),
            recorded_by_user_id=user_id,
            new_status="reported",
            details="Initial incident report recorded.",
        )
        db.add(event)
        db.commit()
        event_id = event.id

    with SessionLocal() as db:
        persisted = db.scalar(
            select(SafetyIncident).where(
                SafetyIncident.id == incident_id,
                SafetyIncident.company_id == company_id,
            )
        )
        assert persisted is not None
        assert persisted.occurred_at == now
        assert persisted.reported_at == now + timedelta(minutes=5)

        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_incident_events SET details = 'rewritten' WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()

        with pytest.raises(IntegrityError):
            invalid = SafetyIncident(
                company_id=company_id,
                incident_code=f"INC-{uuid.uuid4().hex[:12].upper()}",
                occurred_at=now,
                reported_at=now,
                reported_by_employee_id=employee_id,
                category="machinery",
                severity="high",
                status="resolved",
                description="Resolution evidence must be present.",
                created_by_user_id=user_id,
            )
            db.add(invalid)
            db.flush()
        db.rollback()

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.company_id == company_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()
