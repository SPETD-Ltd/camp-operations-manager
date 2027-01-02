import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import DBAPIError, IntegrityError

pytest_plugins = ("test_api",)

from test_api import client

from app.database import SessionLocal
from app.services.safety_restrictions import lock_machine_safety_targets
from app.models.safety_incident import SAFETY_INCIDENT_EVENT_TYPES
from app.models import (AuthorisationDefinition, EmployeeOperationalAuthorisation, MachineryCategory, MachineryType, MachineryTypeAuthorisationRequirement, Document, DocumentAttachment, Employee, SafetyIncident, SafetyIncidentAction, SafetyIncidentEvent, SafetyIncidentFinding, SafetyIncidentFindingReview, SafetyIncidentFindingSupersession, SafetyIncidentInvestigationConclusion, SafetyIncidentClosureReview, SafetyIncidentActionVerification, SafetyIncidentActionAssignmentEvent, SafetyIncidentActionDueDateRevision, SafetyIncidentActionProgressUpdate, SafetyHazard, SafetyHazardAssignmentEvent, SafetyHazardRiskAssessmentEvent, SafetyStopWorkAction, SafetyStopWorkTarget, SafetyOperationalRestriction, SafetyRestrictionTarget, ProjectLocation, SafetyEmergencyContact, SafetyEmergencyResponseProcedure, SafetyEmergencyEvacuationArrangement)





def test_machine_safety_target_locks_are_company_scoped_and_stably_ordered():
    class _Result:
        def all(self):
            return []

    class _Session:
        statement = None

        def scalars(self, statement):
            self.statement = statement
            return _Result()

    company_id = uuid.uuid4()
    first_asset_id, second_asset_id = sorted((uuid.uuid4(), uuid.uuid4()), key=str)
    db = _Session()

    assert lock_machine_safety_targets(
        db,
        company_id,
        [second_asset_id, first_asset_id, second_asset_id],
    ) == []

    compiled = db.statement.compile(dialect=postgresql.dialect())
    sql = str(compiled)
    assert "FOR UPDATE" in sql
    assert "ORDER BY machinery_assets.id" in sql
    assert "machinery_assets.company_id" in sql
    assert set(compiled.params["id_1"]) == {first_asset_id, second_asset_id}

    from app.api.machinery_workshop import _asset

    class _ScalarSession:
        statement = None

        def scalar(self, statement):
            self.statement = statement
            return object()

    asset_db = _ScalarSession()
    _asset(asset_db, company_id, first_asset_id, active=False, for_update=True)
    asset_sql = str(asset_db.statement.compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in asset_sql
    assert "machinery_assets.company_id" in asset_sql


def _delete_action_history_for_test(db, incident_id):
    """Remove append-only corrective-action children for isolated test cleanup."""
    for table_name in (
        "safety_incident_action_progress_updates",
        "safety_incident_action_verifications",
        "safety_incident_action_assignment_events",
        "safety_incident_action_due_date_revisions",
    ):
        db.execute(text(f"ALTER TABLE {table_name} DISABLE TRIGGER USER"))
        db.execute(
            text(f"DELETE FROM {table_name} WHERE incident_id = :incident_id"),
            {"incident_id": incident_id},
        )
        db.execute(text(f"ALTER TABLE {table_name} ENABLE TRIGGER USER"))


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
            employment_legacy_compatibility=True,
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




def test_safety_incident_register_date_filters_are_inclusive_and_timezone_safe(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"DATE-INC-{uuid.uuid4().hex[:8].upper()}",
            first_name="Date",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created_ids = []
    for suffix, occurred_offset, reported_offset in (
        ("EARLY", -3, -2),
        ("LATE", -1, 0),
    ):
        occurred_at = now + timedelta(days=occurred_offset)
        reported_at = now + timedelta(days=reported_offset)
        response = client.post(base, json={
            "incident_code": f"INC-DATE-{suffix}-{uuid.uuid4().hex[:6]}",
            "occurred_at": occurred_at.isoformat(),
            "reported_at": reported_at.isoformat(),
            "reported_by_employee_id": str(employee_id),
            "category": "workplace",
            "severity": "moderate",
            "description": f"{suffix.lower()} incident for date filter regression.",
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        created_ids.append(response.json()["id"])

    occurrence_match = client.get(
        base,
        params={
            "occurred_from": (now - timedelta(days=3)).isoformat(),
            "occurred_to": (now - timedelta(days=3)).isoformat(),
        },
        headers=api_context["headers"],
    )
    assert occurrence_match.status_code == 200, occurrence_match.text
    occurrence_ids = [item["id"] for item in occurrence_match.json()]
    assert created_ids[0] in occurrence_ids
    assert created_ids[1] not in occurrence_ids

    report_match = client.get(
        base,
        params={
            "reported_from": (now - timedelta(days=2)).isoformat(),
            "reported_to": now.isoformat(),
        },
        headers=api_context["headers"],
    )
    assert report_match.status_code == 200, report_match.text
    assert set(item["id"] for item in report_match.json()) >= set(created_ids)

    invalid_range = client.get(
        base,
        params={
            "occurred_from": now.isoformat(),
            "occurred_to": (now - timedelta(days=1)).isoformat(),
        },
        headers=api_context["headers"],
    )
    assert invalid_range.status_code == 422, invalid_range.text

    naive_bound = client.get(
        base,
        params={"reported_from": now.replace(tzinfo=None).isoformat()},
        headers=api_context["headers"],
    )
    assert naive_bound.status_code == 422, naive_bound.text

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id.in_([uuid.UUID(value) for value in created_ids]),
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_([uuid.UUID(value) for value in created_ids]),
        ))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_incident_assignment_changes_are_company_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_ids = [uuid.uuid4(), uuid.uuid4()]
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        for index, employee_id in enumerate(employee_ids):
            db.add(Employee(
                id=employee_id,
                company_id=company_id,
                employee_number=f"ASG-INC-{uuid.uuid4().hex[:8].upper()}",
                first_name="Incident",
                last_name=f"Assignee{index}",
                is_active=True,
                employment_legacy_compatibility=True,
            ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-ASG-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_ids[0]),
        "category": "workplace",
        "severity": "moderate",
        "description": "Assignment history regression incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])

    first = client.post(f"{base}/{incident_id}/assignment", json={
        "assigned_to_employee_id": str(employee_ids[0]),
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "details": "Initial responsible person assigned.",
    }, headers=api_context["headers"])
    assert first.status_code == 200, first.text
    assert first.json()["assigned_to_employee_id"] == str(employee_ids[0])

    second = client.post(f"{base}/{incident_id}/assignment", json={
        "assigned_to_employee_id": str(employee_ids[1]),
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Responsibility transferred to the next supervisor.",
    }, headers=api_context["headers"])
    assert second.status_code == 200, second.text
    assert second.json()["assigned_to_employee_id"] == str(employee_ids[1])

    events = client.get(f"{base}/{incident_id}/events", headers=api_context["headers"])
    assert events.status_code == 200, events.text
    assignment_events = [event for event in events.json() if event["event_type"] == "assignment_changed"]
    assert len(assignment_events) == 2
    assert assignment_events[0]["previous_assigned_to_employee_id"] is None
    assert assignment_events[0]["new_assigned_to_employee_id"] == str(employee_ids[0])
    assert assignment_events[1]["previous_assigned_to_employee_id"] == str(employee_ids[0])
    assert assignment_events[1]["new_assigned_to_employee_id"] == str(employee_ids[1])

    duplicate = client.post(f"{base}/{incident_id}/assignment", json={
        "assigned_to_employee_id": str(employee_ids[1]),
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Duplicate assignment must be rejected.",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409

    backdated = client.post(f"{base}/{incident_id}/assignment", json={
        "assigned_to_employee_id": str(employee_ids[0]),
        "event_at": (now + timedelta(seconds=30)).isoformat(),
        "details": "Backdated assignment must be rejected.",
    }, headers=api_context["headers"])
    assert backdated.status_code == 422

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(Employee.id.in_(employee_ids), Employee.company_id == company_id))
        db.commit()


def test_safety_incident_api_creates_scoped_record_and_initial_timeline(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"API-INC-{uuid.uuid4().hex[:8].upper()}",
            first_name="Incident",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    payload = {
        "incident_code": f"INC-API-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(minutes=2)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "high",
        "description": "Factual API test incident.",
        "immediate_response": "Work stopped and the area was isolated.",
    }
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json=payload, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident = created.json()
    incident_id = uuid.UUID(incident["id"])
    assert incident["company_id"] == str(company_id)
    assert incident["status"] == "reported"
    assert incident["created_by_user_id"] == str(user_id)

    listed = client.get(base, params={"status": "reported", "severity": "high"}, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == str(incident_id) for item in listed.json())

    detail = client.get(f"{base}/{incident_id}", headers=api_context["headers"])
    assert detail.status_code == 200, detail.text
    assert detail.json()["incident_code"] == payload["incident_code"].upper()

    events = client.get(f"{base}/{incident_id}/events", headers=api_context["headers"])
    assert events.status_code == 200, events.text
    assert len(events.json()) == 1
    assert events.json()[0]["event_type"] == "reported"
    assert events.json()[0]["new_status"] == "reported"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()



def test_safety_incident_lifecycle_requires_valid_order_and_resolution_evidence(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=15)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"LIFE-INC-{uuid.uuid4().hex[:8].upper()}",
            first_name="Lifecycle", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-LIFE-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "workplace",
        "severity": "moderate", "description": "Factual lifecycle transition test incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])
    endpoint = f"{base}/{incident_id}/transitions"

    invalid = client.post(endpoint, json={
        "new_status": "resolved", "event_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Attempted to skip investigation.", "resolution_notes": "Not permitted.",
    }, headers=api_context["headers"])
    assert invalid.status_code == 409, invalid.text

    for status_name, minute in [("acknowledged", 3), ("under_investigation", 4), ("monitoring", 5)]:
        response = client.post(endpoint, json={
            "new_status": status_name, "event_at": (now + timedelta(minutes=minute)).isoformat(),
            "details": f"Transition to {status_name}.",
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text

    conclusion = client.post(f"{base}/{incident_id}/investigation-conclusion", json={
        "conclusion_type": "substantiated",
        "summary": "The reported unsafe condition was confirmed.",
        "basis": "Inspection and incident records support the conclusion.",
        "limitations": "No material evidence gaps remain.",
        "event_at": (now + timedelta(minutes=5)).isoformat(),
    }, headers=api_context["headers"])
    assert conclusion.status_code == 201, conclusion.text

    resolved = client.post(endpoint, json={
        "new_status": "resolved", "event_at": (now + timedelta(minutes=6)).isoformat(),
        "details": "Resolve after documented investigation.", "resolution_notes": "The hazard was corrected and independently checked.",
    }, headers=api_context["headers"])
    assert resolved.status_code == 200, resolved.text

    review = client.post(f"{base}/{incident_id}/closure-review", json={
        "reviewer_employee_id": str(employee_id),
        "event_at": (now + timedelta(minutes=7)).isoformat(),
        "findings_summary": "Investigation findings reviewed.",
        "completed_actions_summary": "No corrective actions were required.",
        "outstanding_actions_summary": "No outstanding actions",
    }, headers=api_context["headers"])
    assert review.status_code == 201, review.text

    closed = client.post(endpoint, json={
        "new_status": "closed", "event_at": (now + timedelta(minutes=8)).isoformat(),
        "details": "Incident formally closed.",
    }, headers=api_context["headers"])
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "closed"

    events = client.get(f"{base}/{incident_id}/events", headers=api_context["headers"])
    assert events.status_code == 200, events.text
    assert [event["new_status"] for event in events.json() if event["new_status"] is not None] == [
        "reported", "acknowledged", "under_investigation", "monitoring", "resolved", "closed"
    ]

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_closure_reviews DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentClosureReview).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_closure_reviews ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentInvestigationConclusion).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()

def test_safety_incident_documents_are_scoped_and_visible_only_through_incident_permission(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_id = uuid.uuid4()
    document_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        employee = Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"EVD-{uuid.uuid4().hex[:10].upper()}",
            first_name="Evidence",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        )
        db.add(employee)
        db.flush()
        incident = SafetyIncident(
            id=incident_id,
            company_id=company_id,
            incident_code=f"INC-EVD-{uuid.uuid4().hex[:10].upper()}",
            occurred_at=now,
            reported_at=now,
            reported_by_employee_id=employee_id,
            category="workplace",
            severity="moderate",
            status="reported",
            description="Incident with linked documentary evidence.",
            created_by_user_id=user_id,
        )
        document = Document(
            id=document_id,
            company_id=company_id,
            title="Incident photograph evidence",
            created_by_user_id=user_id,
        )
        db.add_all([incident, document])
        db.flush()
        attachment = DocumentAttachment(
            company_id=company_id,
            document_id=document_id,
            target_record_type="safety_incident",
            target_record_id=incident_id,
            attachment_purpose="incident_evidence",
            attached_by_user_id=user_id,
        )
        db.add(attachment)
        db.commit()
        attachment_id = attachment.id

    response = client.get(
        f"/api/v1/companies/{company_id}/documents/{document_id}/attachments",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == str(attachment_id)
    assert response.json()[0]["target_record_type"] == "safety_incident"
    assert response.json()[0]["target_record_id"] == str(incident_id)

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE document_attachments DISABLE TRIGGER USER"))
        db.execute(delete(DocumentAttachment).where(DocumentAttachment.id == attachment_id))
        db.execute(text("ALTER TABLE document_attachments ENABLE TRIGGER USER"))
        db.delete(document)
        db.delete(incident)
        db.flush()
        db.delete(employee)
        db.commit()


def test_safety_incident_corrective_actions_are_scoped_and_require_completion_evidence(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"ACT-{uuid.uuid4().hex[:10].upper()}",
            first_name="Action",
            last_name="Owner",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-ACT-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "workplace",
        "severity": "high",
        "description": "Corrective action tracking regression incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = created.json()["id"]
    actions_url = f"{base}/{incident_id}/actions"
    created_action = client.post(actions_url, json={
        "title": "Install physical machine guard",
        "description": "Fit and verify a fixed guard over the exposed drive.",
        "assigned_to_employee_id": str(employee_id),
        "due_at": (now + timedelta(days=3)).isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Corrective action assigned to the maintenance team.",
    }, headers=api_context["headers"])
    assert created_action.status_code == 201, created_action.text
    action_id = created_action.json()["id"]
    assert created_action.json()["status"] == "open"
    assert created_action.json()["assigned_to_employee_id"] == str(employee_id)

    listed = client.get(actions_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [action_id]

    transition_url = f"{actions_url}/{action_id}/transitions"
    missing_evidence = client.post(transition_url, json={
        "new_status": "completed",
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Attempted close-out without evidence.",
    }, headers=api_context["headers"])
    assert missing_evidence.status_code == 422, missing_evidence.text

    in_progress = client.post(transition_url, json={
        "new_status": "in_progress",
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Guard installation commenced.",
    }, headers=api_context["headers"])
    assert in_progress.status_code == 200, in_progress.text
    assert in_progress.json()["status"] == "in_progress"

    completed = client.post(transition_url, json={
        "new_status": "completed",
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "details": "Guard installation inspected.",
        "completion_notes": "Guard fitted, secure and verified during inspection.",
        "completed_by_employee_id": str(employee_id),
    }, headers=api_context["headers"])
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["completed_at"] is not None

    events = client.get(f"{base}/{incident_id}/events", headers=api_context["headers"])
    assert events.status_code == 200, events.text
    event_types = [event["event_type"] for event in events.json()]
    assert "corrective_action_created" in event_types
    assert "corrective_action_status_changed" in event_types
    assert "corrective_action_completed" in event_types

    with SessionLocal() as db:
        incident_uuid = uuid.UUID(incident_id)
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_uuid,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        _delete_action_history_for_test(db, incident_uuid)
        db.execute(delete(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.incident_id == incident_uuid,
        ))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_uuid,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()


def test_safety_incident_investigation_findings_preserve_evidence_classification_and_are_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"FND-{uuid.uuid4().hex[:10].upper()}",
            first_name="Investigation",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-FND-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "high",
        "description": "Investigation finding regression incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])
    transitions = f"{base}/{incident_id}/transitions"
    for status_value, minute in [("acknowledged", 2), ("under_investigation", 3)]:
        response = client.post(transitions, json={
            "new_status": status_value,
            "event_at": (now + timedelta(minutes=minute)).isoformat(),
            "details": f"Incident {status_value}.",
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text

    findings_url = f"{base}/{incident_id}/findings"
    finding = client.post(findings_url, json={
        "finding_type": "witness_statement",
        "statement": "The operator reported hearing an unusual noise before stopping the machine.",
        "source_person": "Operator on duty",
        "observed_at": (now + timedelta(minutes=1)).isoformat(),
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "details": "Witness account recorded without treating it as an established fact.",
    }, headers=api_context["headers"])
    assert finding.status_code == 201, finding.text
    finding_id = uuid.UUID(finding.json()["id"])
    assert finding.json()["finding_type"] == "witness_statement"
    assert finding.json()["source_person"] == "Operator on duty"

    listed = client.get(findings_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [str(finding_id)]

    backdated = client.post(findings_url, json={
        "finding_type": "confirmed_fact",
        "statement": "A deliberately backdated statement.",
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Must be rejected.",
    }, headers=api_context["headers"])
    assert backdated.status_code == 422, backdated.text

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_incident_findings SET statement = 'rewritten' WHERE id = :id"),
                {"id": finding_id},
            )
            db.flush()
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_findings DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_findings ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()



def test_safety_incident_finding_reviews_are_scoped_chronological_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"REV-{uuid.uuid4().hex[:10].upper()}",
            first_name="Finding",
            last_name="Reviewer",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-REV-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(seconds=5)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "high",
        "description": "Finding review regression incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])
    transitions = f"{base}/{incident_id}/transitions"
    for status_value, minute in [("acknowledged", 10), ("under_investigation", 15)]:
        response = client.post(transitions, json={
            "new_status": status_value,
            "event_at": (now + timedelta(seconds=minute)).isoformat(),
            "details": f"Incident {status_value}.",
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text

    finding_response = client.post(f"{base}/{incident_id}/findings", json={
        "finding_type": "preliminary_observation",
        "statement": "A loose mounting bracket was observed after the machine stopped.",
        "event_at": (now + timedelta(seconds=20)).isoformat(),
        "details": "Preliminary observation entered for review.",
    }, headers=api_context["headers"])
    assert finding_response.status_code == 201, finding_response.text
    finding_id = uuid.UUID(finding_response.json()["id"])
    reviews_url = f"{base}/{incident_id}/findings/{finding_id}/reviews"

    review_response = client.post(reviews_url, json={
        "review_outcome": "corroborated",
        "review_notes": "The bracket condition was independently confirmed during inspection.",
        "event_at": (now + timedelta(seconds=25)).isoformat(),
        "details": "Finding reviewed against inspection evidence.",
    }, headers=api_context["headers"])
    assert review_response.status_code == 201, review_response.text
    review_id = uuid.UUID(review_response.json()["id"])
    assert review_response.json()["review_outcome"] == "corroborated"
    assert review_response.json()["reviewed_by_user_id"] == api_context["user_id"]

    listed = client.get(reviews_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [str(review_id)]

    backdated = client.post(reviews_url, json={
        "review_outcome": "disputed",
        "review_notes": "This review predates the finding review event.",
        "event_at": (now + timedelta(seconds=20)).isoformat(),
        "details": "Must be rejected.",
    }, headers=api_context["headers"])
    assert backdated.status_code == 422, backdated.text

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_incident_finding_reviews SET review_notes = 'rewritten' WHERE id = :id"),
                {"id": review_id},
            )
            db.flush()
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_finding_reviews DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentFindingReview).where(
            SafetyIncidentFindingReview.company_id == company_id,
            SafetyIncidentFindingReview.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_finding_reviews ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_findings DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentFinding).where(
            SafetyIncidentFinding.company_id == company_id,
            SafetyIncidentFinding.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_findings ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()



def test_safety_incident_finding_supersession_is_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=15)
    with SessionLocal() as db:
        db.add(Employee(id=employee_id, company_id=company_id,
            employee_number=f"SUP-{uuid.uuid4().hex[:10].upper()}",
            first_name="Finding", last_name="Author", is_active=True, employment_legacy_compatibility=True, ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-SUP-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "machinery",
        "severity": "moderate", "description": "Finding supersession regression incident.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])
    for status_value, minute in [("acknowledged", 2), ("under_investigation", 3)]:
        response = client.post(f"{base}/{incident_id}/transitions", json={
            "new_status": status_value, "event_at": (now + timedelta(minutes=minute)).isoformat(),
            "details": f"Incident {status_value}."
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text
    finding_ids = []
    for minute, statement in [(4, "Initial preliminary observation."), (5, "Corrected observation based on additional evidence.")]:
        response = client.post(f"{base}/{incident_id}/findings", json={
            "finding_type": "preliminary_observation", "statement": statement,
            "event_at": (now + timedelta(minutes=minute)).isoformat(), "details": "Finding recorded."
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        finding_ids.append(response.json()["id"])
    url = f"{base}/{incident_id}/findings/{finding_ids[0]}/supersessions"
    response = client.post(url, json={
        "replacement_finding_id": finding_ids[1],
        "reason": "Additional inspection evidence corrected the earlier observation.",
        "event_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(),
        "details": "Earlier finding superseded by the later recorded finding."
    }, headers=api_context["headers"])
    assert response.status_code == 201, response.text
    assert response.json()["superseded_finding_id"] == finding_ids[0]
    assert response.json()["replacement_finding_id"] == finding_ids[1]
    listed = client.get(f"{base}/{incident_id}/finding-supersessions", headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1
    duplicate = client.post(url, json={
        "replacement_finding_id": finding_ids[1], "reason": "Duplicate supersession attempt.",
        "event_at": (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat(), "details": "Must be rejected."
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409, duplicate.text
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE safety_incident_finding_supersessions SET reason = 'rewritten' WHERE superseded_finding_id = :finding_id"), {"finding_id": finding_ids[0]})
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_finding_supersessions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentFindingSupersession).where(SafetyIncidentFindingSupersession.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_finding_supersessions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_findings DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentFinding).where(SafetyIncidentFinding.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_findings ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_investigation_conclusion_is_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(id=employee_id, company_id=company_id, employee_number=f"CON-{uuid.uuid4().hex[:10].upper()}", first_name="Investigation", last_name="Reporter", is_active=True, employment_legacy_compatibility=True, ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={"incident_code": f"INC-CON-{uuid.uuid4().hex[:8]}", "occurred_at": now.isoformat(), "reported_at": (now+timedelta(seconds=5)).isoformat(), "reported_by_employee_id": str(employee_id), "category": "machinery", "severity": "moderate", "description": "Investigation conclusion regression."}, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])
    for status_value, minute in [("acknowledged", 10), ("under_investigation", 15)]:
        response=client.post(f"{base}/{incident_id}/transitions",json={"new_status":status_value,"event_at":(now+timedelta(seconds=minute)).isoformat(),"details":f"Incident {status_value}."},headers=api_context["headers"])
        assert response.status_code==200,response.text
    url=f"{base}/{incident_id}/investigation-conclusion"
    payload={"conclusion_type":"partially_substantiated","summary":"The reported equipment failure was partially substantiated.","basis":"Inspection records and witness statements support part of the reported sequence.","limitations":"The equipment was moved before all physical evidence could be recorded.","event_at":(now+timedelta(seconds=20)).isoformat()}
    response=client.post(url,json=payload,headers=api_context["headers"])
    assert response.status_code==201,response.text
    assert response.json()["conclusion_type"]=="partially_substantiated"
    fetched=client.get(url,headers=api_context["headers"])
    assert fetched.status_code==200 and fetched.json()["id"]==response.json()["id"]
    duplicate=client.post(url,json=payload|{"event_at":(now+timedelta(seconds=25)).isoformat()},headers=api_context["headers"])
    assert duplicate.status_code==409,duplicate.text
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE safety_incident_investigation_conclusions SET summary='rewritten' WHERE incident_id=:incident_id"),{"incident_id":incident_id})
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentInvestigationConclusion).where(SafetyIncidentInvestigationConclusion.incident_id==incident_id))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id==incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id==incident_id))
        db.execute(delete(Employee).where(Employee.id==employee_id,Employee.company_id==company_id))
        db.commit()



def test_safety_incident_corrective_action_effectiveness_requires_independent_post_completion_verification(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    assignee_id, verifier_id = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        for employee_id, number, first in [
            (assignee_id, "ACTV-A", "Action"),
            (verifier_id, "ACTV-V", "Independent"),
        ]:
            db.add(Employee(
                id=employee_id, company_id=company_id,
                employee_number=f"{number}-{uuid.uuid4().hex[:8].upper()}",
                first_name=first, last_name="Employee", is_active=True,
                employment_legacy_compatibility=True,
            ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident_response = client.post(base, json={
        "incident_code": f"INC-ACTV-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(seconds=5)).isoformat(),
        "reported_by_employee_id": str(assignee_id), "category": "workplace",
        "severity": "moderate", "description": "Corrective action effectiveness verification test.",
    }, headers=api_context["headers"])
    assert incident_response.status_code == 201, incident_response.text
    incident_id = uuid.UUID(incident_response.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action_response = client.post(actions_url, json={
        "title": "Repair damaged guard", "description": "Replace the damaged guard and secure its mounting.",
        "assigned_to_employee_id": str(assignee_id),
        "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(seconds=10)).isoformat(), "details": "Corrective work assigned.",
    }, headers=api_context["headers"])
    assert action_response.status_code == 201, action_response.text
    action_id = uuid.UUID(action_response.json()["id"])
    verify_url = f"{actions_url}/{action_id}/verifications"
    premature = client.post(verify_url, json={
        "outcome": "effective", "notes": "Not yet completed.",
        "verified_at": (now + timedelta(seconds=15)).isoformat(),
        "verified_by_employee_id": str(verifier_id), "details": "Premature verification.",
    }, headers=api_context["headers"])
    assert premature.status_code == 409, premature.text
    completed = client.post(f"{actions_url}/{action_id}/transitions", json={
        "new_status": "completed", "event_at": (now + timedelta(seconds=15)).isoformat(),
        "details": "Repair completed.", "completion_notes": "Replacement guard fitted and fasteners secured.",
        "completed_by_employee_id": str(assignee_id),
    }, headers=api_context["headers"])
    assert completed.status_code == 200, completed.text
    future_verification = client.post(verify_url, json={
        "outcome": "effective", "notes": "Future-dated verification must be rejected.",
        "verified_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "verified_by_employee_id": str(verifier_id), "details": "Future verification rejected.",
    }, headers=api_context["headers"])
    assert future_verification.status_code == 422, future_verification.text

    self_verification = client.post(verify_url, json={
        "outcome": "effective", "notes": "Assignee cannot verify own work.",
        "verified_at": (now + timedelta(seconds=20)).isoformat(),
        "verified_by_employee_id": str(assignee_id), "details": "Self-verification rejected.",
    }, headers=api_context["headers"])
    assert self_verification.status_code == 409, self_verification.text
    verification = client.post(verify_url, json={
        "outcome": "requires_follow_up",
        "notes": "Guard is secure, but the vibration test requires a further observation period.",
        "verified_at": (now + timedelta(seconds=20)).isoformat(),
        "verified_by_employee_id": str(verifier_id),
        "details": "Independent effectiveness review recorded.",
    }, headers=api_context["headers"])
    assert verification.status_code == 201, verification.text
    assert verification.json()["outcome"] == "requires_follow_up"
    assert verification.json()["verified_by_employee_id"] == str(verifier_id)
    listed = client.get(verify_url, headers=api_context["headers"])
    assert listed.status_code == 200 and len(listed.json()) == 1
    assert listed.json()[0]["id"] == verification.json()["id"]
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE safety_incident_action_verifications SET notes='rewritten' WHERE id=:id"), {"id": verification.json()["id"]})
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_action_verifications DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentActionVerification).where(SafetyIncidentActionVerification.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_action_verifications ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        _delete_action_history_for_test(db, incident_id)
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id))
        db.execute(delete(Employee).where(Employee.company_id == company_id, Employee.id.in_([assignee_id, verifier_id])))
        db.commit()


def test_safety_incident_corrective_action_reassignment_is_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    first_id, second_id = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        for employee_id, prefix in [(first_id, "ASGN-A"), (second_id, "ASGN-B")]:
            db.add(Employee(
                id=employee_id, company_id=company_id,
                employee_number=f"{prefix}-{uuid.uuid4().hex[:8].upper()}",
                first_name="Action", last_name="Assignee", is_active=True,
                employment_legacy_compatibility=True,
            ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident_response = client.post(base, json={
        "incident_code": f"INC-ASGN-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(first_id), "category": "workplace",
        "severity": "moderate", "description": "Corrective action assignment history test.",
    }, headers=api_context["headers"])
    assert incident_response.status_code == 201, incident_response.text
    incident_id = uuid.UUID(incident_response.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action_response = client.post(actions_url, json={
        "title": "Replace damaged handrail", "description": "Replace and secure the damaged handrail.",
        "assigned_to_employee_id": str(first_id),
        "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(), "details": "Assign handrail repair.",
    }, headers=api_context["headers"])
    assert action_response.status_code == 201, action_response.text
    action_id = uuid.UUID(action_response.json()["id"])
    assignment_url = f"{actions_url}/{action_id}/assignments"
    reassignment = client.post(assignment_url, json={
        "new_employee_id": str(second_id),
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Transfer work due to roster change.",
    }, headers=api_context["headers"])
    assert reassignment.status_code == 201, reassignment.text
    assert reassignment.json()["previous_employee_id"] == str(first_id)
    assert reassignment.json()["new_employee_id"] == str(second_id)
    action_after = client.get(f"{base}/{incident_id}", headers=api_context["headers"])
    assert action_after.status_code == 200
    action_list = client.get(actions_url, headers=api_context["headers"])
    assert action_list.status_code == 200
    assert next(item for item in action_list.json() if item["id"] == str(action_id))["assigned_to_employee_id"] == str(second_id)
    duplicate = client.post(assignment_url, json={
        "new_employee_id": str(second_id),
        "event_at": (now + timedelta(minutes=4)).isoformat(), "details": "Duplicate transfer.",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409, duplicate.text
    history = client.get(assignment_url, headers=api_context["headers"])
    assert history.status_code == 200 and len(history.json()) == 1
    assert history.json()[0]["id"] == reassignment.json()["id"]
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE safety_incident_action_assignment_events SET details='rewritten' WHERE id=:id"), {"id": reassignment.json()["id"]})
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_action_assignment_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentActionAssignmentEvent).where(SafetyIncidentActionAssignmentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_action_assignment_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id))
        db.execute(delete(Employee).where(Employee.company_id == company_id, Employee.id.in_([first_id, second_id])))
        db.commit()



def test_safety_incident_corrective_action_due_date_revisions_are_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"DUE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Action", last_name="Owner", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident_response = client.post(base, json={
        "incident_code": f"INC-DUE-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "workplace",
        "severity": "moderate", "description": "Corrective action due-date revision test.",
    }, headers=api_context["headers"])
    assert incident_response.status_code == 201, incident_response.text
    incident_id = uuid.UUID(incident_response.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    initial_due = now + timedelta(days=2)
    action_response = client.post(actions_url, json={
        "title": "Repair damaged handrail", "description": "Replace and secure the damaged handrail.",
        "assigned_to_employee_id": str(employee_id), "due_at": initial_due.isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(), "details": "Assign handrail repair.",
    }, headers=api_context["headers"])
    assert action_response.status_code == 201, action_response.text
    action_id = uuid.UUID(action_response.json()["id"])
    revisions_url = f"{actions_url}/{action_id}/due-date-revisions"
    new_due = now + timedelta(days=5)
    revision = client.post(revisions_url, json={
        "new_due_at": new_due.isoformat(), "revised_at": (now + timedelta(minutes=3)).isoformat(),
        "reason": "Replacement materials will arrive later than originally scheduled.",
    }, headers=api_context["headers"])
    assert revision.status_code == 201, revision.text
    assert datetime.fromisoformat(revision.json()["previous_due_at"]) == initial_due
    assert datetime.fromisoformat(revision.json()["new_due_at"]) == new_due
    duplicate = client.post(revisions_url, json={
        "new_due_at": new_due.isoformat(), "revised_at": (now + timedelta(minutes=4)).isoformat(),
        "reason": "No actual change.",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409, duplicate.text
    action_list = client.get(actions_url, headers=api_context["headers"])
    assert datetime.fromisoformat(next(item for item in action_list.json() if item["id"] == str(action_id))["due_at"]) == new_due
    history = client.get(revisions_url, headers=api_context["headers"])
    assert history.status_code == 200 and len(history.json()) == 1
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("UPDATE safety_incident_action_due_date_revisions SET reason='rewritten' WHERE id=:id"), {"id": revision.json()["id"]})
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_action_due_date_revisions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentActionDueDateRevision).where(SafetyIncidentActionDueDateRevision.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_action_due_date_revisions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_action_assignment_events DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_incident_action_assignment_events WHERE incident_id = :incident_id"), {"incident_id": incident_id})
        db.execute(text("ALTER TABLE safety_incident_action_assignment_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id))
        db.execute(delete(Employee).where(Employee.id == employee_id))
        db.commit()



def test_safety_incident_overdue_corrective_action_register_is_scoped_and_excludes_terminal_records(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    cutoff = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"OVERDUE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Action", last_name="Owner", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident_response = client.post(base, json={
        "incident_code": f"INC-OVERDUE-{uuid.uuid4().hex[:8]}",
        "occurred_at": (cutoff - timedelta(days=10)).isoformat(),
        "reported_at": (cutoff - timedelta(days=9)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "workplace",
        "severity": "moderate", "description": "Overdue corrective action register test.",
    }, headers=api_context["headers"])
    assert incident_response.status_code == 201, incident_response.text
    incident_id = uuid.UUID(incident_response.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    overdue_response = client.post(actions_url, json={
        "title": "Repair damaged handrail", "description": "Replace and secure the damaged handrail.",
        "assigned_to_employee_id": str(employee_id), "due_at": (cutoff - timedelta(days=2)).isoformat(),
        "event_at": (cutoff - timedelta(days=8)).isoformat(), "details": "Assign handrail repair.",
    }, headers=api_context["headers"])
    assert overdue_response.status_code == 201, overdue_response.text
    future_response = client.post(actions_url, json={
        "title": "Inspect replacement handrail", "description": "Inspect the replacement after installation.",
        "assigned_to_employee_id": str(employee_id), "due_at": (cutoff + timedelta(days=2)).isoformat(),
        "event_at": (cutoff - timedelta(days=7)).isoformat(), "details": "Schedule follow-up inspection.",
    }, headers=api_context["headers"])
    assert future_response.status_code == 201, future_response.text
    register = client.get(
        f"{base}/corrective-actions/overdue",
        params={"as_of": cutoff.isoformat()}, headers=api_context["headers"],
    )
    assert register.status_code == 200, register.text
    assert [item["id"] for item in register.json()] == [overdue_response.json()["id"]]
    naive_cutoff = client.get(
        f"{base}/corrective-actions/overdue",
        params={"as_of": cutoff.replace(tzinfo=None).isoformat()}, headers=api_context["headers"],
    )
    assert naive_cutoff.status_code == 422, naive_cutoff.text
    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id))
        db.execute(delete(Employee).where(Employee.id == employee_id))
        db.commit()


def test_safety_incident_corrective_action_cancellation_requires_and_preserves_reason(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"CANCEL-{uuid.uuid4().hex[:8].upper()}",
            first_name="Action", last_name="Owner", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident = client.post(base, json={
        "incident_code": f"INC-CANCEL-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "workplace",
        "severity": "moderate", "description": "Cancellation reason regression incident.",
    }, headers=api_context["headers"])
    assert incident.status_code == 201, incident.text
    incident_id = uuid.UUID(incident.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action = client.post(actions_url, json={
        "title": "Install temporary barrier", "description": "Install a temporary barrier around the hazard.",
        "assigned_to_employee_id": str(employee_id), "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(), "details": "Create temporary barrier action.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text
    action_id = uuid.UUID(action.json()["id"])
    transition_url = f"{actions_url}/{action_id}/transitions"
    missing_reason = client.post(transition_url, json={
        "new_status": "cancelled", "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Cancel the action without a reason.",
    }, headers=api_context["headers"])
    assert missing_reason.status_code == 422, missing_reason.text
    reason = "The hazard was eliminated by an independently approved permanent redesign; this temporary barrier is no longer required."
    cancelled = client.post(transition_url, json={
        "new_status": "cancelled", "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Cancel the superseded temporary control.", "cancellation_reason": reason,
    }, headers=api_context["headers"])
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["cancellation_reason"] == reason
    terminal = client.post(transition_url, json={
        "new_status": "in_progress", "event_at": (now + timedelta(minutes=4)).isoformat(),
        "details": "Attempt to reopen a cancelled action.",
    }, headers=api_context["headers"])
    assert terminal.status_code == 409, terminal.text
    events = client.get(f"{base}/{incident_id}/events", headers=api_context["headers"])
    assert events.status_code == 200, events.text
    assert any("Cancellation reason:" in event["details"] and reason in event["details"] for event in events.json())
    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.company_id == company_id, SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_corrective_action_completion_requires_active_company_employee_attribution(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    completing_employee_id = uuid.uuid4()
    inactive_employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add_all([
            Employee(
                id=completing_employee_id, company_id=company_id,
                employee_number=f"COMPLETE-{uuid.uuid4().hex[:8].upper()}",
                first_name="Completion", last_name="Worker", is_active=True,
                employment_legacy_compatibility=True,
            ),
            Employee(
                id=inactive_employee_id, company_id=company_id,
                employee_number=f"INACTIVE-{uuid.uuid4().hex[:8].upper()}",
                first_name="Inactive", last_name="Worker", is_active=False,
                employment_legacy_compatibility=True,
            ),
        ])
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident = client.post(base, json={
        "incident_code": f"INC-COMPLETE-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(completing_employee_id), "category": "workplace",
        "severity": "moderate", "description": "Completion attribution regression incident.",
    }, headers=api_context["headers"])
    assert incident.status_code == 201, incident.text
    incident_id = uuid.UUID(incident.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action = client.post(actions_url, json={
        "title": "Replace damaged guardrail", "description": "Replace and inspect the damaged guardrail.",
        "assigned_to_employee_id": str(completing_employee_id), "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(), "details": "Assign guardrail replacement.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text
    action_id = uuid.UUID(action.json()["id"])
    transition_url = f"{actions_url}/{action_id}/transitions"
    missing_actor = client.post(transition_url, json={
        "new_status": "completed", "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Complete without identifying the worker.", "completion_notes": "Guardrail replaced and inspected.",
    }, headers=api_context["headers"])
    assert missing_actor.status_code == 422, missing_actor.text
    inactive_actor = client.post(transition_url, json={
        "new_status": "completed", "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Attempt completion with inactive employee.", "completion_notes": "Guardrail replaced and inspected.",
        "completed_by_employee_id": str(inactive_employee_id),
    }, headers=api_context["headers"])
    assert inactive_actor.status_code == 409, inactive_actor.text
    completed = client.post(transition_url, json={
        "new_status": "completed", "event_at": (now + timedelta(minutes=3)).isoformat(),
        "details": "Complete guardrail replacement.", "completion_notes": "Guardrail replaced, fasteners torqued and area inspected.",
        "completed_by_employee_id": str(completing_employee_id),
    }, headers=api_context["headers"])
    assert completed.status_code == 200, completed.text
    assert completed.json()["status"] == "completed"
    assert completed.json()["completed_by_employee_id"] == str(completing_employee_id)
    assert completed.json()["completion_notes"] == "Guardrail replaced, fasteners torqued and area inspected."
    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.company_id == company_id, SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id.in_([completing_employee_id, inactive_employee_id]), Employee.company_id == company_id))
        db.commit()


def test_safety_incident_corrective_action_progress_updates_are_scoped_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"PROGRESS-{uuid.uuid4().hex[:8].upper()}",
            first_name="Progress", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident = client.post(base, json={
        "incident_code": f"INC-PROGRESS-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "workplace",
        "severity": "moderate", "description": "Progress update regression incident.",
    }, headers=api_context["headers"])
    assert incident.status_code == 201, incident.text
    incident_id = uuid.UUID(incident.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action = client.post(actions_url, json={
        "title": "Repair access stairs", "description": "Repair and inspect access stairs.",
        "assigned_to_employee_id": str(employee_id), "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(minutes=2)).isoformat(), "details": "Assign stair repair.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text
    action_id = uuid.UUID(action.json()["id"])
    progress_url = f"{actions_url}/{action_id}/progress"
    payload = {
        "progress_at": (now + timedelta(minutes=3)).isoformat(),
        "progress_summary": "Replacement treads fitted; inspection is underway.",
        "blockers": "One handrail bracket is awaiting delivery.",
        "next_steps": "Fit bracket and complete load inspection.",
        "reported_by_employee_id": str(employee_id),
    }
    created = client.post(progress_url, json=payload, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    assert created.json()["action_id"] == str(action_id)
    assert created.json()["reported_by_employee_id"] == str(employee_id)
    assert created.json()["blockers"] == payload["blockers"]
    listed = client.get(progress_url, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1
    assert listed.json()[0]["progress_summary"] == payload["progress_summary"]
    progress_id = uuid.UUID(created.json()["id"])
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                SafetyIncidentActionProgressUpdate.__table__.update()
                .where(SafetyIncidentActionProgressUpdate.id == progress_id)
                .values(progress_summary="Rewritten history")
            )
            db.commit()
        db.rollback()
        db.execute(text("ALTER TABLE safety_incident_action_progress_updates DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentActionProgressUpdate).where(SafetyIncidentActionProgressUpdate.id == progress_id))
        db.execute(text("ALTER TABLE safety_incident_action_progress_updates ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.company_id == company_id, SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_incident_resolution_requires_completed_and_effective_corrective_actions(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    worker_id, verifier_id = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add_all([
            Employee(id=worker_id, company_id=company_id, employee_number=f"RES-W-{uuid.uuid4().hex[:8].upper()}", first_name="Action", last_name="Worker", is_active=True, employment_legacy_compatibility=True, ),
            Employee(id=verifier_id, company_id=company_id, employee_number=f"RES-V-{uuid.uuid4().hex[:8].upper()}", first_name="Independent", last_name="Verifier", is_active=True, employment_legacy_compatibility=True, ),
        ])
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    incident = client.post(base, json={
        "incident_code": f"INC-RES-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(seconds=5)).isoformat(),
        "reported_by_employee_id": str(worker_id), "category": "workplace",
        "severity": "high", "description": "Resolution gate regression incident.",
    }, headers=api_context["headers"])
    assert incident.status_code == 201, incident.text
    incident_id = uuid.UUID(incident.json()["id"])
    actions_url = f"{base}/{incident_id}/actions"
    action = client.post(actions_url, json={
        "title": "Install permanent machine guard", "description": "Install and inspect a permanent guard.",
        "assigned_to_employee_id": str(worker_id), "due_at": (now + timedelta(days=2)).isoformat(),
        "event_at": (now + timedelta(seconds=10)).isoformat(), "details": "Assign permanent guard installation.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text
    action_id = uuid.UUID(action.json()["id"])
    for status_name, minute in [("acknowledged", 15), ("under_investigation", 20), ("monitoring", 25)]:
        changed = client.post(f"{base}/{incident_id}/transitions", json={
            "new_status": status_name, "event_at": (now + timedelta(seconds=minute)).isoformat(),
            "details": f"Move incident to {status_name}.",
        }, headers=api_context["headers"])
        assert changed.status_code == 200, changed.text
    completed = client.post(f"{actions_url}/{action_id}/transitions", json={
        "new_status": "completed", "event_at": (now + timedelta(seconds=30)).isoformat(),
        "details": "Complete guard installation.", "completion_notes": "Guard fitted and checked.",
        "completed_by_employee_id": str(worker_id),
    }, headers=api_context["headers"])
    assert completed.status_code == 200, completed.text
    conclusion_url = f"{base}/{incident_id}/investigation-conclusion"
    conclusion = client.post(conclusion_url, json={
        "conclusion_type": "substantiated",
        "summary": "The unsafe access condition was confirmed.",
        "basis": "The inspection and corrective action records support the finding.",
        "limitations": "No material evidence gaps remain for this conclusion.",
        "event_at": (now + timedelta(seconds=35)).isoformat(),
    }, headers=api_context["headers"])
    assert conclusion.status_code == 201, conclusion.text
    resolution_url = f"{base}/{incident_id}/transitions"
    resolution_payload = {
        "new_status": "resolved", "event_at": (now + timedelta(seconds=45)).isoformat(),
        "details": "Resolve after corrective action verification.",
        "resolution_notes": "Corrective action completed and independently verified effective.",
    }
    missing_verification = client.post(resolution_url, json=resolution_payload, headers=api_context["headers"])
    assert missing_verification.status_code == 409, missing_verification.text
    verification_url = f"{actions_url}/{action_id}/verifications"
    ineffective = client.post(verification_url, json={
        "outcome": "ineffective", "notes": "Guard installation did not fully eliminate access.",
        "verified_at": (now + timedelta(seconds=40)).isoformat(), "verified_by_employee_id": str(verifier_id),
        "details": "Independent check identified remaining exposure.",
    }, headers=api_context["headers"])
    assert ineffective.status_code == 201, ineffective.text
    blocked = client.post(resolution_url, json=resolution_payload, headers=api_context["headers"])
    assert blocked.status_code == 409, blocked.text
    effective = client.post(verification_url, json={
        "outcome": "effective", "notes": "Guard now prevents access to the moving components.",
        "verified_at": (now + timedelta(seconds=50)).isoformat(), "verified_by_employee_id": str(verifier_id),
        "details": "Independent follow-up confirmed effective control.",
    }, headers=api_context["headers"])
    assert effective.status_code == 201, effective.text
    resolution_payload["event_at"] = (now + timedelta(seconds=50)).isoformat()
    resolved = client.post(resolution_url, json=resolution_payload, headers=api_context["headers"])
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"
    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_action_verifications DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentActionVerification).where(SafetyIncidentActionVerification.company_id == company_id, SafetyIncidentActionVerification.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_action_verifications ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentInvestigationConclusion).where(SafetyIncidentInvestigationConclusion.company_id == company_id, SafetyIncidentInvestigationConclusion.incident_id == incident_id))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentAction).where(SafetyIncidentAction.company_id == company_id, SafetyIncidentAction.incident_id == incident_id))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id.in_([worker_id, verifier_id]), Employee.company_id == company_id))
        db.commit()


def test_safety_incident_resolution_requires_formal_investigation_conclusion(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"CON-GATE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Investigation", last_name="Officer", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-CON-GATE-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(seconds=5)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "workplace", "severity": "high",
        "description": "Formal conclusion resolution-gate regression.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])

    for status_name, minute in [("acknowledged", 10), ("under_investigation", 15), ("monitoring", 20)]:
        changed = client.post(f"{base}/{incident_id}/transitions", json={
            "new_status": status_name,
            "event_at": (now + timedelta(seconds=minute)).isoformat(),
            "details": f"Move incident to {status_name}.",
        }, headers=api_context["headers"])
        assert changed.status_code == 200, changed.text

    resolution_payload = {
        "new_status": "resolved",
        "event_at": (now + timedelta(seconds=25)).isoformat(),
        "details": "Resolve after formal investigation conclusion.",
        "resolution_notes": "The investigation conclusion is recorded.",
    }
    blocked = client.post(f"{base}/{incident_id}/transitions", json=resolution_payload, headers=api_context["headers"])
    assert blocked.status_code == 409, blocked.text

    conclusion = client.post(f"{base}/{incident_id}/investigation-conclusion", json={
        "conclusion_type": "partially_substantiated",
        "summary": "The reported unsafe condition was partially substantiated.",
        "basis": "Inspection findings and contemporaneous records support the core concern.",
        "limitations": "Some witness recollections could not be independently confirmed.",
        "event_at": (now + timedelta(seconds=25)).isoformat(),
    }, headers=api_context["headers"])
    assert conclusion.status_code == 201, conclusion.text

    resolved = client.post(f"{base}/{incident_id}/transitions", json={
        **resolution_payload,
        "event_at": (now + timedelta(seconds=30)).isoformat(),
    }, headers=api_context["headers"])
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_closure_reviews DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentClosureReview).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_closure_reviews ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentInvestigationConclusion).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_closure_requires_formal_review_and_management_decision(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"CLOSE-REV-{uuid.uuid4().hex[:8].upper()}",
            first_name="Closure", last_name="Reviewer", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-CLOSE-REV-{uuid.uuid4().hex[:8]}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(seconds=5)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "workplace", "severity": "moderate",
        "description": "Formal closure review regression.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = uuid.UUID(created.json()["id"])

    for status_name, minute in [("acknowledged", 10), ("under_investigation", 15), ("monitoring", 20)]:
        changed = client.post(f"{base}/{incident_id}/transitions", json={
            "new_status": status_name,
            "event_at": (now + timedelta(seconds=minute)).isoformat(),
            "details": f"Move incident to {status_name}.",
        }, headers=api_context["headers"])
        assert changed.status_code == 200, changed.text

    conclusion = client.post(f"{base}/{incident_id}/investigation-conclusion", json={
        "conclusion_type": "partially_substantiated",
        "summary": "The concern was partially substantiated.",
        "basis": "The inspection and records support the conclusion.",
        "limitations": "Some witness evidence remains incomplete.",
        "event_at": (now + timedelta(seconds=25)).isoformat(),
    }, headers=api_context["headers"])
    assert conclusion.status_code == 201, conclusion.text

    resolved = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "resolved", "event_at": (now + timedelta(seconds=30)).isoformat(),
        "details": "Resolve following investigation.", "resolution_notes": "Immediate issue addressed.",
    }, headers=api_context["headers"])
    assert resolved.status_code == 200, resolved.text

    close_payload = {
        "new_status": "closed", "event_at": (now + timedelta(seconds=45)).isoformat(),
        "details": "Close after formal review.", "resolution_notes": None,
    }
    blocked = client.post(f"{base}/{incident_id}/transitions", json=close_payload, headers=api_context["headers"])
    assert blocked.status_code == 409, blocked.text

    missing_decision = client.post(f"{base}/{incident_id}/closure-review", json={
        "reviewer_employee_id": str(employee_id),
        "event_at": (now + timedelta(seconds=35)).isoformat(),
        "findings_summary": "Investigation findings reviewed.",
        "completed_actions_summary": "No corrective actions were required.",
        "outstanding_actions_summary": "A longer-term site improvement remains outstanding.",
    }, headers=api_context["headers"])
    assert missing_decision.status_code == 422, missing_decision.text

    review = client.post(f"{base}/{incident_id}/closure-review", json={
        "reviewer_employee_id": str(employee_id),
        "event_at": (now + timedelta(seconds=40)).isoformat(),
        "findings_summary": "Investigation findings reviewed.",
        "completed_actions_summary": "No corrective actions were required.",
        "outstanding_actions_summary": "A longer-term site improvement remains outstanding.",
        "management_decision": "Management accepts the residual item and assigns it to the facilities work plan.",
    }, headers=api_context["headers"])
    assert review.status_code == 201, review.text
    assert review.json()["reviewer_employee_id"] == str(employee_id)
    assert review.json()["outstanding_actions_summary"] == "A longer-term site improvement remains outstanding."
    listed_review = client.get(f"{base}/{incident_id}/closure-review", headers=api_context["headers"])
    assert listed_review.status_code == 200, listed_review.text
    assert listed_review.json()["id"] == review.json()["id"]
    duplicate = client.post(f"{base}/{incident_id}/closure-review", json={
        "reviewer_employee_id": str(employee_id),
        "event_at": (now + timedelta(seconds=40)).isoformat(),
        "findings_summary": "Duplicate review.",
        "completed_actions_summary": "No corrective actions were required.",
        "outstanding_actions_summary": "No outstanding actions",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409, duplicate.text
    review_id = uuid.UUID(review.json()["id"])
    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(SafetyIncidentClosureReview.__table__.update().where(
                SafetyIncidentClosureReview.id == review_id
            ).values(findings_summary="Rewritten review"))
            db.commit()
        db.rollback()

    closed = client.post(f"{base}/{incident_id}/transitions", json=close_payload, headers=api_context["headers"])
    assert closed.status_code == 200, closed.text
    assert closed.json()["status"] == "closed"

    missing_reopening_reason = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "under_investigation",
        "event_at": (now + timedelta(seconds=60)).isoformat(),
        "details": "Reopen after new evidence.",
    }, headers=api_context["headers"])
    assert missing_reopening_reason.status_code == 422, missing_reopening_reason.text

    stale_reopening = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "under_investigation",
        "event_at": (now + timedelta(seconds=40)).isoformat(),
        "details": "Attempt to reopen out of chronology.",
        "reopening_reason": "New evidence was received.",
    }, headers=api_context["headers"])
    assert stale_reopening.status_code == 422, stale_reopening.text

    reopened = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "under_investigation",
        "event_at": (now + timedelta(seconds=60)).isoformat(),
        "details": "Reopen after new evidence.",
        "reopening_reason": "New witness evidence materially changes the original incident assessment.",
    }, headers=api_context["headers"])
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["status"] == "under_investigation"
    assert reopened.json()["resolved_at"] is None

    monitoring_again = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "monitoring",
        "event_at": (now + timedelta(seconds=65)).isoformat(),
        "details": "Resume monitoring after the reopened investigation.",
    }, headers=api_context["headers"])
    assert monitoring_again.status_code == 200, monitoring_again.text

    missing_new_conclusion = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "resolved",
        "event_at": (now + timedelta(seconds=70)).isoformat(),
        "details": "Attempt resolution without a fresh conclusion.",
        "resolution_notes": "The reopened matter was assessed.",
    }, headers=api_context["headers"])
    assert missing_new_conclusion.status_code == 409, missing_new_conclusion.text

    new_conclusion = client.post(f"{base}/{incident_id}/investigation-conclusion", json={
        "conclusion_type": "substantiated",
        "summary": "The new witness evidence substantiated the additional concern.",
        "basis": "The reopened inspection and corroborating records support the conclusion.",
        "limitations": "The original limitations remain noted where still applicable.",
        "event_at": (now + timedelta(seconds=70)).isoformat(),
    }, headers=api_context["headers"])
    assert new_conclusion.status_code == 201, new_conclusion.text
    latest_conclusion = client.get(f"{base}/{incident_id}/investigation-conclusion", headers=api_context["headers"])
    assert latest_conclusion.status_code == 200, latest_conclusion.text
    assert latest_conclusion.json()["id"] == new_conclusion.json()["id"]

    resolved_again = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "resolved",
        "event_at": (now + timedelta(seconds=75)).isoformat(),
        "details": "Resolve the reopened investigation.",
        "resolution_notes": "New evidence was assessed and the matter addressed.",
    }, headers=api_context["headers"])
    assert resolved_again.status_code == 200, resolved_again.text

    premature_reclose = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "closed",
        "event_at": (now + timedelta(seconds=90)).isoformat(),
        "details": "Attempt to close without a new review.",
    }, headers=api_context["headers"])
    assert premature_reclose.status_code == 409, premature_reclose.text

    second_review = client.post(f"{base}/{incident_id}/closure-review", json={
        "reviewer_employee_id": str(employee_id),
        "event_at": (now + timedelta(seconds=80)).isoformat(),
        "findings_summary": "The reopened investigation was reviewed.",
        "completed_actions_summary": "No additional corrective actions were required.",
        "outstanding_actions_summary": "No outstanding actions",
    }, headers=api_context["headers"])
    assert second_review.status_code == 201, second_review.text
    latest_review = client.get(f"{base}/{incident_id}/closure-review", headers=api_context["headers"])
    assert latest_review.status_code == 200, latest_review.text
    assert latest_review.json()["id"] == second_review.json()["id"]

    reclosed = client.post(f"{base}/{incident_id}/transitions", json={
        "new_status": "closed",
        "event_at": (now + timedelta(seconds=95)).isoformat(),
        "details": "Close after the reopened investigation review.",
    }, headers=api_context["headers"])
    assert reclosed.status_code == 200, reclosed.text
    assert reclosed.json()["status"] == "closed"

    with SessionLocal() as db:
        reopen_event = db.scalar(select(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
            SafetyIncidentEvent.event_type == "reopened",
        ))
        assert reopen_event is not None
        assert "New witness evidence materially changes" in reopen_event.details

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_closure_reviews DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentClosureReview).where(
            SafetyIncidentClosureReview.company_id == company_id,
            SafetyIncidentClosureReview.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_closure_reviews ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentInvestigationConclusion).where(
            SafetyIncidentInvestigationConclusion.company_id == company_id,
            SafetyIncidentInvestigationConclusion.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_investigation_conclusions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.id == incident_id, SafetyIncident.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_register_category_and_attribution_filters(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_one, reporter_two, assignee_one, assignee_two = [uuid.uuid4() for _ in range(4)]
    incident_one, incident_two = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)

    with SessionLocal() as db:
        db.add_all([
            Employee(
                id=employee_id, company_id=company_id,
                employee_number=f"REG-FILTER-{uuid.uuid4().hex[:8].upper()}",
                first_name="Register", last_name=f"Person{i}", is_active=True,
                employment_legacy_compatibility=True,
            )
            for i, employee_id in enumerate([reporter_one, reporter_two, assignee_one, assignee_two])
        ])
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_one, company_id=company_id,
                incident_code=f"INC-REG-FILTER-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now + timedelta(minutes=1),
                reported_by_employee_id=reporter_one, assigned_to_employee_id=assignee_one,
                category="machinery", severity="high", status="reported",
                description="Machinery incident for register filtering.",
                created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=incident_two, company_id=company_id,
                incident_code=f"INC-REG-FILTER-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now + timedelta(minutes=2), reported_at=now + timedelta(minutes=3),
                reported_by_employee_id=reporter_two, assigned_to_employee_id=assignee_two,
                category="workplace", severity="moderate", status="reported",
                description="Workplace incident for register filtering.",
                created_by_user_id=user_id,
            ),
        ])
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    checks = [
        ({"category": "machinery"}, incident_one, incident_two),
        ({"reported_by_employee_id": str(reporter_two)}, incident_two, incident_one),
        ({"assigned_to_employee_id": str(assignee_one)}, incident_one, incident_two),
    ]
    for params, included_id, excluded_id in checks:
        response = client.get(base, params=params, headers=api_context["headers"])
        assert response.status_code == 200, response.text
        result_ids = {uuid.UUID(item["id"]) for item in response.json()}
        assert included_id in result_ids
        assert excluded_id not in result_ids

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_([incident_one, incident_two]),
        ))
        db.execute(delete(Employee).where(
            Employee.company_id == company_id,
            Employee.id.in_([reporter_one, reporter_two, assignee_one, assignee_two]),
        ))
        db.commit()



def test_safety_incident_register_text_search_is_case_insensitive_and_company_scoped(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_code_match, description_match, unrelated = [uuid.uuid4() for _ in range(3)]
    now = datetime.now(timezone.utc).replace(microsecond=0)

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"REG-SEARCH-{uuid.uuid4().hex[:8].upper()}",
            first_name="Search", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_code_match, company_id=company_id,
                incident_code=f"INC-SEARCH-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now,
                reported_by_employee_id=reporter_id, category="machinery",
                severity="high", status="reported",
                description="Routine equipment observation.",
                created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=description_match, company_id=company_id,
                incident_code=f"INC-OTHER-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now + timedelta(minutes=1), reported_at=now + timedelta(minutes=1),
                reported_by_employee_id=reporter_id, category="workplace",
                severity="moderate", status="reported",
                description="A worker reported a loose handrail near the eastern stairway.",
                created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=unrelated, company_id=company_id,
                incident_code=f"INC-UNRELATED-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now + timedelta(minutes=2), reported_at=now + timedelta(minutes=2),
                reported_by_employee_id=reporter_id, category="workplace",
                severity="low", status="reported",
                description="Routine housekeeping observation.",
                created_by_user_id=user_id,
            ),
        ])
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    code_response = client.get(base, params={"search": "  inc-search-  "}, headers=api_context["headers"])
    assert code_response.status_code == 200, code_response.text
    code_ids = {uuid.UUID(item["id"]) for item in code_response.json()}
    assert incident_code_match in code_ids
    assert description_match not in code_ids
    assert unrelated not in code_ids

    description_response = client.get(base, params={"search": "LOOSE HANDRAIL"}, headers=api_context["headers"])
    assert description_response.status_code == 200, description_response.text
    description_ids = {uuid.UUID(item["id"]) for item in description_response.json()}
    assert description_match in description_ids
    assert incident_code_match not in description_ids
    assert unrelated not in description_ids

    whitespace_response = client.get(base, params={"search": "   "}, headers=api_context["headers"])
    assert whitespace_response.status_code == 422, whitespace_response.text

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_([incident_code_match, description_match, unrelated]),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_register_returns_filtered_total_and_page_metadata(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_ids = [uuid.uuid4() for _ in range(3)]
    now = datetime.now(timezone.utc).replace(microsecond=0)

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"REG-COUNT-{uuid.uuid4().hex[:8].upper()}",
            first_name="Count", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_ids[index], company_id=company_id,
                incident_code=f"INC-COUNT-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now + timedelta(minutes=index),
                reported_at=now + timedelta(minutes=index),
                reported_by_employee_id=reporter_id, category="counting",
                severity="high" if index < 2 else "low", status="reported",
                description="Register count fixture.",
                created_by_user_id=user_id,
            )
            for index, incident_id in enumerate(incident_ids)
        ])
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    response = client.get(
        base,
        params={"search": "Register count fixture", "severity": "high", "limit": 1, "offset": 1},
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    assert len(response.json()) == 1
    assert response.headers["X-Total-Count"] == "2"
    assert response.headers["X-Page-Limit"] == "1"
    assert response.headers["X-Page-Offset"] == "1"

    empty_page = client.get(
        base,
        params={"search": "Register count fixture", "severity": "high", "limit": 1, "offset": 5},
        headers=api_context["headers"],
    )
    assert empty_page.status_code == 200, empty_page.text
    assert empty_page.json() == []
    assert empty_page.headers["X-Total-Count"] == "2"

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_register_sort_controls_are_allowlisted_and_stable(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_ids = [uuid.uuid4() for _ in range(3)]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    severities = ["low", "critical", "high"]

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"REG-SORT-{uuid.uuid4().hex[:8].upper()}",
            first_name="Sort", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_id, company_id=company_id,
                incident_code=f"INC-SORT-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now + timedelta(minutes=index),
                reported_at=now + timedelta(minutes=2 - index),
                reported_by_employee_id=reporter_id, category="sorting",
                severity=severity, status="reported",
                description=f"Sort control fixture {index}.",
                created_by_user_id=user_id,
            )
            for index, (incident_id, severity) in enumerate(zip(incident_ids, severities))
        ])
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    ascending = client.get(base, params={"search": "Sort control fixture", "sort_by": "severity", "sort_order": "asc"}, headers=api_context["headers"])
    assert ascending.status_code == 200, ascending.text
    ascending_ids = [uuid.UUID(item["id"]) for item in ascending.json()]
    assert ascending_ids == [incident_ids[1], incident_ids[2], incident_ids[0]]

    descending = client.get(base, params={"search": "Sort control fixture", "sort_by": "severity", "sort_order": "desc"}, headers=api_context["headers"])
    assert descending.status_code == 200, descending.text
    descending_ids = [uuid.UUID(item["id"]) for item in descending.json()]
    assert descending_ids == [incident_ids[0], incident_ids[2], incident_ids[1]]

    invalid_sort = client.get(base, params={"sort_by": "created_by_user_id"}, headers=api_context["headers"])
    assert invalid_sort.status_code == 422, invalid_sort.text
    invalid_order = client.get(base, params={"sort_order": "sideways"}, headers=api_context["headers"])
    assert invalid_order.status_code == 422, invalid_order.text

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()

def test_safety_incident_dashboard_summary_is_company_scoped_and_distinguishes_workflow_states(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_ids = [uuid.uuid4() for _ in range(5)]
    now = datetime.now(timezone.utc)
    fixtures = [
        ("reported", "critical"),
        ("acknowledged", "high"),
        ("under_investigation", "critical"),
        ("action_assigned", "moderate"),
        ("monitoring", "low"),
    ]

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"DASH-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_id, company_id=company_id,
                incident_code=f"INC-DASH-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now + timedelta(minutes=index),
                reported_at=now + timedelta(minutes=index),
                reported_by_employee_id=reporter_id,
                category="dashboard", severity=severity, status=incident_status,
                description=f"Dashboard summary fixture {index}.",
                created_by_user_id=user_id,
            )
            for index, (incident_id, (incident_status, severity)) in enumerate(zip(incident_ids, fixtures))
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["total_incidents"] == 5
    assert summary["unresolved_incidents"] == 5
    assert summary["critical_unresolved_incidents"] == 2
    assert summary["new_reports"] == 1
    assert summary["acknowledged_incidents"] == 1
    assert summary["actions_in_progress"] == 2
    assert summary["monitoring_incidents"] == 1
    assert summary["resolved_incidents"] == 0
    assert summary["status_counts"] == {
        "reported": 1,
        "acknowledged": 1,
        "under_investigation": 1,
        "action_assigned": 1,
        "monitoring": 1,
        "resolved": 0,
        "closed": 0,
    }

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_dashboard_summary_reports_unresolved_aging_and_oldest_age(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_ids = [uuid.uuid4() for _ in range(5)]
    now = datetime.now(timezone.utc)
    fixtures = [
        ("reported", 0.5),
        ("acknowledged", 3),
        ("under_investigation", 14),
        ("monitoring", 45),
        ("resolved", 60),
    ]

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"DASHAGE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Aging", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_ids[index], company_id=company_id,
                incident_code=f"INC-AGE-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now - timedelta(days=age_days),
                reported_at=now - timedelta(days=age_days),
                reported_by_employee_id=reporter_id,
                category="dashboard-aging", severity="moderate", status=incident_status,
                description=f"Dashboard aging fixture {index}.",
                resolved_at=(now - timedelta(days=age_days - 1)) if incident_status == "resolved" else None,
                resolution_notes="Corrective work completed." if incident_status == "resolved" else None,
                created_by_user_id=user_id,
            )
            for index, (incident_status, age_days) in enumerate(fixtures)
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["unresolved_aging"] == {
        "under_1_day": 1,
        "1_to_7_days": 1,
        "7_to_30_days": 1,
        "30_days_or_more": 1,
    }
    assert summary["oldest_unresolved_age_days"] >= 44
    assert summary["oldest_unresolved_age_days"] <= 45

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_dashboard_summary_reports_outstanding_corrective_action_oversight(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    active_incident_id = uuid.uuid4()
    resolved_incident_id = uuid.uuid4()
    action_ids = [uuid.uuid4() for _ in range(5)]
    incident_ids = [active_incident_id, resolved_incident_id]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"DASHACT-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Actions", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=active_incident_id, company_id=company_id,
                incident_code=f"INC-DASH-ACT-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now - timedelta(days=2), reported_at=now - timedelta(days=2),
                reported_by_employee_id=reporter_id, category="dashboard-actions",
                severity="high", status="under_investigation",
                description="Active incident for corrective action dashboard.",
                created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=resolved_incident_id, company_id=company_id,
                incident_code=f"INC-DASH-RES-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=now - timedelta(days=5), reported_at=now - timedelta(days=5),
                reported_by_employee_id=reporter_id, category="dashboard-actions",
                severity="moderate", status="resolved",
                description="Resolved incident actions must not appear as outstanding.",
                resolved_at=now - timedelta(days=1), resolution_notes="Resolved after review.",
                created_by_user_id=user_id,
            ),
        ])
        db.flush()
        db.add_all([
            SafetyIncidentAction(
                id=action_ids[0], company_id=company_id, incident_id=active_incident_id,
                title="Overdue unassigned action", description="An overdue corrective action.",
                due_at=now - timedelta(days=2), status="open",
                assigned_to_employee_id=None, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[1], company_id=company_id, incident_id=active_incident_id,
                title="Due soon assigned action", description="A corrective action due soon.",
                due_at=now + timedelta(days=3), status="in_progress",
                assigned_to_employee_id=reporter_id, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[2], company_id=company_id, incident_id=active_incident_id,
                title="Later unassigned action", description="A corrective action due later.",
                due_at=now + timedelta(days=10), status="open",
                assigned_to_employee_id=None, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[3], company_id=company_id, incident_id=active_incident_id,
                title="Completed action", description="A completed corrective action.",
                due_at=now - timedelta(days=4), status="completed",
                completed_at=now - timedelta(days=1), completion_notes="Work completed.",
                assigned_to_employee_id=reporter_id, completed_by_employee_id=reporter_id,
                created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[4], company_id=company_id, incident_id=resolved_incident_id,
                title="Resolved incident action", description="An action on a resolved incident.",
                due_at=now - timedelta(days=3), status="open",
                assigned_to_employee_id=None, created_by_user_id=user_id,
            ),
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    assert response.json()["corrective_actions"] == {
        "outstanding": 3,
        "open": 2,
        "in_progress": 1,
        "overdue": 1,
        "due_within_7_days": 1,
        "unassigned": 2,
    }

    with SessionLocal() as db:
        db.execute(delete(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.id.in_(action_ids),
        ))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_dashboard_summary_reports_active_hazards_stop_work_and_restrictions(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    hazard_ids = [uuid.uuid4(), uuid.uuid4()]
    stop_ids = [uuid.uuid4(), uuid.uuid4()]
    restriction_ids = [uuid.uuid4(), uuid.uuid4()]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"DASHSAFE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Safety", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyHazard(
                id=hazard_ids[0], company_id=company_id, hazard_code=f"HAZ-{uuid.uuid4().hex[:8].upper()}",
                reported_at=now, reported_by_employee_id=employee_id, category="machinery",
                severity="critical", status="reported", description="Critical active hazard.", created_by_user_id=user_id,
            ),
            SafetyHazard(
                id=hazard_ids[1], company_id=company_id, hazard_code=f"HAZ-{uuid.uuid4().hex[:8].upper()}",
                reported_at=now, reported_by_employee_id=employee_id, category="facility",
                severity="high", status="resolved", description="Resolved hazard.", resolved_at=now,
                resolution_notes="Hazard corrected and verified.", created_by_user_id=user_id,
            ),
            SafetyStopWorkAction(
                id=stop_ids[0], company_id=company_id, action_code=f"STOP-{uuid.uuid4().hex[:8].upper()}",
                stopped_by_employee_id=employee_id, stopped_at=now, scope_type="machine",
                reason="Unsafe machinery operation.", status="active", created_by_user_id=user_id,
            ),
            SafetyStopWorkAction(
                id=stop_ids[1], company_id=company_id, action_code=f"STOP-{uuid.uuid4().hex[:8].upper()}",
                stopped_by_employee_id=employee_id, stopped_at=now, scope_type="work_area",
                reason="Resumed work.", status="resumed", resumed_at=now, resumed_by_employee_id=employee_id,
                resume_notes="Inspection completed and work safely resumed.", created_by_user_id=user_id,
            ),
            SafetyOperationalRestriction(
                id=restriction_ids[0], company_id=company_id, restriction_code=f"REST-{uuid.uuid4().hex[:8].upper()}",
                restriction_type="machinery_prohibited", severity="high", status="active",
                reason="Machine must not operate pending repair.", imposed_at=now,
                imposed_by_employee_id=employee_id, created_by_user_id=user_id,
            ),
            SafetyOperationalRestriction(
                id=restriction_ids[1], company_id=company_id, restriction_code=f"REST-{uuid.uuid4().hex[:8].upper()}",
                restriction_type="activity_suspended", severity="moderate", status="cleared",
                reason="Temporary activity restriction.", imposed_at=now, imposed_by_employee_id=employee_id,
                cleared_by_user_id=user_id, cleared_at=now, clearance_notes="Controls verified.", created_by_user_id=user_id,
            ),
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["active_hazards"] == 1
    assert summary["critical_active_hazards"] == 1
    assert summary["active_stop_work_actions"] == 1
    assert summary["active_operational_restrictions"] == 1

    with SessionLocal() as db:
        db.execute(delete(SafetyOperationalRestriction).where(SafetyOperationalRestriction.company_id == company_id, SafetyOperationalRestriction.id.in_(restriction_ids)))
        db.execute(delete(SafetyStopWorkAction).where(SafetyStopWorkAction.company_id == company_id, SafetyStopWorkAction.id.in_(stop_ids)))
        db.execute(delete(SafetyHazard).where(SafetyHazard.company_id == company_id, SafetyHazard.id.in_(hazard_ids)))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_incident_dashboard_summary_reports_recent_incident_category_trends(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    incident_ids = [uuid.uuid4() for _ in range(5)]
    now = datetime.now(timezone.utc)
    fixtures = [
        ("machinery", now - timedelta(days=2)),
        ("machinery", now - timedelta(days=12)),
        ("vehicle", now - timedelta(days=7)),
        ("older-category", now - timedelta(days=31)),
        ("future-category", now + timedelta(days=1)),
    ]

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"DASHTREND-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Trend", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_ids[index], company_id=company_id,
                incident_code=f"INC-TREND-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=occurred_at, reported_at=now,
                reported_by_employee_id=reporter_id, category=category,
                severity="moderate", status="reported",
                description=f"Dashboard category trend fixture {index}.",
                created_by_user_id=user_id,
            )
            for index, (category, occurred_at) in enumerate(fixtures)
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    trends = response.json()["incident_category_trends"]
    assert trends["period_days"] == 30
    assert trends["reported_events"] == 3
    assert [(item["category"], item["count"]) for item in trends["by_category"]] == [
        ("machinery", 2),
        ("vehicle", 1),
    ]
    assert datetime.fromisoformat(trends["window_start"]) < datetime.fromisoformat(trends["window_end"])

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()


def test_safety_incident_dashboard_summary_reports_recent_incident_location_trends(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    reporter_id = uuid.uuid4()
    location_ids = [uuid.uuid4(), uuid.uuid4()]
    incident_ids = [uuid.uuid4() for _ in range(4)]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=reporter_id, company_id=company_id,
            employee_number=f"DASHLOC-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Location", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.add_all([
            ProjectLocation(
                id=location_ids[0], company_id=company_id, code=f"LOC-A-{uuid.uuid4().hex[:5].upper()}",
                name="Workshop", recorded_by_user_id=user_id,
            ),
            ProjectLocation(
                id=location_ids[1], company_id=company_id, code=f"LOC-B-{uuid.uuid4().hex[:5].upper()}",
                name="Fuel Store", recorded_by_user_id=user_id,
            ),
        ])
        db.flush()
        fixtures = [
            (location_ids[0], now - timedelta(days=2)),
            (location_ids[0], now - timedelta(days=8)),
            (location_ids[1], now - timedelta(days=4)),
            (None, now - timedelta(days=3)),
        ]
        db.add_all([
            SafetyIncident(
                id=incident_ids[index], company_id=company_id,
                incident_code=f"INC-LOC-{index}-{uuid.uuid4().hex[:6].upper()}",
                occurred_at=occurred_at, reported_at=now,
                reported_by_employee_id=reporter_id, project_location_id=location_id,
                category="site-safety", severity="moderate", status="reported",
                description=f"Dashboard location trend fixture {index}.",
                created_by_user_id=user_id,
            )
            for index, (location_id, occurred_at) in enumerate(fixtures)
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    trends = response.json()["incident_location_trends"]
    assert trends["period_days"] == 30
    assert trends["reported_events"] == 4
    assert [(item["location_name"], item["count"]) for item in trends["by_location"]] == [
        ("Workshop", 2), ("Fuel Store", 1), ("Location not recorded", 1),
    ]

    with SessionLocal() as db:
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(ProjectLocation).where(
            ProjectLocation.company_id == company_id,
            ProjectLocation.id.in_(location_ids),
        ))
        db.execute(delete(Employee).where(Employee.id == reporter_id, Employee.company_id == company_id))
        db.commit()



def test_safety_incident_dashboard_summary_reports_current_suspended_machinery_authorisations(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    today = datetime.now(timezone.utc).date()
    employee_ids = [uuid.uuid4() for _ in range(6)]
    category_id = uuid.uuid4()
    machinery_type_ids = [uuid.uuid4(), uuid.uuid4()]
    machinery_definition_id = uuid.uuid4()
    unrelated_definition_id = uuid.uuid4()

    with SessionLocal() as db:
        db.add_all([
            Employee(
                id=employee_id, company_id=company_id,
                employee_number=f"DASHAUTH-{index}-{uuid.uuid4().hex[:6].upper()}",
                first_name="Authorisation", last_name=f"Operator {index}",
                is_active=True,
                employment_legacy_compatibility=True,
            )
            for index, employee_id in enumerate(employee_ids)
        ])
        db.add(MachineryCategory(
            id=category_id, company_id=company_id,
            code=f"DASHAUTH-{uuid.uuid4().hex[:6].upper()}",
            name="Dashboard machinery category", created_by_user_id=user_id,
        ))
        db.add_all([
            MachineryType(
                id=type_id, company_id=company_id, category_id=category_id,
                code=f"DASHAUTH-TYPE-{index}-{uuid.uuid4().hex[:4].upper()}",
                name=f"Dashboard machinery type {index}",
                requires_operator_authorisation=True, created_by_user_id=user_id,
            )
            for index, type_id in enumerate(machinery_type_ids)
        ])
        db.add_all([
            AuthorisationDefinition(
                id=machinery_definition_id, company_id=company_id,
                code=f"DASHAUTH-MACH-{uuid.uuid4().hex[:6].upper()}",
                name="Heavy machinery operator", scope_type="equipment_type",
                is_active=True,
            ),
            AuthorisationDefinition(
                id=unrelated_definition_id, company_id=company_id,
                code=f"DASHAUTH-OTHER-{uuid.uuid4().hex[:6].upper()}",
                name="General activity authorisation", scope_type="activity",
                is_active=True,
            ),
        ])
        db.flush()
        db.add_all([
            MachineryTypeAuthorisationRequirement(
                company_id=company_id, machinery_type_id=type_id,
                authorisation_definition_id=machinery_definition_id,
                minimum_authorisation_level="independent",
                is_required=True, created_by_user_id=user_id,
            )
            for type_id in machinery_type_ids
        ])
        db.flush()

        records = [
            (0, machinery_definition_id, "suspended", today - timedelta(days=30), today + timedelta(days=30)),
            (1, machinery_definition_id, "suspended", today - timedelta(days=10), None),
            (2, machinery_definition_id, "suspended", today - timedelta(days=30), today - timedelta(days=1)),
            (3, machinery_definition_id, "suspended", today + timedelta(days=1), None),
            (4, machinery_definition_id, "active", today - timedelta(days=30), None),
            (5, unrelated_definition_id, "suspended", today - timedelta(days=30), None),
        ]
        db.add_all([
            EmployeeOperationalAuthorisation(
                company_id=company_id, employee_id=employee_ids[index],
                authorisation_definition_id=definition_id,
                scope_type="equipment_type" if definition_id == machinery_definition_id else "activity",
                scope_code=f"TEST-SCOPE-{index}",
                authorisation_level="independent",
                effective_start_date=start_date, expiry_date=expiry_date,
                grant_reason="Dashboard test fixture.",
                granted_at=datetime.now(timezone.utc),
                granted_by_user_id=user_id, status=record_status,
            )
            for index, definition_id, record_status, start_date, expiry_date in records
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    suspended = response.json()["suspended_machinery_authorisations"]
    assert suspended["total"] == 2
    assert len(suspended["by_authorisation"]) == 1
    assert suspended["by_authorisation"][0]["authorisation_code"].startswith("DASHAUTH-MACH-")
    assert suspended["by_authorisation"][0]["authorisation_name"] == "Heavy machinery operator"
    assert suspended["by_authorisation"][0]["count"] == 2

    with SessionLocal() as db:
        db.execute(delete(EmployeeOperationalAuthorisation).where(
            EmployeeOperationalAuthorisation.company_id == company_id,
            EmployeeOperationalAuthorisation.employee_id.in_(employee_ids),
        ))
        db.execute(delete(MachineryTypeAuthorisationRequirement).where(
            MachineryTypeAuthorisationRequirement.company_id == company_id,
            MachineryTypeAuthorisationRequirement.machinery_type_id.in_(machinery_type_ids),
        ))
        db.execute(delete(MachineryType).where(
            MachineryType.company_id == company_id,
            MachineryType.id.in_(machinery_type_ids),
        ))
        db.execute(delete(MachineryCategory).where(
            MachineryCategory.company_id == company_id,
            MachineryCategory.id == category_id,
        ))
        db.execute(delete(AuthorisationDefinition).where(
            AuthorisationDefinition.company_id == company_id,
            AuthorisationDefinition.id.in_([machinery_definition_id, unrelated_definition_id]),
        ))
        db.execute(delete(Employee).where(
            Employee.company_id == company_id,
            Employee.id.in_(employee_ids),
        ))
        db.commit()


def test_safety_incident_dashboard_summary_reports_high_risk_unresolved_matters(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_ids = [uuid.uuid4(), uuid.uuid4()]
    hazard_ids = [uuid.uuid4(), uuid.uuid4()]
    restriction_ids = [uuid.uuid4(), uuid.uuid4()]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"DASHRISK-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Risk", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_ids[0], company_id=company_id,
                incident_code=f"INC-RISK-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now, reported_by_employee_id=employee_id,
                category="machinery", severity="critical", status="reported",
                description="Unresolved critical incident.", created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=incident_ids[1], company_id=company_id,
                incident_code=f"INC-RISK-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now, reported_by_employee_id=employee_id,
                category="machinery", severity="high", status="resolved",
                description="Resolved high incident.", resolved_at=now,
                resolution_notes="The matter was resolved and verified.", created_by_user_id=user_id,
            ),
            SafetyHazard(
                id=hazard_ids[0], company_id=company_id,
                hazard_code=f"HAZ-RISK-{uuid.uuid4().hex[:8].upper()}",
                reported_at=now, reported_by_employee_id=employee_id,
                category="machinery", severity="high", status="under_assessment",
                description="Active high hazard.", created_by_user_id=user_id,
            ),
            SafetyHazard(
                id=hazard_ids[1], company_id=company_id,
                hazard_code=f"HAZ-RISK-{uuid.uuid4().hex[:8].upper()}",
                reported_at=now, reported_by_employee_id=employee_id,
                category="facility", severity="critical", status="closed",
                description="Closed critical hazard.", resolved_at=now,
                resolution_notes="The hazard was removed and verified.", created_by_user_id=user_id,
            ),
            SafetyOperationalRestriction(
                id=restriction_ids[0], company_id=company_id,
                restriction_code=f"REST-RISK-{uuid.uuid4().hex[:8].upper()}",
                restriction_type="machinery_prohibited", severity="critical",
                status="review_pending", reason="Critical restriction awaiting review.",
                imposed_at=now, imposed_by_employee_id=employee_id, created_by_user_id=user_id,
            ),
            SafetyOperationalRestriction(
                id=restriction_ids[1], company_id=company_id,
                restriction_code=f"REST-RISK-{uuid.uuid4().hex[:8].upper()}",
                restriction_type="activity_suspended", severity="high",
                status="cleared", reason="Cleared high restriction.",
                imposed_at=now, imposed_by_employee_id=employee_id,
                cleared_by_user_id=user_id, cleared_at=now,
                clearance_notes="Controls verified.", created_by_user_id=user_id,
            ),
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    assert response.json()["high_risk_unresolved_matters"] == {
        "incidents": 1,
        "hazards": 1,
        "operational_restrictions": 1,
    }

    with SessionLocal() as db:
        db.execute(delete(SafetyOperationalRestriction).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.id.in_(restriction_ids),
        ))
        db.execute(delete(SafetyHazard).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.id.in_(hazard_ids),
        ))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id, Employee.company_id == company_id,
        ))
        db.commit()


def test_safety_incident_dashboard_summary_reports_overdue_actions_on_high_risk_incidents(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_ids = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
    action_ids = [uuid.uuid4() for _ in range(4)]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"DASHURG-{uuid.uuid4().hex[:8].upper()}",
            first_name="Dashboard", last_name="Urgent", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.flush()
        db.add_all([
            SafetyIncident(
                id=incident_ids[0], company_id=company_id,
                incident_code=f"INC-URG-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now, reported_by_employee_id=employee_id,
                category="machinery", severity="critical", status="under_investigation",
                description="Unresolved critical incident.", created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=incident_ids[1], company_id=company_id,
                incident_code=f"INC-URG-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now, reported_by_employee_id=employee_id,
                category="facility", severity="moderate", status="under_investigation",
                description="Unresolved moderate incident.", created_by_user_id=user_id,
            ),
            SafetyIncident(
                id=incident_ids[2], company_id=company_id,
                incident_code=f"INC-URG-{uuid.uuid4().hex[:8].upper()}",
                occurred_at=now, reported_at=now, reported_by_employee_id=employee_id,
                category="vehicle", severity="critical", status="resolved",
                description="Resolved critical incident.", resolved_at=now,
                resolution_notes="Resolved and verified.", created_by_user_id=user_id,
            ),
        ])
        db.flush()
        db.add_all([
            SafetyIncidentAction(
                id=action_ids[0], company_id=company_id, incident_id=incident_ids[0],
                title="Overdue critical incident action", description="Outstanding overdue action.",
                due_at=now - timedelta(days=1), status="open",
                assigned_to_employee_id=employee_id, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[1], company_id=company_id, incident_id=incident_ids[0],
                title="Current critical incident action", description="Not yet overdue.",
                due_at=now + timedelta(days=1), status="in_progress",
                assigned_to_employee_id=employee_id, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[2], company_id=company_id, incident_id=incident_ids[1],
                title="Overdue moderate incident action", description="Not classified high risk.",
                due_at=now - timedelta(days=1), status="open",
                assigned_to_employee_id=employee_id, created_by_user_id=user_id,
            ),
            SafetyIncidentAction(
                id=action_ids[3], company_id=company_id, incident_id=incident_ids[2],
                title="Resolved incident overdue action", description="Parent incident resolved.",
                due_at=now - timedelta(days=1), status="open",
                assigned_to_employee_id=employee_id, created_by_user_id=user_id,
            ),
        ])
        db.commit()

    response = client.get(
        f"/api/v1/companies/{company_id}/safety/incidents/dashboard/summary",
        headers=api_context["headers"],
    )
    assert response.status_code == 200, response.text
    assert response.json()["overdue_high_risk_incident_actions"] == 1

    with SessionLocal() as db:
        db.execute(delete(SafetyIncidentAction).where(
            SafetyIncidentAction.company_id == company_id,
            SafetyIncidentAction.id.in_(action_ids),
        ))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id.in_(incident_ids),
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id, Employee.company_id == company_id,
        ))
        db.commit()



def test_safety_emergency_contacts_require_explicit_verification_and_are_company_scoped(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    contact_id = None
    base = f"/api/v1/companies/{company_id}/safety/emergency-contacts"

    created = client.post(base, json={
        "contact_type": "evacuation_operator",
        "contact_name": "Operator details pending confirmation",
        "organisation_name": None,
        "role_or_service": "Medical evacuation",
        "phone_primary": None,
        "phone_alternative": None,
        "email": None,
        "activation_instructions": "Confirm current activation process with the operator.",
        "coverage_or_limitations": "Not yet verified.",
        "review_due_date": None,
        "notes": "Placeholder record only. No provider or contract is asserted.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    contact_id = created.json()["id"]
    assert created.json()["verification_status"] == "unverified"
    assert created.json()["verified_at"] is None
    assert created.json()["verified_by_user_id"] is None

    listed = client.get(base, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == contact_id for item in listed.json())

    rejected = client.post(f"{base}/{contact_id}/verify", json={
        "verified_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        "verification_evidence": "A naive timestamp must not be accepted.",
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert rejected.status_code == 422, rejected.text

    future_verification = client.post(f"{base}/{contact_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "verification_evidence": "Future-dated verification must be rejected.",
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert future_verification.status_code == 422, future_verification.text

    verified_at = datetime.now(timezone.utc)
    verified = client.post(f"{base}/{contact_id}/verify", json={
        "verified_at": verified_at.isoformat(),
        "verification_evidence": "Test evidence: details independently checked for this test record.",
        "review_due_date": (date.today() + timedelta(days=90)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["verified_by_user_id"] == api_context["user_id"]
    assert verified.json()["verification_evidence"].startswith("Test evidence:")

    with SessionLocal() as db:
        db.delete(db.get(SafetyEmergencyContact, uuid.UUID(contact_id)))
        db.commit()



def test_safety_emergency_landing_zones_require_operator_confirmation_and_do_not_infer_suitability(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"

    partial_coordinates = client.post(base, json={
        "location_name": "Potential coastal landing area",
        "latitude": -9.4,
        "longitude": None,
    }, headers=api_context["headers"])
    assert partial_coordinates.status_code == 422, partial_coordinates.text

    created = client.post(base, json={
        "location_name": "Potential coastal landing area",
        "latitude": -9.4,
        "longitude": 160.0,
        "access_information": "Access details pending field confirmation.",
        "physical_description": "Physical characteristics not yet assessed.",
        "hazards_or_obstructions": "Hazards and obstructions not yet assessed.",
        "notes": "Placeholder only. Not approved for helicopter operations.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    landing_zone_id = created.json()["id"]
    assert created.json()["verification_status"] == "unverified"
    assert created.json()["verified_at"] is None
    assert created.json()["operator_confirmed_by"] is None

    listed = client.get(base, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == landing_zone_id for item in listed.json())

    rejected = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verification_evidence": "Coordinates alone are not suitability evidence.",
        "operator_confirmed_by": "Not supplied",
        "operator_confirmation_reference": "",
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert rejected.status_code == 422, rejected.text

    future_verification = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "verification_evidence": "Future-dated verification must be rejected.",
        "operator_confirmed_by": "Test helicopter operator representative",
        "operator_confirmation_reference": "TEST-OPERATOR-CONFIRMATION-002",
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert future_verification.status_code == 422, future_verification.text

    verified = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verification_evidence": "Test-only evidence of operator suitability confirmation.",
        "operator_confirmed_by": "Test helicopter operator representative",
        "operator_confirmation_reference": "TEST-OPERATOR-CONFIRMATION-001",
        "review_due_date": (date.today() + timedelta(days=90)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["verified_by_user_id"] == api_context["user_id"]
    assert verified.json()["operator_confirmed_by"] == "Test helicopter operator representative"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE landing_zone_id = :id"), {"id": uuid.UUID(landing_zone_id)})
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_landing_zones DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zones WHERE id = :id"), {"id": uuid.UUID(landing_zone_id)})
        db.execute(text("ALTER TABLE safety_emergency_landing_zones ENABLE TRIGGER USER"))
        db.commit()




def test_safety_emergency_landing_zone_status_exposes_review_currency_without_claiming_availability(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    today = date.today()
    zone_ids = {}

    def create_zone(label, coordinates=False):
        response = client.post(base, json={
            "location_name": f"Landing-zone status {label} {uuid.uuid4().hex[:6]}",
            "latitude": -9.4 if coordinates else None,
            "longitude": 160.0 if coordinates else None,
            "notes": "Test-only record. No live landing suitability or availability is asserted.",
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        return response.json()["id"]

    zone_ids["unverified"] = create_zone("unverified", coordinates=True)
    zone_ids["review_due"] = create_zone("review-due")
    zone_ids["review_date_unspecified"] = create_zone("review-date-unspecified")
    zone_ids["within_review_date"] = create_zone("within-review-date")

    def verify(zone_id, review_due_date):
        response = client.post(f"{base}/{zone_id}/verify", json={
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "verification_evidence": "Test-only operator suitability confirmation evidence.",
            "operator_confirmed_by": "Test helicopter operator representative",
            "operator_confirmation_reference": f"TEST-ZONE-{uuid.uuid4().hex[:10]}",
            "review_due_date": review_due_date.isoformat() if review_due_date else None,
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text

    verify(zone_ids["review_due"], today)
    verify(zone_ids["review_date_unspecified"], None)
    verify(zone_ids["within_review_date"], today + timedelta(days=30))

    response = client.get(f"{base}/status", headers=api_context["headers"])
    assert response.status_code == 200, response.text
    by_id = {item["id"]: item for item in response.json()}

    assert by_id[zone_ids["unverified"]]["verification_currency"] == "unverified"
    assert by_id[zone_ids["unverified"]]["coordinates_recorded"] is True
    assert by_id[zone_ids["unverified"]]["operator_suitability_confirmation_recorded"] is False
    assert by_id[zone_ids["review_due"]]["verification_currency"] == "review_due"
    assert by_id[zone_ids["review_date_unspecified"]]["verification_currency"] == "review_date_unspecified"
    assert by_id[zone_ids["within_review_date"]]["verification_currency"] == "verified_within_review_date"
    assert all(by_id[zone_id]["availability_confirmed"] is False for zone_id in zone_ids.values())
    assert all(by_id[zone_id]["as_of_date"] == today.isoformat() for zone_id in zone_ids.values())

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE company_id = :company_id AND landing_zone_id = ANY(:ids)"),
            {"company_id": company_id, "ids": [uuid.UUID(zone_id) for zone_id in zone_ids.values()]},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        # Bypass retention only while removing this test's isolated fixtures.
        db.execute(text("ALTER TABLE safety_emergency_landing_zones DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zones WHERE company_id = :company_id AND id = ANY(:ids)"),
            {"company_id": company_id, "ids": [uuid.UUID(zone_id) for zone_id in zone_ids.values()]},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zones ENABLE TRIGGER USER"))
        db.commit()


def test_safety_emergency_evacuation_arrangements_require_provider_confirmation_and_preserve_company_scope(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"

    created = client.post(base, json={
        "arrangement_type": "helicopter",
        "arrangement_name": "Medical helicopter evacuation arrangement pending confirmation",
        "provider_name": None,
        "service_or_contract_reference": None,
        "primary_emergency_number": None,
        "alternative_emergency_number": None,
        "operational_contact": None,
        "activation_instructions": "Activation process not yet confirmed.",
        "coverage_or_limitations": "Coverage and availability not yet verified.",
        "company_coverage_details": "Company coverage remains unconfirmed.",
        "valid_until": None,
        "review_due_date": None,
        "notes": "Placeholder only. No 24-hour contract or provider is asserted.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    arrangement_id = created.json()["id"]
    assert created.json()["verification_status"] == "unverified"
    assert created.json()["provider_name"] is None
    assert created.json()["verified_at"] is None

    listed = client.get(base, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == arrangement_id for item in listed.json())

    missing_provider_confirmation = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verification_evidence": "Test evidence only.",
        "provider_name": "Test provider",
        "service_or_contract_reference": "TEST-SERVICE-001",
        "provider_confirmed_by": "Test representative",
        "provider_confirmation_reference": "",
        "activation_instructions": "Call the test number and request dispatch.",
        "valid_until": None,
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert missing_provider_confirmation.status_code == 422, missing_provider_confirmation.text

    future_verification = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "verification_evidence": "Future-dated provider verification must be rejected.",
        "provider_name": "Test evacuation provider",
        "service_or_contract_reference": "TEST-SERVICE-001",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-CONFIRMATION-FUTURE",
        "activation_instructions": "Test-only activation instructions.",
        "valid_until": None,
        "review_due_date": None,
    }, headers=api_context["headers"])
    assert future_verification.status_code == 422, future_verification.text

    verified_at = datetime.now(timezone.utc) - timedelta(days=60)
    verified = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": verified_at.isoformat(),
        "verification_evidence": "Test-only evidence: provider confirmation checked for this test record.",
        "provider_name": "Test evacuation provider",
        "service_or_contract_reference": "TEST-SERVICE-001",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-CONFIRMATION-001",
        "activation_instructions": "Test-only instruction: call the verified test contact and request dispatch.",
        "valid_until": (date.today() + timedelta(days=180)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=90)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text
    assert verified.json()["verification_status"] == "verified"
    assert verified.json()["verified_by_user_id"] == api_context["user_id"]
    assert verified.json()["provider_name"] == "Test evacuation provider"
    assert verified.json()["service_or_contract_reference"] == "TEST-SERVICE-001"
    assert verified.json()["valid_until"] == (date.today() + timedelta(days=180)).isoformat()

    second_verified_at = verified_at + timedelta(days=30)
    second_verified = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": second_verified_at.isoformat(),
        "verification_evidence": "Second test-only provider confirmation cycle.",
        "provider_name": "Updated test evacuation provider",
        "service_or_contract_reference": "TEST-SERVICE-002",
        "provider_confirmed_by": "Updated test provider representative",
        "provider_confirmation_reference": "TEST-CONFIRMATION-002",
        "activation_instructions": "Updated test-only activation instructions.",
        "valid_until": (date.today() + timedelta(days=365)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=180)).isoformat(),
    }, headers=api_context["headers"])
    assert second_verified.status_code == 200, second_verified.text
    assert second_verified.json()["provider_confirmation_reference"] == "TEST-CONFIRMATION-002"

    history = client.get(f"{base}/{arrangement_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 2
    assert history.json()[0]["provider_name"] == "Test evacuation provider"
    assert history.json()[0]["provider_confirmation_reference"] == "TEST-CONFIRMATION-001"
    assert history.json()[0]["recorded_by_user_id"] == api_context["user_id"]
    assert history.json()[1]["provider_name"] == "Updated test evacuation provider"
    assert history.json()[1]["provider_confirmation_reference"] == "TEST-CONFIRMATION-002"
    assert history.json()[1]["recorded_by_user_id"] == api_context["user_id"]
    assert history.json()[0]["verified_at"] < history.json()[1]["verified_at"]

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text(
                "UPDATE safety_emergency_evacuation_arrangement_verification_events "
                "SET provider_name = 'tampered' WHERE arrangement_id = :id"
            ), {"id": uuid.UUID(arrangement_id)})
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text(
                "DELETE FROM safety_emergency_evacuation_arrangement_verification_events "
                "WHERE arrangement_id = :id"
            ), {"id": uuid.UUID(arrangement_id)})
        db.rollback()
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_evacuation_arrangement_verification_events WHERE arrangement_id = :id"), {"id": uuid.UUID(arrangement_id)})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_evacuation_arrangements WHERE id = :id"), {"id": uuid.UUID(arrangement_id)})
        db.commit()



def test_safety_emergency_evacuation_arrangement_review_required_preserves_verification_and_allows_reverification(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"
    created = client.post(base, json={
        "arrangement_type": "marine_transport",
        "arrangement_name": "Review lifecycle test arrangement",
        "activation_instructions": "Test-only activation instructions.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    arrangement_id = uuid.UUID(created.json()["id"])
    verify_payload = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verification_evidence": "Test evidence confirms provider details for this test only.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-MARINE-001",
        "provider_confirmed_by": "Test representative",
        "provider_confirmation_reference": "TEST-MARINE-CONFIRM-001",
        "activation_instructions": "Call the test provider contact.",
        "valid_until": (date.today() + timedelta(days=90)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }
    verified = client.post(f"{base}/{arrangement_id}/verify", json=verify_payload, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text
    previous_verified_at = verified.json()["verified_at"]
    previous_reference = verified.json()["provider_confirmation_reference"]

    review_url = f"{base}/{arrangement_id}/review-required"
    invalid_timezone = client.post(review_url, json={
        "event_at": "2026-12-27T09:00:00",
        "reason": "Provider confirmation requires review.",
        "evidence": "Test evidence.",
        "reference": "TEST-REVIEW-001",
    }, headers=api_context["headers"])
    assert invalid_timezone.status_code == 422
    review = client.post(review_url, json={
        "event_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Provider advised that service coverage details have changed.",
        "evidence": "Test-only record of a changed provider coverage statement.",
        "reference": "TEST-REVIEW-001",
    }, headers=api_context["headers"])
    assert review.status_code == 200, review.text
    assert review.json()["verification_status"] == "review_required"
    assert review.json()["verified_at"] == previous_verified_at
    assert review.json()["provider_confirmation_reference"] == previous_reference

    repeated = client.post(review_url, json={
        "event_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Duplicate review request.",
        "evidence": "Test-only duplicate event.",
        "reference": "TEST-REVIEW-002",
    }, headers=api_context["headers"])
    assert repeated.status_code == 409, repeated.text

    verify_payload["verified_at"] = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
    verify_payload["provider_confirmation_reference"] = "TEST-MARINE-CONFIRM-002"
    reverified = client.post(f"{base}/{arrangement_id}/verify", json=verify_payload, headers=api_context["headers"])
    assert reverified.status_code == 200, reverified.text
    assert reverified.json()["verification_status"] == "verified"
    assert reverified.json()["provider_confirmation_reference"] == "TEST-MARINE-CONFIRM-002"
    history = client.get(f"{base}/{arrangement_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 2
    assert history.json()[0]["provider_confirmation_reference"] == previous_reference
    assert history.json()[1]["provider_confirmation_reference"] == "TEST-MARINE-CONFIRM-002"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangement_verification_events "
            "WHERE company_id = :company_id AND arrangement_id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangements "
            "WHERE company_id = :company_id AND id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.commit()


def test_safety_emergency_evacuation_arrangement_retirement_requires_evidence_and_blocks_reverification(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"
    created = client.post(base, json={
        "arrangement_type": "marine_transport",
        "arrangement_name": f"Retirement test {uuid.uuid4().hex[:8]}",
        "activation_instructions": "Test-only activation instructions.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    arrangement_id = uuid.UUID(created.json()["id"])
    verify_payload = {
        "verified_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
        "verification_evidence": "Test-only provider confirmation evidence.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-RETIRE-SERVICE-001",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-RETIRE-CONFIRM-001",
        "activation_instructions": "Call the test provider contact.",
        "valid_until": (date.today() + timedelta(days=60)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }
    retire_url = f"{base}/{arrangement_id}/retire"
    retirement_payload = {
        "retired_at": datetime.now(timezone.utc).isoformat(),
        "reason": "The provider arrangement has been formally discontinued.",
        "evidence": "Test-only written provider discontinuation confirmation.",
        "reference": "TEST-ARRANGEMENT-RETIRE-001",
    }
    unverified = client.post(retire_url, json=retirement_payload, headers=api_context["headers"])
    assert unverified.status_code == 409, unverified.text

    verified = client.post(f"{base}/{arrangement_id}/verify", json=verify_payload, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text
    previous_verified_at = verified.json()["verified_at"]
    previous_reference = verified.json()["provider_confirmation_reference"]

    invalid_timezone = client.post(retire_url, json={
        **retirement_payload,
        "retired_at": datetime.now().replace(tzinfo=None).isoformat(),
    }, headers=api_context["headers"])
    assert invalid_timezone.status_code == 422

    retired = client.post(retire_url, json=retirement_payload, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text
    assert retired.json()["verification_status"] == "retired"
    assert retired.json()["verified_at"] == previous_verified_at
    assert retired.json()["provider_confirmation_reference"] == previous_reference

    duplicate = client.post(retire_url, json={
        **retirement_payload,
        "reference": "TEST-ARRANGEMENT-RETIRE-002",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409, duplicate.text

    attempted_reverification = client.post(f"{base}/{arrangement_id}/verify", json={
        **verify_payload,
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "provider_confirmation_reference": "TEST-RETIRE-CONFIRM-002",
    }, headers=api_context["headers"])
    assert attempted_reverification.status_code == 409, attempted_reverification.text

    history = client.get(f"{base}/{arrangement_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 1
    assert history.json()[0]["provider_confirmation_reference"] == previous_reference

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text(
                "UPDATE safety_emergency_evacuation_arrangements "
                "SET arrangement_name = 'Illegally rewritten retired arrangement' "
                "WHERE company_id = :company_id AND id = :arrangement_id"
            ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.rollback()

        with pytest.raises(DBAPIError):
            db.execute(text(
                "DELETE FROM safety_emergency_evacuation_arrangements "
                "WHERE company_id = :company_id AND id = :arrangement_id"
            ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.rollback()

        retained = db.execute(text(
            "SELECT arrangement_name, verification_status, provider_confirmation_reference "
            "FROM safety_emergency_evacuation_arrangements "
            "WHERE company_id = :company_id AND id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id}).mappings().one()
        assert retained["arrangement_name"] == created.json()["arrangement_name"]
        assert retained["verification_status"] == "retired"
        assert retained["provider_confirmation_reference"] == previous_reference

        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangement_verification_events "
            "WHERE company_id = :company_id AND arrangement_id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements DISABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangements "
            "WHERE company_id = :company_id AND id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements ENABLE TRIGGER USER"))
        db.commit()


def test_safety_emergency_response_procedures_require_explicit_approval_and_preserve_company_scope(api_context):
    company_id = api_context["company"]["id"]
    user_id = uuid.UUID(api_context["user_id"])
    procedure_name = f"Test fire response {uuid.uuid4().hex[:8]}"
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"

    created = client.post(endpoint, json={
        "procedure_type": "fire",
        "procedure_name": procedure_name,
        "version_number": 1,
        "scope_or_location": "Test-only location",
        "procedure_content": "Draft test content. This is not an approved operational instruction.",
        "effective_from": "2026-12-26",
        "review_due_date": "2027-01-26",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    record = created.json()
    assert record["approval_status"] == "draft"
    assert record["approved_at"] is None
    assert record["approved_by_user_id"] is None

    listed = client.get(endpoint, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == record["id"] for item in listed.json())

    approval_url = f"{endpoint}/{record['id']}/approve"
    invalid = client.post(approval_url, json={
        "approved_at": "2026-12-26T09:00:00",
        "approval_evidence": "Evidence without timezone should be rejected",
        "approval_reference": "TEST-APPROVAL-INVALID",
    }, headers=api_context["headers"])
    assert invalid.status_code == 422

    future_approval = client.post(approval_url, json={
        "approved_at": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        "approval_evidence": "Future-dated approval must be rejected.",
        "approval_reference": "TEST-APPROVAL-FUTURE",
    }, headers=api_context["headers"])
    assert future_approval.status_code == 422, future_approval.text

    approved = client.post(approval_url, json={
        "approved_at": "2026-12-26T09:00:00+11:00",
        "approval_evidence": "Test-only management approval evidence",
        "approval_reference": "TEST-APPROVAL-001",
        "effective_from": "2026-12-26",
        "review_due_date": "2027-01-26",
    }, headers=api_context["headers"])
    assert approved.status_code == 200, approved.text
    assert approved.json()["approval_status"] == "approved"
    assert approved.json()["approved_by_user_id"] == str(user_id)
    assert approved.json()["approval_reference"] == "TEST-APPROVAL-001"

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id == uuid.UUID(record["id"]),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()


def test_safety_emergency_response_procedure_status_exposes_approval_and_review_currency(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    today = date.today()
    created_ids = []

    def create_procedure(name, effective_from=None, review_due_date=None):
        response = client.post(endpoint, json={
            "procedure_type": "fire",
            "procedure_name": name,
            "version_number": 1,
            "procedure_content": "Test-only procedure content; not operational guidance.",
            "effective_from": effective_from.isoformat() if effective_from else None,
            "review_due_date": review_due_date.isoformat() if review_due_date else None,
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        record = response.json()
        created_ids.append(uuid.UUID(record["id"]))
        return record

    draft = create_procedure(f"Status draft {uuid.uuid4().hex[:8]}")
    current = create_procedure(f"Status current {uuid.uuid4().hex[:8]}", today - timedelta(days=2), today + timedelta(days=10))
    overdue = create_procedure(f"Status overdue {uuid.uuid4().hex[:8]}", today - timedelta(days=30), today - timedelta(days=1))
    future = create_procedure(f"Status future {uuid.uuid4().hex[:8]}", today + timedelta(days=2), today + timedelta(days=30))
    for record, reference in ((current, "STATUS-CURRENT"), (overdue, "STATUS-OVERDUE"), (future, "STATUS-FUTURE")):
        approved = client.post(
            f"{endpoint}/{record['id']}/approve",
            json={
                "approved_at": datetime.now(timezone.utc).isoformat(),
                "approval_evidence": "Test-only approval evidence.",
                "approval_reference": reference,
            },
            headers=api_context["headers"],
        )
        assert approved.status_code == 200, approved.text

    status_response = client.get(f"{endpoint}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    by_id = {item["id"]: item for item in status_response.json()}
    assert by_id[draft["id"]]["procedure_currency"] == "draft"
    assert by_id[current["id"]]["procedure_currency"] == "approved_within_recorded_dates"
    assert by_id[overdue["id"]]["procedure_currency"] == "review_overdue"
    assert by_id[future["id"]]["procedure_currency"] == "not_yet_effective"
    assert all(by_id[str(item)]["as_of_date"] == today.isoformat() for item in created_ids)

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id.in_(created_ids),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()



def test_safety_emergency_response_procedure_can_be_marked_review_required_with_audited_evidence(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    created = client.post(endpoint, json={
        "procedure_type": "fire",
        "procedure_name": f"Review trigger {uuid.uuid4().hex[:8]}",
        "version_number": 1,
        "procedure_content": "Test-only procedure content; not operational guidance.",
        "effective_from": (date.today() - timedelta(days=1)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    procedure_id = created.json()["id"]
    approved = client.post(f"{endpoint}/{procedure_id}/approve", json={
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "Test approval evidence.",
        "approval_reference": "TEST-REVIEW-APPROVAL",
    }, headers=api_context["headers"])
    assert approved.status_code == 200, approved.text

    review_url = f"{endpoint}/{procedure_id}/require-review"
    naive = client.post(review_url, json={
        "review_required_at": datetime.now().replace(tzinfo=None).isoformat(),
        "reason": "Test reason",
        "evidence": "Test evidence",
        "reference": "TEST-REVIEW-001",
    }, headers=api_context["headers"])
    assert naive.status_code == 422

    marked = client.post(review_url, json={
        "review_required_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Site conditions have changed and the procedure needs reassessment.",
        "evidence": "Test-only evidence of a changed site condition.",
        "reference": "TEST-REVIEW-001",
    }, headers=api_context["headers"])
    assert marked.status_code == 200, marked.text
    assert marked.json()["approval_status"] == "review_required"

    status_response = client.get(f"{endpoint}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    item = next(row for row in status_response.json() if row["id"] == procedure_id)
    assert item["procedure_currency"] == "review_required"

    duplicate = client.post(review_url, json={
        "review_required_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Duplicate review request",
        "evidence": "Duplicate test evidence",
        "reference": "TEST-REVIEW-002",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id == uuid.UUID(procedure_id),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()


def test_safety_emergency_response_procedure_retirement_requires_evidence_and_preserves_history(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    created_ids = []

    def create_procedure(name):
        created = client.post(endpoint, json={
            "procedure_type": "fire",
            "procedure_name": name,
            "version_number": 1,
            "procedure_content": "Test-only procedure content; not operational guidance.",
        }, headers=api_context["headers"])
        assert created.status_code == 201, created.text
        created_ids.append(created.json()["id"])
        return created.json()["id"]

    draft_id = create_procedure(f"Retirement draft {uuid.uuid4().hex[:8]}")
    retirement_url = f"{endpoint}/{draft_id}/retire"
    payload = {
        "retired_at": datetime.now(timezone.utc).isoformat(),
        "reason": "The procedure has been superseded after a documented review.",
        "evidence": "Test-only supersession evidence.",
        "reference": "TEST-RETIRE-001",
    }
    rejected = client.post(retirement_url, json=payload, headers=api_context["headers"])
    assert rejected.status_code == 409

    approved_id = create_procedure(f"Retirement approved {uuid.uuid4().hex[:8]}")
    approved = client.post(f"{endpoint}/{approved_id}/approve", json={
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "Test approval evidence.",
        "approval_reference": "TEST-RETIRE-APPROVAL",
    }, headers=api_context["headers"])
    assert approved.status_code == 200, approved.text
    original_approval = approved.json()["approval_evidence"]

    naive = client.post(f"{endpoint}/{approved_id}/retire", json={
        **payload,
        "retired_at": datetime.now().replace(tzinfo=None).isoformat(),
    }, headers=api_context["headers"])
    assert naive.status_code == 422

    retired = client.post(f"{endpoint}/{approved_id}/retire", json=payload, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text
    assert retired.json()["approval_status"] == "retired"
    assert retired.json()["approval_evidence"] == original_approval
    assert retired.json()["approval_reference"] == "TEST-RETIRE-APPROVAL"

    status_response = client.get(f"{endpoint}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    item = next(row for row in status_response.json() if row["id"] == approved_id)
    assert item["procedure_currency"] == "retired"

    duplicate = client.post(f"{endpoint}/{approved_id}/retire", json=payload, headers=api_context["headers"])
    assert duplicate.status_code == 409

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id.in_([uuid.UUID(item) for item in created_ids]),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()

def test_safety_incident_evacuation_activation_records_preserve_classification_and_evidence(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"EVAC-{uuid.uuid4().hex[:8].upper()}",
            first_name="Evacuation", last_name="Reporter", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()
    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-EVAC-{uuid.uuid4().hex[:8].upper()}",
        "occurred_at": now.isoformat(), "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id), "category": "medical_emergency",
        "severity": "critical", "description": "Test evacuation request and activation record.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = created.json()["id"]
    endpoint = f"{base}/{incident_id}/evacuation-activations"
    naive = client.post(endpoint, json={
        "travel_classification": "company_emergency", "activation_status": "requested",
        "event_at": (now + timedelta(minutes=2)).replace(tzinfo=None).isoformat(),
        "cost_treatment": "pending", "details": "Naive timestamp rejected.",
    }, headers=api_context["headers"])
    assert naive.status_code == 422
    unsupported = client.post(endpoint, json={
        "travel_classification": "company_emergency", "activation_status": "activated",
        "event_at": (now + timedelta(minutes=2)).isoformat(), "cost_treatment": "company_emergency",
        "provider_or_arrangement": "Unverified provider", "details": "No confirmation reference.",
    }, headers=api_context["headers"])
    assert unsupported.status_code == 422
    requested = client.post(endpoint, json={
        "travel_classification": "company_emergency", "activation_status": "requested",
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "provider_or_arrangement": "Provider name as reported", "service_reference": "SERVICE-REF-01",
        "cost_treatment": "pending",
        "details": "Request submitted; provider acceptance and activation not confirmed.",
    }, headers=api_context["headers"])
    assert requested.status_code == 201, requested.text
    request_event = requested.json()
    assert request_event["event_type"] == "emergency_evacuation_recorded"
    assert "company_emergency" in request_event["details"] and "pending" in request_event["details"]
    activated = client.post(endpoint, json={
        "travel_classification": "company_emergency", "activation_status": "activated",
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "provider_or_arrangement": "Confirmed transport arrangement",
        "activation_confirmation_reference": "PROVIDER-CONFIRM-001",
        "cost_treatment": "company_emergency", "cost_reference": "COST-RECORD-001",
        "details": "Activation confirmed by the recorded arrangement; no claim about aircraft or landing-zone suitability.",
    }, headers=api_context["headers"])
    assert activated.status_code == 201, activated.text
    activation_event = activated.json()
    assert activation_event["recorded_by_user_id"] == api_context["user_id"]
    assert "PROVIDER-CONFIRM-001" in activation_event["details"]
    personal = client.post(endpoint, json={
        "travel_classification": "personal_non_company", "activation_status": "completed",
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "provider_or_arrangement": "Personal travel arrangement",
        "activation_confirmation_reference": "PERSONAL-REF-001",
        "cost_treatment": "personal_non_company",
        "details": "Recorded separately from company emergency evacuation costs.",
    }, headers=api_context["headers"])
    assert personal.status_code == 201, personal.text
    assert "personal_non_company" in personal.json()["details"]
    mismatch = client.post(endpoint, json={
        "travel_classification": "personal_non_company", "activation_status": "requested",
        "event_at": (now + timedelta(minutes=5)).isoformat(),
        "cost_treatment": "company_emergency", "details": "Classification mismatch rejected.",
    }, headers=api_context["headers"])
    assert mismatch.status_code == 422
    listed = client.get(endpoint, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [x["id"] for x in listed.json()] == [request_event["id"], activation_event["id"], personal.json()["id"]]
    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id, SafetyIncidentEvent.incident_id == uuid.UUID(incident_id),
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(SafetyIncident.company_id == company_id, SafetyIncident.id == uuid.UUID(incident_id)))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_incident_emergency_actions_are_timezone_safe_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"EMERG-{uuid.uuid4().hex[:8].upper()}",
            first_name="Emergency",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/incidents"
    created = client.post(base, json={
        "incident_code": f"INC-EMERG-{uuid.uuid4().hex[:8].upper()}",
        "occurred_at": now.isoformat(),
        "reported_at": (now + timedelta(minutes=1)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "medical_emergency",
        "severity": "critical",
        "description": "Test emergency requiring contact notification.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    incident_id = created.json()["id"]
    endpoint = f"{base}/{incident_id}/emergency-contact-notifications"

    invalid = client.post(endpoint, json={
        "contact_name": "Test emergency contact",
        "method": "phone",
        "outcome": "no_answer",
        "notified_at": (now + timedelta(minutes=2)).replace(tzinfo=None).isoformat(),
        "details": "Timezone omission must be rejected.",
    }, headers=api_context["headers"])
    assert invalid.status_code == 422

    recorded = client.post(endpoint, json={
        "contact_name": "Test emergency contact",
        "organisation": "Test response provider",
        "contact_reference": "TEST-CONTACT-01",
        "method": "radio",
        "outcome": "reached",
        "notified_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Provider acknowledged the notification.",
    }, headers=api_context["headers"])
    assert recorded.status_code == 201, recorded.text
    event = recorded.json()
    assert event["event_type"] == "emergency_contact_notified"
    assert event["recorded_by_user_id"] == api_context["user_id"]
    assert "Test emergency contact" in event["details"]
    assert "Provider acknowledged" in event["details"]

    listed = client.get(endpoint, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert [item["id"] for item in listed.json()] == [event["id"]]

    action_endpoint = f"{base}/{incident_id}/emergency-actions"
    invalid_action = client.post(action_endpoint, json={
        "action_type": "evacuation",
        "action_taken": "Moved people to the recorded assembly location.",
        "action_at": (now + timedelta(minutes=1)).replace(tzinfo=None).isoformat(),
        "details": "Naive timestamp must be rejected.",
    }, headers=api_context["headers"])
    assert invalid_action.status_code == 422

    action = client.post(action_endpoint, json={
        "action_type": "evacuation",
        "action_taken": "Moved people to the recorded assembly location.",
        "action_at": (now + timedelta(minutes=3)).isoformat(),
        "people_affected_summary": "Four employees present; no clinical details recorded.",
        "people_accounted_for_status": "all_accounted_for",
        "management_contact": "Duty operations manager",
        "arrangement_details": "Company transport actually used; no external provider activation claimed.",
        "evidence_reference": "INCIDENT-LOG-001",
        "follow_up": "Confirm assembly location review.",
        "details": "Action completed and headcount confirmed by the duty supervisor.",
    }, headers=api_context["headers"])
    assert action.status_code == 201, action.text
    action_event = action.json()
    assert action_event["event_type"] == "emergency_action_recorded"
    assert action_event["recorded_by_user_id"] == api_context["user_id"]
    assert "all_accounted_for" in action_event["details"]
    assert "Company transport actually used" in action_event["details"]

    action_list = client.get(action_endpoint, headers=api_context["headers"])
    assert action_list.status_code == 200, action_list.text
    assert [item["id"] for item in action_list.json()] == [action_event["id"]]

    too_early = client.post(action_endpoint, json={
        "action_type": "other",
        "action_taken": "Chronology check.",
        "action_at": (now + timedelta(minutes=2)).isoformat(),
        "details": "Cannot precede the latest timeline event.",
    }, headers=api_context["headers"])
    assert too_early.status_code == 422

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == uuid.UUID(incident_id),
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.company_id == company_id,
            SafetyIncident.id == uuid.UUID(incident_id),
        ))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_emergency_evacuation_arrangement_status_exposes_expiry_and_review_currency(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"
    today = date.today()
    arrangement_ids = {}

    def create_arrangement(label):
        response = client.post(base, json={
            "arrangement_type": "ground_transport",
            "arrangement_name": f"Status test {label} {uuid.uuid4().hex[:6]}",
            "notes": "Test-only status record; no service availability is asserted.",
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        return response.json()["id"]

    arrangement_ids["unverified"] = create_arrangement("unverified")
    arrangement_ids["expired"] = create_arrangement("expired")
    arrangement_ids["review_due"] = create_arrangement("review-due")
    arrangement_ids["current"] = create_arrangement("current")

    def verify(arrangement_id, valid_until, review_due_date):
        response = client.post(f"{base}/{arrangement_id}/verify", json={
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "verification_evidence": "Test-only provider confirmation evidence.",
            "provider_name": "Test provider",
            "service_or_contract_reference": "TEST-STATUS-SERVICE",
            "provider_confirmed_by": "Test representative",
            "provider_confirmation_reference": f"TEST-{uuid.uuid4().hex[:10]}",
            "activation_instructions": "Test-only activation instructions.",
            "valid_until": valid_until.isoformat() if valid_until else None,
            "review_due_date": review_due_date.isoformat() if review_due_date else None,
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text

    verify(arrangement_ids["expired"], today - timedelta(days=1), today + timedelta(days=30))
    verify(arrangement_ids["review_due"], today + timedelta(days=30), today)
    verify(arrangement_ids["current"], today + timedelta(days=30), today + timedelta(days=15))

    status_response = client.get(f"{base}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    by_id = {item["id"]: item for item in status_response.json()}
    assert by_id[arrangement_ids["unverified"]]["verification_currency"] == "unverified"
    assert by_id[arrangement_ids["expired"]]["verification_currency"] == "expired"
    assert by_id[arrangement_ids["review_due"]]["verification_currency"] == "review_due"
    assert by_id[arrangement_ids["current"]]["verification_currency"] == "verified_not_past_recorded_dates"
    assert all(item["availability_confirmed"] is False for item in by_id.values())
    assert all(item["as_of_date"] == today.isoformat() for item in by_id.values())

    with SessionLocal() as db:
        arrangement_uuids = [uuid.UUID(value) for value in arrangement_ids.values()]
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(
            text(
                "DELETE FROM safety_emergency_evacuation_arrangement_verification_events "
                "WHERE company_id = :company_id AND arrangement_id = ANY(:arrangement_ids)"
            ),
            {"company_id": company_id, "arrangement_ids": arrangement_uuids},
        )
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyEmergencyEvacuationArrangement).where(
            SafetyEmergencyEvacuationArrangement.id.in_(arrangement_uuids),
            SafetyEmergencyEvacuationArrangement.company_id == company_id,
        ))
        db.commit()



def test_safety_emergency_response_procedure_reapproval_preserves_prior_approval_evidence(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    created = client.post(endpoint, json={
        "procedure_type": "fire",
        "procedure_name": f"Approval history {uuid.uuid4().hex[:8]}",
        "version_number": 1,
        "procedure_content": "Test-only procedure content; not operational guidance.",
        "effective_from": date.today().isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    procedure_id = created.json()["id"]

    first_approval = {
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "Original approval evidence retained for history.",
        "approval_reference": "TEST-APPROVAL-ORIGINAL",
    }
    approved = client.post(
        f"{endpoint}/{procedure_id}/approve",
        json=first_approval,
        headers=api_context["headers"],
    )
    assert approved.status_code == 200, approved.text

    review_required = client.post(
        f"{endpoint}/{procedure_id}/require-review",
        json={
            "review_required_at": datetime.now(timezone.utc).isoformat(),
            "reason": "A documented site change requires procedure reassessment.",
            "evidence": "Test-only review trigger evidence.",
            "reference": "TEST-REVIEW-TRIGGER",
        },
        headers=api_context["headers"],
    )
    assert review_required.status_code == 200, review_required.text
    assert review_required.json()["approval_evidence"] == first_approval["approval_evidence"]

    second_approval = {
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "New approval evidence following reassessment.",
        "approval_reference": "TEST-APPROVAL-REVISED",
        "effective_from": date.today().isoformat(),
        "review_due_date": (date.today() + timedelta(days=60)).isoformat(),
    }
    reapproved = client.post(
        f"{endpoint}/{procedure_id}/approve",
        json=second_approval,
        headers=api_context["headers"],
    )
    assert reapproved.status_code == 200, reapproved.text
    assert reapproved.json()["approval_status"] == "approved"
    assert reapproved.json()["approval_evidence"] == second_approval["approval_evidence"]
    assert reapproved.json()["approval_reference"] == second_approval["approval_reference"]

    history = client.get(
        f"{endpoint}/{procedure_id}/approval-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    events = history.json()
    assert len(events) == 2
    assert events[0]["details"]["approval_cycle"] == "initial"
    assert events[0]["details"]["approval_evidence"] == first_approval["approval_evidence"]
    assert events[0]["details"]["approval_reference"] == first_approval["approval_reference"]
    assert events[1]["details"]["approval_cycle"] == "reapproval"
    assert events[1]["details"]["approval_evidence"] == second_approval["approval_evidence"]
    assert events[1]["details"]["approval_reference"] == second_approval["approval_reference"]
    assert events[1]["details"]["previous_approval"]["approval_evidence"] == first_approval["approval_evidence"]
    assert events[1]["details"]["previous_approval"]["approval_reference"] == first_approval["approval_reference"]
    assert datetime.fromisoformat(events[1]["details"]["previous_approval"]["approved_at"]) == datetime.fromisoformat(first_approval["approved_at"])

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id == uuid.UUID(procedure_id),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()


def test_safety_emergency_response_procedure_lifecycle_history_covers_controlled_transitions(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    created = client.post(endpoint, json={
        "procedure_type": "fire",
        "procedure_name": f"Lifecycle history {uuid.uuid4().hex[:8]}",
        "version_number": 1,
        "procedure_content": "Test-only procedure content; not operational guidance.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    procedure_id = created.json()["id"]

    approved = client.post(f"{endpoint}/{procedure_id}/approve", json={
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "Initial test approval evidence.",
        "approval_reference": "TEST-LIFECYCLE-APPROVAL",
    }, headers=api_context["headers"])
    assert approved.status_code == 200, approved.text

    review = client.post(f"{endpoint}/{procedure_id}/require-review", json={
        "review_required_at": datetime.now(timezone.utc).isoformat(),
        "reason": "A documented change requires reassessment.",
        "evidence": "Test lifecycle review evidence.",
        "reference": "TEST-LIFECYCLE-REVIEW",
    }, headers=api_context["headers"])
    assert review.status_code == 200, review.text

    retired = client.post(f"{endpoint}/{procedure_id}/retire", json={
        "retired_at": datetime.now(timezone.utc).isoformat(),
        "reason": "The procedure version is no longer to be used.",
        "evidence": "Test lifecycle retirement evidence.",
        "reference": "TEST-LIFECYCLE-RETIREMENT",
    }, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text

    history = client.get(
        f"{endpoint}/{procedure_id}/lifecycle-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    events = history.json()
    assert [event["event_type"] for event in events] == [
        "safety.emergency_response_procedure.created",
        "safety.emergency_response_procedure.approved",
        "safety.emergency_response_procedure.review_required",
        "safety.emergency_response_procedure.retired",
    ]
    assert all(event["recorded_by_user_id"] == api_context["user_id"] for event in events)
    assert events[1]["details"]["approval_reference"] == "TEST-LIFECYCLE-APPROVAL"
    assert events[2]["details"]["reference"] == "TEST-LIFECYCLE-REVIEW"
    assert events[3]["details"]["reference"] == "TEST-LIFECYCLE-RETIREMENT"

    missing = client.get(
        f"{endpoint}/{uuid.uuid4()}/lifecycle-history",
        headers=api_context["headers"],
    )
    assert missing.status_code == 404

    with SessionLocal() as db:
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id == uuid.UUID(procedure_id),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()



def test_safety_emergency_response_procedure_approved_content_is_immutable(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    created = client.post(endpoint, json={
        "procedure_type": "fire",
        "procedure_name": f"Immutable procedure {uuid.uuid4().hex[:8]}",
        "version_number": 1,
        "scope_or_location": "Camp test area",
        "procedure_content": "Draft content may be corrected before approval.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    procedure_id = created.json()["id"]

    with SessionLocal() as db:
        db.execute(text("""
            UPDATE safety_emergency_response_procedures
            SET procedure_content = :content, scope_or_location = :scope
            WHERE id = :id AND company_id = :company_id
        """), {
            "content": "Corrected draft content before approval.",
            "scope": "Updated camp test area",
            "id": procedure_id,
            "company_id": company_id,
        })
        db.commit()

    approved = client.post(f"{endpoint}/{procedure_id}/approve", json={
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "Independent review of the controlled test procedure.",
        "approval_reference": "TEST-IMMUTABILITY-APPROVAL",
    }, headers=api_context["headers"])
    assert approved.status_code == 200, approved.text

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("""
                UPDATE safety_emergency_response_procedures
                SET procedure_name = 'Tampered name',
                    version_number = 2,
                    scope_or_location = 'Tampered scope',
                    procedure_content = 'Tampered approved content'
                WHERE id = :id AND company_id = :company_id
            """), {"id": procedure_id, "company_id": company_id})
        db.rollback()
        persisted = db.execute(text("""
            SELECT procedure_name, version_number, scope_or_location, procedure_content
            FROM safety_emergency_response_procedures
            WHERE id = :id AND company_id = :company_id
        """), {"id": procedure_id, "company_id": company_id}).one()
        assert persisted.procedure_name == created.json()["procedure_name"]
        assert persisted.version_number == 1
        assert persisted.scope_or_location == "Updated camp test area"
        assert persisted.procedure_content == "Corrected draft content before approval."

    review = client.post(f"{endpoint}/{procedure_id}/require-review", json={
        "review_required_at": datetime.now(timezone.utc).isoformat(),
        "reason": "A documented change requires reassessment.",
        "evidence": "Test evidence for controlled reapproval.",
        "reference": "TEST-IMMUTABILITY-REVIEW",
    }, headers=api_context["headers"])
    assert review.status_code == 200, review.text

    reapproved = client.post(f"{endpoint}/{procedure_id}/approve", json={
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approval_evidence": "New independent review evidence.",
        "approval_reference": "TEST-IMMUTABILITY-REAPPROVAL",
        "effective_from": date.today().isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert reapproved.status_code == 200, reapproved.text

    with SessionLocal() as db:
        persisted = db.get(SafetyEmergencyResponseProcedure, uuid.UUID(procedure_id))
        assert persisted.approval_status == "approved"
        assert persisted.approval_reference == "TEST-IMMUTABILITY-REAPPROVAL"
        assert persisted.procedure_content == "Corrected draft content before approval."
        db.execute(delete(SafetyEmergencyResponseProcedure).where(
            SafetyEmergencyResponseProcedure.id == uuid.UUID(procedure_id),
            SafetyEmergencyResponseProcedure.company_id == uuid.UUID(company_id),
        ))
        db.commit()


def test_safety_emergency_response_procedure_supersession_links_approved_versions_and_is_append_only(api_context):
    company_id = api_context["company"]["id"]
    endpoint = f"/api/v1/companies/{company_id}/safety/emergency-response-procedures"
    series_name = f"Supersession {uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc)

    def create_version(version_number):
        response = client.post(endpoint, json={
            "procedure_type": "fire",
            "procedure_name": series_name,
            "version_number": version_number,
            "procedure_content": f"Test-only procedure version {version_number}; not operational guidance.",
            "effective_from": (now.date() - timedelta(days=1)).isoformat(),
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        return response.json()["id"]

    old_id = create_version(1)
    replacement_id = create_version(2)
    old_approval = client.post(f"{endpoint}/{old_id}/approve", json={
        "approved_at": (now - timedelta(minutes=3)).isoformat(),
        "approval_evidence": "Recorded approval evidence for the prior test version.",
        "approval_reference": "TEST-SUPERSESSION-OLD",
    }, headers=api_context["headers"])
    assert old_approval.status_code == 200, old_approval.text
    replacement_approval = client.post(f"{endpoint}/{replacement_id}/approve", json={
        "approved_at": (now - timedelta(minutes=2)).isoformat(),
        "approval_evidence": "Independent approval evidence for the replacement test version.",
        "approval_reference": "TEST-SUPERSESSION-NEW",
    }, headers=api_context["headers"])
    assert replacement_approval.status_code == 200, replacement_approval.text

    payload = {
        "replacement_procedure_id": replacement_id,
        "superseded_at": now.isoformat(),
        "reason": "A separately reviewed higher procedure version replaces the prior version.",
        "evidence": "Test-only documented version replacement evidence.",
        "reference": "TEST-SUPERSESSION-001",
    }
    response = client.post(f"{endpoint}/{old_id}/supersede", json=payload, headers=api_context["headers"])
    assert response.status_code == 201, response.text
    assert response.json()["superseded_procedure_id"] == old_id
    assert response.json()["replacement_procedure_id"] == replacement_id
    assert response.json()["superseded_by_user_id"] == api_context["user_id"]

    old_record = client.get(endpoint, headers=api_context["headers"])
    assert old_record.status_code == 200, old_record.text
    by_id = {item["id"]: item for item in old_record.json()}
    assert by_id[old_id]["approval_status"] == "retired"
    assert by_id[replacement_id]["approval_status"] == "approved"

    old_history = client.get(f"{endpoint}/{old_id}/supersession-history", headers=api_context["headers"])
    new_history = client.get(f"{endpoint}/{replacement_id}/supersession-history", headers=api_context["headers"])
    assert old_history.status_code == 200, old_history.text
    assert new_history.status_code == 200, new_history.text
    assert len(old_history.json()) == len(new_history.json()) == 1
    assert old_history.json()[0]["id"] == new_history.json()[0]["id"]
    assert old_history.json()[0]["reference"] == payload["reference"]

    lifecycle = client.get(f"{endpoint}/{old_id}/lifecycle-history", headers=api_context["headers"])
    assert lifecycle.status_code == 200, lifecycle.text
    assert lifecycle.json()[-1]["event_type"] == "safety.emergency_response_procedure.superseded"
    assert lifecycle.json()[-1]["details"]["replacement_procedure_id"] == replacement_id

    duplicate = client.post(f"{endpoint}/{old_id}/supersede", json=payload, headers=api_context["headers"])
    assert duplicate.status_code == 409

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("""
                UPDATE safety_emergency_response_procedure_supersessions
                SET reason = 'rewritten'
                WHERE superseded_procedure_id = :old_id
            """), {"old_id": old_id})
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text("""
                DELETE FROM safety_emergency_response_procedure_supersessions
                WHERE superseded_procedure_id = :old_id
            """), {"old_id": old_id})
        db.rollback()
        db.execute(text("ALTER TABLE safety_emergency_response_procedure_supersessions DISABLE TRIGGER USER"))
        db.execute(text("""
            DELETE FROM safety_emergency_response_procedure_supersessions
            WHERE company_id = :company_id
              AND superseded_procedure_id IN (:old_id, :replacement_id)
        """), {"company_id": company_id, "old_id": old_id, "replacement_id": replacement_id})
        db.execute(text("ALTER TABLE safety_emergency_response_procedure_supersessions ENABLE TRIGGER USER"))
        db.execute(text("""
            DELETE FROM safety_emergency_response_procedures
            WHERE company_id = :company_id AND id IN (:old_id, :replacement_id)
        """), {"company_id": company_id, "old_id": old_id, "replacement_id": replacement_id})
        db.commit()


def test_safety_emergency_landing_zone_can_be_marked_review_required_with_audited_evidence(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    created = client.post(base, json={
        "location_name": f"Review-required landing zone {uuid.uuid4().hex[:8]}",
        "notes": "Test-only record. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    landing_zone_id = created.json()["id"]

    review_url = f"{base}/{landing_zone_id}/require-review"
    payload = {
        "review_required_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Recorded site conditions require a fresh landing-zone assessment.",
        "evidence": "Test-only evidence of changed access and obstruction conditions.",
        "reference": "TEST-LZ-REVIEW-001",
    }
    unverified = client.post(review_url, json=payload, headers=api_context["headers"])
    assert unverified.status_code == 409, unverified.text

    verified = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
        "verification_evidence": "Test-only prior operator suitability verification.",
        "operator_confirmed_by": "Test operator representative",
        "operator_confirmation_reference": "TEST-LZ-PRIOR-VERIFY-001",
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text

    naive = client.post(review_url, json={
        **payload,
        "review_required_at": datetime.now().replace(tzinfo=None).isoformat(),
    }, headers=api_context["headers"])
    assert naive.status_code == 422

    marked = client.post(review_url, json=payload, headers=api_context["headers"])
    assert marked.status_code == 200, marked.text
    assert marked.json()["verification_status"] == "review_required"
    assert marked.json()["verification_evidence"] == "Test-only prior operator suitability verification."
    assert marked.json()["operator_confirmation_reference"] == "TEST-LZ-PRIOR-VERIFY-001"

    status_response = client.get(f"{base}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    item = next(row for row in status_response.json() if row["id"] == landing_zone_id)
    assert item["verification_currency"] == "review_required"
    assert item["operator_suitability_confirmation_recorded"] is False
    assert item["availability_confirmed"] is False

    duplicate = client.post(review_url, json={
        **payload,
        "reference": "TEST-LZ-REVIEW-002",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409

    history = client.get(f"{base}/{landing_zone_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 1
    assert history.json()[0]["operator_confirmation_reference"] == "TEST-LZ-PRIOR-VERIFY-001"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE landing_zone_id = :id"), {"id": uuid.UUID(landing_zone_id)})
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zones WHERE id = :id"), {"id": uuid.UUID(landing_zone_id)})
        db.commit()


def test_safety_emergency_landing_zone_lifecycle_history_combines_verification_and_audit_events(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    created = client.post(base, json={
        "location_name": f"Lifecycle history test {uuid.uuid4().hex[:8]}",
        "notes": "Test-only record. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    landing_zone_id = created.json()["id"]

    verified_at = datetime.now(timezone.utc) - timedelta(days=3)
    verified = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": verified_at.isoformat(),
        "verification_evidence": "First recorded test verification.",
        "operator_confirmed_by": "Test operator representative",
        "operator_confirmation_reference": "TEST-LZ-LIFECYCLE-VERIFY-001",
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text

    review_at = datetime.now(timezone.utc) - timedelta(days=2)
    reviewed = client.post(f"{base}/{landing_zone_id}/require-review", json={
        "review_required_at": review_at.isoformat(),
        "reason": "Test lifecycle review transition.",
        "evidence": "Test-only changed-condition evidence.",
        "reference": "TEST-LZ-LIFECYCLE-REVIEW-001",
    }, headers=api_context["headers"])
    assert reviewed.status_code == 200, reviewed.text

    retired_at = datetime.now(timezone.utc) - timedelta(days=1)
    retired = client.post(f"{base}/{landing_zone_id}/retire", json={
        "retired_at": retired_at.isoformat(),
        "reason": "Test lifecycle retirement transition.",
        "evidence": "Test-only retirement evidence.",
        "reference": "TEST-LZ-LIFECYCLE-RETIRE-001",
    }, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text

    history_response = client.get(
        f"{base}/{landing_zone_id}/lifecycle-history",
        headers=api_context["headers"],
    )
    assert history_response.status_code == 200, history_response.text
    history = history_response.json()
    assert [event["event_type"] for event in history] == [
        "created", "verified", "review_required", "retired",
    ]
    assert all(event["actor_user_id"] for event in history)
    assert history[1]["details"]["operator_confirmation_reference"] == "TEST-LZ-LIFECYCLE-VERIFY-001"
    assert history[2]["details"]["reference"] == "TEST-LZ-LIFECYCLE-REVIEW-001"
    assert history[3]["details"]["reference"] == "TEST-LZ-LIFECYCLE-RETIRE-001"
    timestamps = [datetime.fromisoformat(event["occurred_at"]) for event in history]
    assert timestamps == sorted(timestamps)



def test_safety_emergency_landing_zone_retirement_requires_evidence_and_preserves_history(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    created = client.post(base, json={
        "location_name": f"Retirement test {uuid.uuid4().hex[:8]}",
        "notes": "Test-only record. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    landing_zone_id = created.json()["id"]
    retire_url = f"{base}/{landing_zone_id}/retire"
    payload = {
        "retired_at": datetime.now(timezone.utc).isoformat(),
        "reason": "The recorded location is no longer maintained for potential emergency use.",
        "evidence": "Test-only documented management decision and site review.",
        "reference": "TEST-LZ-RETIRE-001",
    }

    unverified = client.post(retire_url, json=payload, headers=api_context["headers"])
    assert unverified.status_code == 409, unverified.text

    verified = client.post(f"{base}/{landing_zone_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
        "verification_evidence": "Prior test-only operator suitability record.",
        "operator_confirmed_by": "Test operator representative",
        "operator_confirmation_reference": "TEST-LZ-RETIRE-VERIFY-001",
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text

    naive = client.post(retire_url, json={
        **payload,
        "retired_at": datetime.now().replace(tzinfo=None).isoformat(),
    }, headers=api_context["headers"])
    assert naive.status_code == 422

    retired = client.post(retire_url, json=payload, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text
    assert retired.json()["verification_status"] == "retired"
    assert retired.json()["verification_evidence"] == "Prior test-only operator suitability record."
    assert retired.json()["operator_confirmation_reference"] == "TEST-LZ-RETIRE-VERIFY-001"

    status_response = client.get(f"{base}/status", headers=api_context["headers"])
    assert status_response.status_code == 200, status_response.text
    item = next(row for row in status_response.json() if row["id"] == landing_zone_id)
    assert item["verification_currency"] == "retired"
    assert item["operator_suitability_confirmation_recorded"] is False
    assert item["availability_confirmed"] is False

    duplicate = client.post(retire_url, json={
        **payload,
        "reference": "TEST-LZ-RETIRE-002",
    }, headers=api_context["headers"])
    assert duplicate.status_code == 409

    history = client.get(f"{base}/{landing_zone_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 1
    assert history.json()[0]["operator_confirmation_reference"] == "TEST-LZ-RETIRE-VERIFY-001"

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE landing_zone_id = :id"), {"id": landing_zone_id})
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_landing_zones DISABLE TRIGGER USER"))
        db.execute(text("DELETE FROM safety_emergency_landing_zones WHERE id = :id"), {"id": landing_zone_id})
        db.execute(text("ALTER TABLE safety_emergency_landing_zones ENABLE TRIGGER USER"))
        db.commit()



def test_safety_emergency_landing_zone_retirement_is_terminal_and_review_required_can_be_reverified(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    verify_payload = {
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verification_evidence": "Test-only operator suitability evidence.",
        "operator_confirmed_by": "Test operator representative",
        "operator_confirmation_reference": "TEST-LZ-TERMINAL-VERIFY-001",
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }

    retired_create = client.post(base, json={
        "location_name": f"Terminal retirement test {uuid.uuid4().hex[:8]}",
        "notes": "Test-only record. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert retired_create.status_code == 201, retired_create.text
    retired_id = retired_create.json()["id"]
    retired_verify = client.post(
        f"{base}/{retired_id}/verify",
        json=verify_payload,
        headers=api_context["headers"],
    )
    assert retired_verify.status_code == 200, retired_verify.text
    retired_response = client.post(
        f"{base}/{retired_id}/retire",
        json={
            "retired_at": datetime.now(timezone.utc).isoformat(),
            "reason": "Test-only terminal retirement.",
            "evidence": "Test-only management retirement evidence.",
            "reference": "TEST-LZ-TERMINAL-RETIRE-001",
        },
        headers=api_context["headers"],
    )
    assert retired_response.status_code == 200, retired_response.text
    assert retired_response.json()["verification_status"] == "retired"

    attempted_reverification = client.post(
        f"{base}/{retired_id}/verify",
        json={
            **verify_payload,
            "operator_confirmation_reference": "TEST-LZ-TERMINAL-VERIFY-002",
        },
        headers=api_context["headers"],
    )
    assert attempted_reverification.status_code == 409, attempted_reverification.text
    current = client.get(base, headers=api_context["headers"])
    assert current.status_code == 200, current.text
    retired_record = next(item for item in current.json() if item["id"] == retired_id)
    assert retired_record["verification_status"] == "retired"
    assert retired_record["operator_confirmation_reference"] == "TEST-LZ-TERMINAL-VERIFY-001"

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("""
                    UPDATE safety_emergency_landing_zones
                    SET verification_status = 'review_required'
                    WHERE id = :landing_zone_id AND company_id = :company_id
                """),
                {"landing_zone_id": uuid.UUID(retired_id), "company_id": company_id},
            )
            db.flush()
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(
                text("""
                    UPDATE safety_emergency_landing_zones
                    SET location_name = 'Illegally amended retired landing zone'
                    WHERE id = :landing_zone_id AND company_id = :company_id
                """),
                {"landing_zone_id": uuid.UUID(retired_id), "company_id": company_id},
            )
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(
                text("""
                    DELETE FROM safety_emergency_landing_zones
                    WHERE id = :landing_zone_id AND company_id = :company_id
                """),
                {"landing_zone_id": uuid.UUID(retired_id), "company_id": company_id},
            )
        db.rollback()
        persisted = db.execute(
            text("""
                SELECT location_name, verification_status, operator_confirmation_reference
                FROM safety_emergency_landing_zones
                WHERE id = :landing_zone_id AND company_id = :company_id
            """),
            {"landing_zone_id": uuid.UUID(retired_id), "company_id": company_id},
        ).one()
        assert persisted.location_name == retired_record["location_name"]
        assert persisted.verification_status == "retired"
        assert persisted.operator_confirmation_reference == "TEST-LZ-TERMINAL-VERIFY-001"

    review_create = client.post(base, json={
        "location_name": f"Review reverification test {uuid.uuid4().hex[:8]}",
        "notes": "Test-only record. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert review_create.status_code == 201, review_create.text
    review_id = review_create.json()["id"]
    initial_verification = client.post(
        f"{base}/{review_id}/verify",
        json=verify_payload,
        headers=api_context["headers"],
    )
    assert initial_verification.status_code == 200, initial_verification.text
    review_required = client.post(
        f"{base}/{review_id}/require-review",
        json={
            "review_required_at": datetime.now(timezone.utc).isoformat(),
            "reason": "Test-only changed-condition review.",
            "evidence": "Test-only evidence requiring reassessment.",
            "reference": "TEST-LZ-TERMINAL-REVIEW-001",
        },
        headers=api_context["headers"],
    )
    assert review_required.status_code == 200, review_required.text
    reverification = client.post(
        f"{base}/{review_id}/verify",
        json={
            **verify_payload,
            "verified_at": (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat(),
            "operator_confirmation_reference": "TEST-LZ-TERMINAL-VERIFY-003",
        },
        headers=api_context["headers"],
    )
    assert reverification.status_code == 200, reverification.text
    assert reverification.json()["verification_status"] == "verified"
    assert reverification.json()["operator_confirmation_reference"] == "TEST-LZ-TERMINAL-VERIFY-003"

    history = client.get(f"{base}/{review_id}/verification-history", headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert len(history.json()) == 2

    with SessionLocal() as db:
        ids = [uuid.UUID(retired_id), uuid.UUID(review_id)]
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE company_id = :company_id AND landing_zone_id = ANY(:ids)"),
            {"company_id": company_id, "ids": ids},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        # Retired records are retained in normal operation; bypass the trigger
        # only to remove isolated fixtures created by this test.
        db.execute(text("ALTER TABLE safety_emergency_landing_zones DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zones WHERE company_id = :company_id AND id = ANY(:ids)"),
            {"company_id": company_id, "ids": ids},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zones ENABLE TRIGGER USER"))
        db.commit()


def test_safety_emergency_landing_zone_verification_history_preserves_each_check_and_is_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-landing-zones"
    created = client.post(base, json={
        "location_name": f"Verification history test {uuid.uuid4().hex[:8]}",
        "notes": "Test record only. No operational availability is implied.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    landing_zone_id = created.json()["id"]

    first_at = datetime.now(timezone.utc) - timedelta(days=30)
    second_at = datetime.now(timezone.utc) - timedelta(days=1)
    first_payload = {
        "verified_at": first_at.isoformat(),
        "verification_evidence": "First test inspection evidence, retained as an immutable snapshot.",
        "operator_confirmed_by": "First test operator representative",
        "operator_confirmation_reference": "TEST-LZ-HISTORY-001",
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }
    second_payload = {
        "verified_at": second_at.isoformat(),
        "verification_evidence": "Second test inspection evidence, superseding current verification only.",
        "operator_confirmed_by": "Second test operator representative",
        "operator_confirmation_reference": "TEST-LZ-HISTORY-002",
        "review_due_date": (date.today() + timedelta(days=90)).isoformat(),
    }

    first = client.post(f"{base}/{landing_zone_id}/verify", json=first_payload, headers=api_context["headers"])
    assert first.status_code == 200, first.text
    second = client.post(f"{base}/{landing_zone_id}/verify", json=second_payload, headers=api_context["headers"])
    assert second.status_code == 200, second.text
    assert second.json()["verification_evidence"] == second_payload["verification_evidence"]
    assert second.json()["operator_confirmed_by"] == second_payload["operator_confirmed_by"]
    assert second.json()["operator_confirmation_reference"] == second_payload["operator_confirmation_reference"]
    assert second.json()["verified_by_user_id"] == api_context["user_id"]

    history_response = client.get(
        f"{base}/{landing_zone_id}/verification-history",
        headers=api_context["headers"],
    )
    assert history_response.status_code == 200, history_response.text
    history = history_response.json()
    assert len(history) == 2
    assert [item["verification_evidence"] for item in history] == [
        first_payload["verification_evidence"], second_payload["verification_evidence"],
    ]
    assert [item["operator_confirmed_by"] for item in history] == [
        first_payload["operator_confirmed_by"], second_payload["operator_confirmed_by"],
    ]
    assert [item["operator_confirmation_reference"] for item in history] == [
        first_payload["operator_confirmation_reference"], second_payload["operator_confirmation_reference"],
    ]
    assert [item["recorded_by_user_id"] for item in history] == [
        api_context["user_id"], api_context["user_id"],
    ]
    assert [datetime.fromisoformat(item["verified_at"].replace("Z", "+00:00")) for item in history] == [first_at, second_at]
    event_id = history[0]["id"]

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_emergency_landing_zone_verification_events SET verification_evidence = 'rewritten' WHERE id = :id"),
                {"id": uuid.UUID(event_id)},
            )
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(
                text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE id = :id"),
                {"id": uuid.UUID(event_id)},
            )
        db.rollback()
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zone_verification_events WHERE landing_zone_id = :id"),
            {"id": uuid.UUID(landing_zone_id)},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zone_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_landing_zones DISABLE TRIGGER USER"))
        db.execute(
            text("DELETE FROM safety_emergency_landing_zones WHERE id = :id"),
            {"id": uuid.UUID(landing_zone_id)},
        )
        db.execute(text("ALTER TABLE safety_emergency_landing_zones ENABLE TRIGGER USER"))
        db.commit()


def test_safety_emergency_evacuation_arrangement_lifecycle_history_combines_verification_and_audit_events(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"
    created = client.post(base, json={
        "arrangement_type": "marine_transport",
        "arrangement_name": f"Lifecycle history test {uuid.uuid4().hex[:8]}",
        "activation_instructions": "Test-only activation instructions.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    arrangement_id = uuid.UUID(created.json()["id"])

    verified_at = datetime.now(timezone.utc) - timedelta(days=3)
    verified = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": verified_at.isoformat(),
        "verification_evidence": "First recorded provider confirmation.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-LIFECYCLE-SERVICE-001",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-ARR-LIFECYCLE-VERIFY-001",
        "activation_instructions": "Call the test provider contact.",
        "valid_until": (date.today() + timedelta(days=60)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert verified.status_code == 200, verified.text

    review_at = datetime.now(timezone.utc) - timedelta(days=2)
    reviewed = client.post(f"{base}/{arrangement_id}/review-required", json={
        "event_at": review_at.isoformat(),
        "reason": "Test lifecycle review transition.",
        "evidence": "Test-only changed-condition evidence.",
        "reference": "TEST-ARR-LIFECYCLE-REVIEW-001",
    }, headers=api_context["headers"])
    assert reviewed.status_code == 200, reviewed.text

    reverified = client.post(f"{base}/{arrangement_id}/verify", json={
        "verified_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        "verification_evidence": "Fresh provider confirmation after review.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-LIFECYCLE-SERVICE-002",
        "provider_confirmed_by": "Second test provider representative",
        "provider_confirmation_reference": "TEST-ARR-LIFECYCLE-VERIFY-002",
        "activation_instructions": "Use the updated test provider contact.",
        "valid_until": (date.today() + timedelta(days=90)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=45)).isoformat(),
    }, headers=api_context["headers"])
    assert reverified.status_code == 200, reverified.text

    retired = client.post(f"{base}/{arrangement_id}/retire", json={
        "retired_at": datetime.now(timezone.utc).isoformat(),
        "reason": "Test lifecycle retirement transition.",
        "evidence": "Test-only retirement evidence.",
        "reference": "TEST-ARR-LIFECYCLE-RETIRE-001",
    }, headers=api_context["headers"])
    assert retired.status_code == 200, retired.text

    history_response = client.get(
        f"{base}/{arrangement_id}/lifecycle-history",
        headers=api_context["headers"],
    )
    assert history_response.status_code == 200, history_response.text
    history = history_response.json()
    assert [event["event_type"] for event in history] == [
        "created", "verified", "review_required", "verified", "retired",
    ]
    assert all(event["actor_user_id"] for event in history)
    assert history[1]["details"]["provider_confirmation_reference"] == "TEST-ARR-LIFECYCLE-VERIFY-001"
    assert history[2]["details"]["reference"] == "TEST-ARR-LIFECYCLE-REVIEW-001"
    assert history[3]["details"]["provider_confirmation_reference"] == "TEST-ARR-LIFECYCLE-VERIFY-002"
    assert history[4]["details"]["reference"] == "TEST-ARR-LIFECYCLE-RETIRE-001"
    timestamps = [datetime.fromisoformat(event["occurred_at"].replace("Z", "+00:00")) for event in history]
    assert timestamps == sorted(timestamps)

    missing = client.get(
        f"{base}/{uuid.uuid4()}/lifecycle-history",
        headers=api_context["headers"],
    )
    assert missing.status_code == 404

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangement_verification_events "
            "WHERE company_id = :company_id AND arrangement_id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements DISABLE TRIGGER USER"))
        db.execute(text(
            "DELETE FROM safety_emergency_evacuation_arrangements "
            "WHERE company_id = :company_id AND id = :arrangement_id"
        ), {"company_id": company_id, "arrangement_id": arrangement_id})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements ENABLE TRIGGER USER"))
        db.commit()


def test_safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    base = f"/api/v1/companies/{company_id}/safety/emergency-evacuation-arrangements"
    created_ids = []
    now = datetime.now(timezone.utc)

    def create_arrangement(name):
        response = client.post(base, json={
            "arrangement_type": "marine_transport",
            "arrangement_name": name,
            "activation_instructions": "Test-only activation instructions.",
        }, headers=api_context["headers"])
        assert response.status_code == 201, response.text
        arrangement_id = response.json()["id"]
        created_ids.append(uuid.UUID(arrangement_id))
        return arrangement_id

    old_id = create_arrangement(f"Prior arrangement {uuid.uuid4().hex[:8]}")
    replacement_id = create_arrangement(f"Replacement arrangement {uuid.uuid4().hex[:8]}")
    unverified_attempt = client.post(f"{base}/{old_id}/supersede", json={
        "replacement_arrangement_id": replacement_id,
        "superseded_at": now.isoformat(),
        "reason": "Replacement reason.",
        "evidence": "Replacement evidence.",
        "reference": "TEST-ARR-SUPERSESSION-INVALID",
    }, headers=api_context["headers"])
    assert unverified_attempt.status_code == 409

    for arrangement_id, suffix, verified_at in (
        (old_id, "OLD", now - timedelta(minutes=3)),
        (replacement_id, "NEW", now - timedelta(minutes=2)),
    ):
        verified = client.post(f"{base}/{arrangement_id}/verify", json={
            "verified_at": verified_at.isoformat(),
            "verification_evidence": f"Test provider verification evidence {suffix}.",
            "provider_name": "Test marine provider",
            "service_or_contract_reference": f"TEST-ARR-SERVICE-{suffix}",
            "provider_confirmed_by": "Test provider representative",
            "provider_confirmation_reference": f"TEST-ARR-CONFIRM-{suffix}",
            "activation_instructions": "Call the test provider contact.",
            "valid_until": (date.today() + timedelta(days=60)).isoformat(),
            "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
        }, headers=api_context["headers"])
        assert verified.status_code == 200, verified.text

    payload = {
        "replacement_arrangement_id": replacement_id,
        "superseded_at": now.isoformat(),
        "reason": "A separately verified arrangement replaces the prior arrangement.",
        "evidence": "Test-only documented replacement evidence.",
        "reference": "TEST-ARR-SUPERSESSION-001",
    }
    response = client.post(f"{base}/{old_id}/supersede", json=payload, headers=api_context["headers"])
    assert response.status_code == 201, response.text
    link = response.json()
    assert link["superseded_arrangement_id"] == old_id
    assert link["replacement_arrangement_id"] == replacement_id
    assert link["superseded_by_user_id"] == api_context["user_id"]

    listed = client.get(base, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    by_id = {item["id"]: item for item in listed.json()}
    assert by_id[old_id]["verification_status"] == "retired"
    assert by_id[replacement_id]["verification_status"] == "verified"

    for arrangement_id in (old_id, replacement_id):
        history = client.get(f"{base}/{arrangement_id}/supersession-history", headers=api_context["headers"])
        assert history.status_code == 200, history.text
        assert len(history.json()) == 1
        assert history.json()[0]["id"] == link["id"]
        assert history.json()[0]["reference"] == payload["reference"]

    lifecycle = client.get(f"{base}/{old_id}/lifecycle-history", headers=api_context["headers"])
    assert lifecycle.status_code == 200, lifecycle.text
    assert lifecycle.json()[-1]["event_type"] == "superseded"
    assert lifecycle.json()[-1]["details"]["replacement_arrangement_id"] == replacement_id

    third_id = create_arrangement(f"Third arrangement {uuid.uuid4().hex[:8]}")
    third_verified = client.post(f"{base}/{third_id}/verify", json={
        "verified_at": (now + timedelta(minutes=1)).isoformat(),
        "verification_evidence": "Test provider verification evidence THIRD.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-ARR-SERVICE-THIRD",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-ARR-CONFIRM-THIRD",
        "activation_instructions": "Call the test provider contact.",
        "valid_until": (date.today() + timedelta(days=60)).isoformat(),
        "review_due_date": (date.today() + timedelta(days=30)).isoformat(),
    }, headers=api_context["headers"])
    assert third_verified.status_code == 200, third_verified.text

    refreshed_list = client.get(base, headers=api_context["headers"])
    assert refreshed_list.status_code == 200, refreshed_list.text
    by_id = {item["id"]: item for item in refreshed_list.json()}

    second_payload = {
        "replacement_arrangement_id": third_id,
        "superseded_at": (now + timedelta(minutes=2)).isoformat(),
        "reason": "The verified replacement is itself replaced by a later verified arrangement.",
        "evidence": "Test-only second replacement evidence.",
        "reference": "TEST-ARR-SUPERSESSION-002",
    }
    second_link = client.post(
        f"{base}/{replacement_id}/supersede",
        json=second_payload,
        headers=api_context["headers"],
    )
    assert second_link.status_code == 201, second_link.text

    for start_id in (old_id, replacement_id, third_id):
        lineage = client.get(
            f"{base}/{start_id}/supersession-lineage",
            headers=api_context["headers"],
        )
        assert lineage.status_code == 200, lineage.text
        assert [item["id"] for item in lineage.json()] == [link["id"], second_link.json()["id"]]
        assert [item["superseded_arrangement_id"] for item in lineage.json()] == [old_id, replacement_id]

    for start_id in (old_id, replacement_id, third_id):
        status_response = client.get(
            f"{base}/{start_id}/supersession-status",
            params={"as_of": date.today().isoformat()},
            headers=api_context["headers"],
        )
        assert status_response.status_code == 200, status_response.text
        status_data = status_response.json()
        assert status_data["arrangement_id"] == start_id
        assert status_data["terminal_arrangement_id"] == third_id
        assert status_data["terminal_arrangement_name"] == by_id[third_id]["arrangement_name"]
        assert status_data["terminal_verification_status"] == "verified"
        assert status_data["terminal_currency_status"] == "current"
        assert status_data["evaluated_on"] == date.today().isoformat()
        assert status_data["terminal_verified_at"] == third_verified.json()["verified_at"]
        assert [item["id"] for item in status_data["lineage"]] == [
            link["id"], second_link.json()["id"]
        ]
        assert status_data["is_terminal_arrangement"] is (start_id == third_id)

    chain_overview = client.get(
        f"{base}/supersession-chains",
        params={"as_of": date.today().isoformat()},
        headers=api_context["headers"],
    )
    assert chain_overview.status_code == 200, chain_overview.text
    chain_rows = [
        item for item in chain_overview.json()
        if item["root_arrangement_id"] == old_id
    ]
    assert len(chain_rows) == 1
    chain_summary = chain_rows[0]
    assert chain_summary["root_arrangement_name"] == by_id[old_id]["arrangement_name"]
    assert chain_summary["arrangement_type"] == "marine_transport"
    assert chain_summary["terminal_arrangement_id"] == third_id
    assert chain_summary["terminal_arrangement_name"] == by_id[third_id]["arrangement_name"]
    assert chain_summary["terminal_verification_status"] == "verified"
    assert chain_summary["terminal_currency_status"] == "current"
    assert chain_summary["evaluated_on"] == date.today().isoformat()
    assert chain_summary["arrangement_count"] == 3
    assert chain_summary["supersession_count"] == 2
    assert [item["id"] for item in chain_summary["lineage"]] == [
        link["id"], second_link.json()["id"]
    ]

    root_name_register = client.get(
        f"{base}/supersession-register",
        params={"root_arrangement_name": by_id[old_id]["arrangement_name"].swapcase(), "limit": 500},
        headers=api_context["headers"],
    )
    assert root_name_register.status_code == 200, root_name_register.text
    root_name_rows = root_name_register.json()
    assert {row["arrangement_id"] for row in root_name_rows} >= {old_id, replacement_id, third_id}
    assert all(row["root_arrangement_name"] == by_id[old_id]["arrangement_name"] for row in root_name_rows)
    assert root_name_register.headers["X-Total-Count"] == str(len(root_name_rows))

    root_name_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"root_arrangement_name": by_id[old_id]["arrangement_name"].swapcase(), "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert root_name_summary_response.status_code == 200, root_name_summary_response.text
    root_name_summary = root_name_summary_response.json()
    assert root_name_summary["arrangement_count"] == len(root_name_rows)
    assert root_name_summary["supersession_component_count"] == 1
    assert root_name_summary["linked_arrangement_count"] == len(root_name_rows)

    root_type_register = client.get(
        f"{base}/supersession-register",
        params={"root_arrangement_type": by_id[old_id]["arrangement_type"], "limit": 500},
        headers=api_context["headers"],
    )
    assert root_type_register.status_code == 200, root_type_register.text
    root_type_rows = root_type_register.json()
    assert {row["arrangement_id"] for row in root_type_rows} >= {old_id, replacement_id, third_id}
    assert all(row["root_arrangement_type"] == by_id[old_id]["arrangement_type"] for row in root_type_rows)

    root_type_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"root_arrangement_type": by_id[old_id]["arrangement_type"], "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert root_type_summary_response.status_code == 200, root_type_summary_response.text
    root_type_summary = root_type_summary_response.json()
    assert root_type_summary["arrangement_count"] == len(root_type_rows)
    assert root_type_summary["supersession_component_count"] == 1
    assert root_type_summary["linked_arrangement_count"] == len(root_type_rows)

    unmatched_root_type = client.get(
        f"{base}/supersession-register",
        params={"root_arrangement_type": "__no_such_arrangement_type__"},
        headers=api_context["headers"],
    )
    assert unmatched_root_type.status_code == 200, unmatched_root_type.text
    assert unmatched_root_type.json() == []
    assert unmatched_root_type.headers["X-Total-Count"] == "0"

    invalid_root_type_filter = client.get(
        f"{base}/supersession-register",
        params={"root_arrangement_type": ""},
        headers=api_context["headers"],
    )
    assert invalid_root_type_filter.status_code == 422

    terminal_type_register = client.get(
        f"{base}/supersession-register",
        params={"terminal_arrangement_type": "marine_transport", "limit": 500},
        headers=api_context["headers"],
    )
    assert terminal_type_register.status_code == 200, terminal_type_register.text
    terminal_type_rows = terminal_type_register.json()
    assert {row["arrangement_id"] for row in terminal_type_rows} >= {old_id, replacement_id, third_id}
    assert all(row["terminal_arrangement_type"] == "marine_transport" for row in terminal_type_rows)

    terminal_type_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"terminal_arrangement_type": "marine_transport", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert terminal_type_summary_response.status_code == 200, terminal_type_summary_response.text
    terminal_type_summary = terminal_type_summary_response.json()
    assert terminal_type_summary["arrangement_count"] == len(terminal_type_rows)
    assert terminal_type_summary["supersession_component_count"] == 1
    assert terminal_type_summary["linked_arrangement_count"] == len(terminal_type_rows)

    unmatched_terminal_type = client.get(
        f"{base}/supersession-register",
        params={"terminal_arrangement_type": "__no_such_arrangement_type__"},
        headers=api_context["headers"],
    )
    assert unmatched_terminal_type.status_code == 200, unmatched_terminal_type.text
    assert unmatched_terminal_type.json() == []
    assert unmatched_terminal_type.headers["X-Total-Count"] == "0"

    terminal_verification_register = client.get(
        f"{base}/supersession-register",
        params={"terminal_verification_status": "verified", "limit": 500},
        headers=api_context["headers"],
    )
    assert terminal_verification_register.status_code == 200, terminal_verification_register.text
    terminal_verification_rows = terminal_verification_register.json()
    assert {row["arrangement_id"] for row in terminal_verification_rows} >= {old_id, replacement_id, third_id}
    assert all(row["terminal_verification_status"] == "verified" for row in terminal_verification_rows)

    terminal_verification_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"terminal_verification_status": "verified", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert terminal_verification_summary_response.status_code == 200, terminal_verification_summary_response.text
    terminal_verification_summary = terminal_verification_summary_response.json()
    assert terminal_verification_summary["arrangement_count"] == len(terminal_verification_rows)
    assert terminal_verification_summary["supersession_component_count"] == 1
    assert terminal_verification_summary["linked_arrangement_count"] == len(terminal_verification_rows)
    assert terminal_verification_summary["terminal_verification_status_counts"]["verified"] == len(terminal_verification_rows)

    unmatched_terminal_verification = client.get(
        f"{base}/supersession-register",
        params={"terminal_verification_status": "unverified"},
        headers=api_context["headers"],
    )
    assert unmatched_terminal_verification.status_code == 200, unmatched_terminal_verification.text
    assert unmatched_terminal_verification.json() == []
    assert unmatched_terminal_verification.headers["X-Total-Count"] == "0"

    invalid_terminal_verification_filter = client.get(
        f"{base}/supersession-register",
        params={"terminal_verification_status": ""},
        headers=api_context["headers"],
    )
    assert invalid_terminal_verification_filter.status_code == 422

    root_verification_register = client.get(
        f"{base}/supersession-register",
        params={"root_verification_status": "retired", "limit": 500},
        headers=api_context["headers"],
    )
    assert root_verification_register.status_code == 200, root_verification_register.text
    root_verification_rows = root_verification_register.json()
    assert {row["arrangement_id"] for row in root_verification_rows} >= {old_id, replacement_id, third_id}
    assert all(row["root_verification_status"] == "retired" for row in root_verification_rows)

    root_verification_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"root_verification_status": "retired", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert root_verification_summary_response.status_code == 200, root_verification_summary_response.text
    root_verification_summary = root_verification_summary_response.json()
    assert root_verification_summary["arrangement_count"] == len(root_verification_rows)
    assert root_verification_summary["supersession_component_count"] == 1
    assert root_verification_summary["linked_arrangement_count"] == len(root_verification_rows)
    assert root_verification_summary["root_verification_status_counts"]["retired"] == len(root_verification_rows)

    unmatched_root_verification = client.get(
        f"{base}/supersession-register",
        params={"root_verification_status": "verified"},
        headers=api_context["headers"],
    )
    assert unmatched_root_verification.status_code == 200, unmatched_root_verification.text
    assert unmatched_root_verification.json() == []
    assert unmatched_root_verification.headers["X-Total-Count"] == "0"

    invalid_root_verification_filter = client.get(
        f"{base}/supersession-register",
        params={"root_verification_status": ""},
        headers=api_context["headers"],
    )
    assert invalid_root_verification_filter.status_code == 422

    root_currency_register = client.get(
        f"{base}/supersession-register",
        params={"root_currency_status": "retired", "as_of": now.date().isoformat(), "limit": 500},
        headers=api_context["headers"],
    )
    assert root_currency_register.status_code == 200, root_currency_register.text
    root_currency_rows = root_currency_register.json()
    assert {row["arrangement_id"] for row in root_currency_rows} >= {old_id, replacement_id, third_id}
    assert all(row["root_currency_status"] == "retired" for row in root_currency_rows)

    root_currency_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"root_currency_status": "retired", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert root_currency_summary_response.status_code == 200, root_currency_summary_response.text
    root_currency_summary = root_currency_summary_response.json()
    assert root_currency_summary["arrangement_count"] == len(root_currency_rows)
    assert root_currency_summary["supersession_component_count"] == 1
    assert root_currency_summary["linked_arrangement_count"] == len(root_currency_rows)
    assert root_currency_summary["root_currency_status_counts"]["retired"] == len(root_currency_rows)

    unmatched_root_currency = client.get(
        f"{base}/supersession-register",
        params={"root_currency_status": "current"},
        headers=api_context["headers"],
    )
    assert unmatched_root_currency.status_code == 200, unmatched_root_currency.text
    assert unmatched_root_currency.json() == []
    assert unmatched_root_currency.headers["X-Total-Count"] == "0"

    invalid_root_currency_filter = client.get(
        f"{base}/supersession-register",
        params={"root_currency_status": ""},
        headers=api_context["headers"],
    )
    assert invalid_root_currency_filter.status_code == 422

    invalid_terminal_type_filter = client.get(
        f"{base}/supersession-register",
        params={"terminal_arrangement_type": ""},
        headers=api_context["headers"],
    )
    assert invalid_terminal_type_filter.status_code == 422

    invalid_root_name_filter = client.get(
        f"{base}/supersession-register",
        params={"root_arrangement_name": ""},
        headers=api_context["headers"],
    )
    assert invalid_root_name_filter.status_code == 422

    expired_status = client.get(
        f"{base}/{old_id}/supersession-status",
        params={"as_of": (date.today() + timedelta(days=61)).isoformat()},
        headers=api_context["headers"],
    )
    assert expired_status.status_code == 200, expired_status.text
    assert expired_status.json()["terminal_currency_status"] == "expired"

    review_due_status = client.get(
        f"{base}/{old_id}/supersession-status",
        params={"as_of": (date.today() + timedelta(days=30)).isoformat()},
        headers=api_context["headers"],
    )
    assert review_due_status.status_code == 200, review_due_status.text
    assert review_due_status.json()["terminal_currency_status"] == "review_due"

    missing_status = client.get(
        f"{base}/{uuid.uuid4()}/supersession-status",
        headers=api_context["headers"],
    )
    assert missing_status.status_code == 404

    missing_lineage = client.get(
        f"{base}/{uuid.uuid4()}/supersession-lineage",
        headers=api_context["headers"],
    )
    assert missing_lineage.status_code == 404

    duplicate = client.post(f"{base}/{old_id}/supersede", json=payload, headers=api_context["headers"])
    assert duplicate.status_code == 409

    guard_prior_id = create_arrangement(f"Database guard prior {uuid.uuid4().hex[:8]}")
    unverified_replacement_id = create_arrangement(f"Database guard unverified replacement {uuid.uuid4().hex[:8]}")
    guard_verification = client.post(f"{base}/{guard_prior_id}/verify", json={
        "verified_at": (now + timedelta(minutes=3)).isoformat(),
        "verification_evidence": "Test evidence for database guard prior.",
        "provider_name": "Test marine provider",
        "service_or_contract_reference": "TEST-ARR-GUARD-PRIOR",
        "provider_confirmed_by": "Test provider representative",
        "provider_confirmation_reference": "TEST-ARR-GUARD-PRIOR-CONFIRM",
        "activation_instructions": "Call the test provider contact.",
    }, headers=api_context["headers"])
    assert guard_verification.status_code == 200, guard_verification.text
    fork_link = client.post(f"{base}/{guard_prior_id}/supersede", json={
        "replacement_arrangement_id": third_id,
        "superseded_at": (now + timedelta(minutes=5)).isoformat(),
        "reason": "Reconciliation fixture creates a second incoming chain root.",
        "evidence": "Test-only reconciliation evidence.",
        "reference": "TEST-ARR-RECONCILIATION-FORK",
    }, headers=api_context["headers"])
    assert fork_link.status_code == 201, fork_link.text

    reconciliation = client.get(f"{base}/supersession-reconciliation", headers=api_context["headers"])
    assert reconciliation.status_code == 200, reconciliation.text
    fork_report = next(
        item for item in reconciliation.json()
        if guard_prior_id in item["component_arrangement_ids"]
    )
    assert fork_report["integrity_status"] == "issues_found"
    assert fork_report["root_count"] == 2
    assert fork_report["terminal_count"] == 1
    assert "root_count_not_one" in fork_report["findings"]
    assert fork_report["arrangement_count"] == 4
    assert fork_report["supersession_count"] == 3

    record_reconciliation = client.get(
        f"{base}/{guard_prior_id}/supersession-reconciliation",
        headers=api_context["headers"],
    )
    assert record_reconciliation.status_code == 200, record_reconciliation.text
    record_report = record_reconciliation.json()
    assert record_report["arrangement_id"] == guard_prior_id
    assert record_report["arrangement_name"] == by_id.get(guard_prior_id, {}).get("arrangement_name", record_report["arrangement_name"])
    assert record_report["integrity_status"] == "issues_found"
    assert record_report["root_count"] == 2
    assert record_report["terminal_count"] == 1
    assert len(record_report["outgoing_links"]) == 1
    assert record_report["outgoing_links"][0]["id"] == fork_link.json()["id"]

    unlinked_reconciliation = client.get(
        f"{base}/{unverified_replacement_id}/supersession-reconciliation",
        headers=api_context["headers"],
    )
    assert unlinked_reconciliation.status_code == 200, unlinked_reconciliation.text
    assert unlinked_reconciliation.json()["integrity_status"] == "not_linked"
    assert unlinked_reconciliation.json()["incoming_links"] == []
    assert unlinked_reconciliation.json()["outgoing_links"] == []

    missing_reconciliation = client.get(
        f"{base}/{uuid.uuid4()}/supersession-reconciliation",
        headers=api_context["headers"],
    )
    assert missing_reconciliation.status_code == 404

    register_response = client.get(
        f"{base}/supersession-register",
        params={"as_of": now.date().isoformat(), "limit": 500},
        headers=api_context["headers"],
    )
    assert register_response.status_code == 200, register_response.text
    register_rows = register_response.json()
    register_by_id = {row["arrangement_id"]: row for row in register_rows}
    assert len(register_rows) == len(register_by_id)
    assert {old_id, replacement_id, third_id, guard_prior_id, unverified_replacement_id} <= set(register_by_id)
    assert register_response.headers["X-Total-Count"] == str(len(register_rows))
    assert register_by_id[guard_prior_id]["integrity_status"] == "issues_found"
    assert register_by_id[guard_prior_id]["root_count"] == 2
    assert register_by_id[guard_prior_id]["terminal_count"] == 1
    assert register_by_id[guard_prior_id]["terminal_arrangement_id"] == third_id
    assert register_by_id[guard_prior_id]["terminal_currency_status"] == "current"
    assert register_by_id[unverified_replacement_id]["integrity_status"] == "not_linked"
    assert register_by_id[unverified_replacement_id]["terminal_arrangement_id"] == unverified_replacement_id
    assert register_by_id[unverified_replacement_id]["terminal_currency_status"] == "unverified"

    paged_register = client.get(
        f"{base}/supersession-register",
        params={"as_of": now.date().isoformat(), "limit": 2, "offset": 1},
        headers=api_context["headers"],
    )
    assert paged_register.status_code == 200, paged_register.text
    assert len(paged_register.json()) == 2
    assert paged_register.headers["X-Total-Count"] == str(len(register_rows))
    assert paged_register.headers["X-Page-Limit"] == "2"
    assert paged_register.headers["X-Page-Offset"] == "1"

    unverified_register = client.get(
        f"{base}/supersession-register",
        params={"verification_status": "unverified", "limit": 500},
        headers=api_context["headers"],
    )
    assert unverified_register.status_code == 200, unverified_register.text
    assert unverified_register.headers["X-Total-Count"] == str(len(unverified_register.json()))
    assert unverified_replacement_id in {row["arrangement_id"] for row in unverified_register.json()}
    assert all(row["verification_status"] == "unverified" for row in unverified_register.json())

    issues_register = client.get(
        f"{base}/supersession-register",
        params={"integrity_status": "issues_found", "limit": 500},
        headers=api_context["headers"],
    )
    assert issues_register.status_code == 200, issues_register.text
    assert guard_prior_id in {row["arrangement_id"] for row in issues_register.json()}
    assert all(row["integrity_status"] == "issues_found" for row in issues_register.json())

    unlinked_register = client.get(
        f"{base}/supersession-register",
        params={"integrity_status": "not_linked", "verification_status": "unverified", "limit": 500},
        headers=api_context["headers"],
    )
    assert unlinked_register.status_code == 200, unlinked_register.text
    assert unverified_replacement_id in {row["arrangement_id"] for row in unlinked_register.json()}
    assert all(
        row["integrity_status"] == "not_linked" and row["verification_status"] == "unverified"
        for row in unlinked_register.json()
    )

    invalid_register_filter = client.get(
        f"{base}/supersession-register",
        params={"integrity_status": "broken"},
        headers=api_context["headers"],
    )
    assert invalid_register_filter.status_code == 422

    expired_register = client.get(
        f"{base}/supersession-register",
        params={
            "terminal_currency_status": "expired",
            "as_of": (date.today() + timedelta(days=61)).isoformat(),
            "limit": 500,
        },
        headers=api_context["headers"],
    )
    assert expired_register.status_code == 200, expired_register.text
    assert old_id in {row["arrangement_id"] for row in expired_register.json()}
    assert all(row["terminal_currency_status"] == "expired" for row in expired_register.json())

    review_due_register = client.get(
        f"{base}/supersession-register",
        params={
            "terminal_currency_status": "review_due",
            "as_of": (date.today() + timedelta(days=30)).isoformat(),
            "limit": 500,
        },
        headers=api_context["headers"],
    )
    assert review_due_register.status_code == 200, review_due_register.text
    assert old_id in {row["arrangement_id"] for row in review_due_register.json()}
    assert all(row["terminal_currency_status"] == "review_due" for row in review_due_register.json())

    current_register = client.get(
        f"{base}/supersession-register",
        params={
            "terminal_currency_status": "current",
            "as_of": now.date().isoformat(),
            "limit": 500,
        },
        headers=api_context["headers"],
    )
    assert current_register.status_code == 200, current_register.text
    assert old_id in {row["arrangement_id"] for row in current_register.json()}
    assert all(row["terminal_currency_status"] == "current" for row in current_register.json())

    type_register = client.get(
        f"{base}/supersession-register",
        params={"arrangement_type": "marine_transport", "limit": 500},
        headers=api_context["headers"],
    )
    assert type_register.status_code == 200, type_register.text
    assert old_id in {row["arrangement_id"] for row in type_register.json()}
    assert all(row["arrangement_type"] == "marine_transport" for row in type_register.json())

    type_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"arrangement_type": "marine_transport", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert type_summary_response.status_code == 200, type_summary_response.text
    type_summary = type_summary_response.json()
    assert type_summary["arrangement_count"] == int(type_register.headers["X-Total-Count"])
    assert type_summary["arrangement_count"] == len(type_register.json())
    assert type_summary["linked_arrangement_count"] == sum(
        bool(row["supersession_ids"]) for row in type_register.json()
    )
    assert sum(type_summary["integrity_status_counts"].values()) == len(type_register.json())
    expected_type_finding_count_counts = {}
    expected_type_finding_code_counts = {}
    for row in type_register.json():
        finding_codes = set(row["findings"])
        count = len(finding_codes)
        expected_type_finding_count_counts[str(count)] = expected_type_finding_count_counts.get(str(count), 0) + 1
        for finding_code in finding_codes:
            expected_type_finding_code_counts[finding_code] = expected_type_finding_code_counts.get(finding_code, 0) + 1
    assert type_summary["integrity_finding_count_counts"] == expected_type_finding_count_counts
    assert type_summary["integrity_finding_code_counts"] == expected_type_finding_code_counts
    expected_arrangement_currency_counts = {
        status: 0
        for status in ("unverified", "review_required", "retired", "expired", "review_due", "current", "undated")
    }
    for row in type_register.json():
        currency_status = row["arrangement_currency_status"]
        expected_arrangement_currency_counts[currency_status] = expected_arrangement_currency_counts.get(currency_status, 0) + 1
    assert type_summary["arrangement_currency_status_counts"] == expected_arrangement_currency_counts
    expected_arrangement_type_counts = {}
    for row in type_register.json():
        arrangement_type = row["arrangement_type"]
        expected_arrangement_type_counts[arrangement_type] = expected_arrangement_type_counts.get(arrangement_type, 0) + 1
    assert type_summary["arrangement_type_counts"] == expected_arrangement_type_counts
    expected_arrangement_component_arrangement_count_counts = {}
    expected_arrangement_component_supersession_count_counts = {}
    for row in type_register.json():
        arrangement_component_count = len(row["component_arrangement_ids"])
        supersession_component_count = len(row["supersession_ids"])
        expected_arrangement_component_arrangement_count_counts[str(arrangement_component_count)] = (
            expected_arrangement_component_arrangement_count_counts.get(str(arrangement_component_count), 0) + 1
        )
        expected_arrangement_component_supersession_count_counts[str(supersession_component_count)] = (
            expected_arrangement_component_supersession_count_counts.get(str(supersession_component_count), 0) + 1
        )
    assert type_summary["arrangement_component_arrangement_count_counts"] == expected_arrangement_component_arrangement_count_counts
    assert type_summary["arrangement_component_supersession_count_counts"] == expected_arrangement_component_supersession_count_counts
    expected_arrangement_component_root_count_counts = {}
    expected_arrangement_component_terminal_count_counts = {}
    for row in type_register.json():
        root_count = str(row["root_count"])
        terminal_count = str(row["terminal_count"])
        expected_arrangement_component_root_count_counts[root_count] = (
            expected_arrangement_component_root_count_counts.get(root_count, 0) + 1
        )
        expected_arrangement_component_terminal_count_counts[terminal_count] = (
            expected_arrangement_component_terminal_count_counts.get(terminal_count, 0) + 1
        )
    assert type_summary["arrangement_component_root_count_counts"] == expected_arrangement_component_root_count_counts
    assert type_summary["arrangement_component_terminal_count_counts"] == expected_arrangement_component_terminal_count_counts

    expected_arrangement_component_root_currency_status_counts = {}
    expected_arrangement_component_terminal_currency_status_counts = {}
    for row in type_register.json():
        root_currency_status = row["root_currency_status"]
        terminal_currency_status = row["terminal_currency_status"]
        if root_currency_status is not None:
            expected_arrangement_component_root_currency_status_counts[root_currency_status] = (
                expected_arrangement_component_root_currency_status_counts.get(root_currency_status, 0) + 1
            )
        if terminal_currency_status is not None:
            expected_arrangement_component_terminal_currency_status_counts[terminal_currency_status] = (
                expected_arrangement_component_terminal_currency_status_counts.get(terminal_currency_status, 0) + 1
            )
    assert type_summary["arrangement_component_root_currency_status_counts"] == expected_arrangement_component_root_currency_status_counts
    assert type_summary["arrangement_component_terminal_currency_status_counts"] == expected_arrangement_component_terminal_currency_status_counts

    expected_arrangement_component_root_verification_status_counts = {}
    expected_arrangement_component_terminal_verification_status_counts = {}
    for row in type_register.json():
        root_verification_status = row["root_verification_status"]
        terminal_verification_status = row["terminal_verification_status"]
        if root_verification_status is not None:
            expected_arrangement_component_root_verification_status_counts[root_verification_status] = (
                expected_arrangement_component_root_verification_status_counts.get(root_verification_status, 0) + 1
            )
        if terminal_verification_status is not None:
            expected_arrangement_component_terminal_verification_status_counts[terminal_verification_status] = (
                expected_arrangement_component_terminal_verification_status_counts.get(terminal_verification_status, 0) + 1
            )
    assert type_summary["arrangement_component_root_verification_status_counts"] == expected_arrangement_component_root_verification_status_counts
    assert type_summary["arrangement_component_terminal_verification_status_counts"] == expected_arrangement_component_terminal_verification_status_counts

    expected_arrangement_component_root_arrangement_type_counts = {}
    expected_arrangement_component_terminal_arrangement_type_counts = {}
    for row in type_register.json():
        root_arrangement_type = row["root_arrangement_type"]
        terminal_arrangement_type = row["terminal_arrangement_type"]
        if root_arrangement_type is not None:
            expected_arrangement_component_root_arrangement_type_counts[root_arrangement_type] = (
                expected_arrangement_component_root_arrangement_type_counts.get(root_arrangement_type, 0) + 1
            )
        if terminal_arrangement_type is not None:
            expected_arrangement_component_terminal_arrangement_type_counts[terminal_arrangement_type] = (
                expected_arrangement_component_terminal_arrangement_type_counts.get(terminal_arrangement_type, 0) + 1
            )
    assert type_summary["arrangement_component_root_arrangement_type_counts"] == expected_arrangement_component_root_arrangement_type_counts
    assert type_summary["arrangement_component_terminal_arrangement_type_counts"] == expected_arrangement_component_terminal_arrangement_type_counts

    expected_arrangement_component_integrity_status_counts = {}
    for row in type_register.json():
        integrity_status = row["integrity_status"]
        if integrity_status is not None:
            expected_arrangement_component_integrity_status_counts[integrity_status] = (
                expected_arrangement_component_integrity_status_counts.get(integrity_status, 0) + 1
            )
    assert type_summary["arrangement_component_integrity_status_counts"] == expected_arrangement_component_integrity_status_counts

    expected_arrangement_component_integrity_finding_count_counts = {}
    expected_arrangement_component_integrity_finding_code_counts = {}
    component_findings_by_arrangement_ids = {}
    for row in type_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        component_findings_by_arrangement_ids[component_key] = set(row["findings"])
    for row in type_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        finding_codes = component_findings_by_arrangement_ids[component_key]
        finding_count = str(len(finding_codes))
        expected_arrangement_component_integrity_finding_count_counts[finding_count] = (
            expected_arrangement_component_integrity_finding_count_counts.get(finding_count, 0) + 1
        )
        for finding_code in finding_codes:
            expected_arrangement_component_integrity_finding_code_counts[finding_code] = (
                expected_arrangement_component_integrity_finding_code_counts.get(finding_code, 0) + 1
            )
    assert type_summary["arrangement_component_integrity_finding_count_counts"] == expected_arrangement_component_integrity_finding_count_counts
    assert type_summary["arrangement_component_integrity_finding_code_counts"] == expected_arrangement_component_integrity_finding_code_counts

    name_register = client.get(
        f"{base}/supersession-register",
        params={"arrangement_name": "pRiOr ArRaNgEmEnT", "limit": 500},
        headers=api_context["headers"],
    )
    assert name_register.status_code == 200, name_register.text
    assert old_id in {row["arrangement_id"] for row in name_register.json()}
    assert all("prior arrangement" in row["arrangement_name"].casefold() for row in name_register.json())
    assert name_register.headers["X-Total-Count"] == str(len(name_register.json()))

    name_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"arrangement_name": "pRiOr ArRaNgEmEnT", "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert name_summary_response.status_code == 200, name_summary_response.text
    name_summary = name_summary_response.json()
    assert name_summary["arrangement_count"] == int(name_register.headers["X-Total-Count"])
    assert name_summary["arrangement_count"] == len(name_register.json())
    assert name_summary["linked_arrangement_count"] == sum(
        bool(row["supersession_ids"]) for row in name_register.json()
    )
    assert sum(name_summary["verification_status_counts"].values()) == len(name_register.json())

    terminal_name_register = client.get(
        f"{base}/supersession-register",
        params={"terminal_arrangement_name": by_id[third_id]["arrangement_name"].swapcase(), "limit": 500},
        headers=api_context["headers"],
    )
    assert terminal_name_register.status_code == 200, terminal_name_register.text
    terminal_name_rows = terminal_name_register.json()
    assert {row["arrangement_id"] for row in terminal_name_rows} >= {old_id, replacement_id, third_id}
    assert all(
        row["terminal_arrangement_name"] == by_id[third_id]["arrangement_name"]
        for row in terminal_name_rows
    )
    assert terminal_name_register.headers["X-Total-Count"] == str(len(terminal_name_rows))

    terminal_name_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"terminal_arrangement_name": by_id[third_id]["arrangement_name"].swapcase(), "as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert terminal_name_summary_response.status_code == 200, terminal_name_summary_response.text
    terminal_name_summary = terminal_name_summary_response.json()
    assert terminal_name_summary["arrangement_count"] == len(terminal_name_rows)
    assert terminal_name_summary["supersession_component_count"] == len({
        tuple(sorted(row["component_arrangement_ids"]))
        for row in terminal_name_rows
    })
    assert terminal_name_summary["linked_arrangement_count"] == sum(
        bool(row["supersession_ids"]) for row in terminal_name_rows
    )

    invalid_terminal_name_filter = client.get(
        f"{base}/supersession-register",
        params={"terminal_arrangement_name": ""},
        headers=api_context["headers"],
    )
    assert invalid_terminal_name_filter.status_code == 422

    invalid_currency_filter = client.get(
        f"{base}/supersession-register",
        params={"terminal_currency_status": "available"},
        headers=api_context["headers"],
    )
    assert invalid_currency_filter.status_code == 422


    summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={"as_of": now.date().isoformat()},
        headers=api_context["headers"],
    )
    assert summary_response.status_code == 200, summary_response.text
    summary = summary_response.json()
    assert summary["evaluated_on"] == now.date().isoformat()
    assert summary["arrangement_count"] == len(register_rows)
    expected_arrangement_operational_states = {}
    for row in register_rows:
        state = (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"verification={row['verification_status']};"
            f"currency={row['arrangement_currency_status']}"
        )
        expected_arrangement_operational_states[state] = expected_arrangement_operational_states.get(state, 0) + 1
    assert summary["arrangement_operational_state_counts"] == dict(sorted(expected_arrangement_operational_states.items()))

    expected_arrangement_endpoint_operational_state_pairs = {}
    for row in register_rows:
        def endpoint_state(prefix):
            return (
                f"type={row[f'{prefix}_arrangement_type'] or 'unresolved'};"
                f"verification={row[f'{prefix}_verification_status']};"
                f"currency={row[f'{prefix}_currency_status']}"
            )
        pair = f"root=({endpoint_state('root')})|terminal=({endpoint_state('terminal')})"
        expected_arrangement_endpoint_operational_state_pairs[pair] = expected_arrangement_endpoint_operational_state_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_operational_state_pair_counts"] == dict(sorted(expected_arrangement_endpoint_operational_state_pairs.items()))

    expected_arrangement_endpoint_count_pairs = {}
    for row in register_rows:
        pair = f"root={row['root_count']}|terminal={row['terminal_count']}"
        expected_arrangement_endpoint_count_pairs[pair] = expected_arrangement_endpoint_count_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_count_pair_counts"] == dict(sorted(expected_arrangement_endpoint_count_pairs.items()))

    expected_arrangement_endpoint_verification_status_pairs = {}
    for row in register_rows:
        root_status = row["root_verification_status"] or "unresolved"
        terminal_status = row["terminal_verification_status"] or "unresolved"
        pair = f"root={root_status}|terminal={terminal_status}"
        expected_arrangement_endpoint_verification_status_pairs[pair] = expected_arrangement_endpoint_verification_status_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_verification_status_pair_counts"] == dict(sorted(expected_arrangement_endpoint_verification_status_pairs.items()))

    expected_arrangement_endpoint_currency_status_pairs = {}
    for row in register_rows:
        root_status = row["root_currency_status"] or "unresolved"
        terminal_status = row["terminal_currency_status"] or "unresolved"
        pair = f"root={root_status}|terminal={terminal_status}"
        expected_arrangement_endpoint_currency_status_pairs[pair] = expected_arrangement_endpoint_currency_status_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_currency_status_pair_counts"] == dict(sorted(expected_arrangement_endpoint_currency_status_pairs.items()))

    expected_arrangement_endpoint_arrangement_type_pairs = {}
    for row in register_rows:
        root_type = row["root_arrangement_type"] or "unresolved"
        terminal_type = row["terminal_arrangement_type"] or "unresolved"
        pair = f"root={root_type}|terminal={terminal_type}"
        expected_arrangement_endpoint_arrangement_type_pairs[pair] = expected_arrangement_endpoint_arrangement_type_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_arrangement_type_pair_counts"] == dict(sorted(expected_arrangement_endpoint_arrangement_type_pairs.items()))

    expected_arrangement_endpoint_assurance_state_pairs = {}
    for row in register_rows:
        root_state = (
            f"verification={row['root_verification_status'] or 'unresolved'};"
            f"currency={row['root_currency_status'] or 'unresolved'}"
        )
        terminal_state = (
            f"verification={row['terminal_verification_status'] or 'unresolved'};"
            f"currency={row['terminal_currency_status'] or 'unresolved'}"
        )
        pair = f"root=({root_state})|terminal=({terminal_state})"
        expected_arrangement_endpoint_assurance_state_pairs[pair] = expected_arrangement_endpoint_assurance_state_pairs.get(pair, 0) + 1
    assert summary["arrangement_endpoint_assurance_state_pair_counts"] == dict(sorted(expected_arrangement_endpoint_assurance_state_pairs.items()))

    expected_arrangement_component_size_pairs = {}
    for row in register_rows:
        pair = (
            f"arrangements={len(row['component_arrangement_ids'])}"
            f"|supersessions={len(row['supersession_ids'])}"
        )
        expected_arrangement_component_size_pairs[pair] = expected_arrangement_component_size_pairs.get(pair, 0) + 1
    assert summary["arrangement_component_size_pair_counts"] == dict(sorted(expected_arrangement_component_size_pairs.items()))

    expected_arrangement_component_topology_signatures = {}
    for row in register_rows:
        signature = (
            f"arrangements={len(row['component_arrangement_ids'])}"
            f"|supersessions={len(row['supersession_ids'])}"
            f"|roots={row['root_count']}"
            f"|terminals={row['terminal_count']}"
        )
        expected_arrangement_component_topology_signatures[signature] = expected_arrangement_component_topology_signatures.get(signature, 0) + 1
    assert summary["arrangement_component_topology_signature_counts"] == dict(sorted(expected_arrangement_component_topology_signatures.items()))
    assert summary["supersession_component_count"] == 2
    assert summary["linked_arrangement_count"] >= 4
    assert summary["integrity_status_counts"]["issues_found"] >= 1
    assert summary["integrity_status_counts"]["not_linked"] >= 1
    assert summary["verification_status_counts"]["unverified"] >= 1
    assert sum(summary["integrity_status_counts"].values()) == len(register_rows)
    assert sum(summary["verification_status_counts"].values()) == len(register_rows)
    assert sum(summary["terminal_currency_status_counts"].values()) == len(register_rows)
    assert summary["root_arrangement_type_counts"] == {
        value: sum(row["root_arrangement_type"] == value for row in register_rows)
        for value in sorted({row["root_arrangement_type"] for row in register_rows if row["root_arrangement_type"] is not None})
    }
    assert summary["terminal_arrangement_type_counts"] == {
        value: sum(row["terminal_arrangement_type"] == value for row in register_rows)
        for value in sorted({row["terminal_arrangement_type"] for row in register_rows if row["terminal_arrangement_type"] is not None})
    }
    expected_component_metrics = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        expected_component_metrics[component_key] = {
            "arrangement_count": len(component_key),
            "supersession_count": len(set(row["supersession_ids"])),
            "integrity_status": row["integrity_status"],
            "integrity_findings": row["findings"],
            "root_count": row["root_count"],
            "terminal_count": row["terminal_count"],
            "root_currency_status": row["root_currency_status"],
            "terminal_currency_status": row["terminal_currency_status"],
            "root_verification_status": row["root_verification_status"],
            "terminal_verification_status": row["terminal_verification_status"],
            "root_arrangement_type": row["root_arrangement_type"],
            "terminal_arrangement_type": row["terminal_arrangement_type"],
        }
    expected_component_assurance_pairs = {}
    expected_arrangement_component_assurance_pairs = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        root_state = (
            f"verification={row['root_verification_status'] or 'unresolved'};"
            f"currency={row['root_currency_status'] or 'unresolved'}"
        )
        terminal_state = (
            f"verification={row['terminal_verification_status'] or 'unresolved'};"
            f"currency={row['terminal_currency_status'] or 'unresolved'}"
        )
        pair = f"root=({root_state})|terminal=({terminal_state})"
        expected_component_assurance_pairs[component_key] = pair
        expected_arrangement_component_assurance_pairs[pair] = expected_arrangement_component_assurance_pairs.get(pair, 0) + 1
    distinct_component_assurance_counts = {}
    for pair in expected_component_assurance_pairs.values():
        distinct_component_assurance_counts[pair] = distinct_component_assurance_counts.get(pair, 0) + 1
    assert summary["component_endpoint_assurance_state_pair_counts"] == dict(sorted(distinct_component_assurance_counts.items()))
    assert summary["arrangement_component_endpoint_assurance_state_pair_counts"] == dict(sorted(expected_arrangement_component_assurance_pairs.items()))
    expected_component_assurance_profiles = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        assurance_state = (
            f"verification={row['verification_status'] or 'unresolved'};"
            f"currency={row['arrangement_currency_status'] or 'unresolved'}"
        )
        state_counts = expected_component_assurance_profiles.setdefault(component_key, {})
        state_counts[assurance_state] = state_counts.get(assurance_state, 0) + 1
    def assurance_profile_signature(state_counts):
        states = ",".join(
            f"{state}:{state_counts[state]}" for state in sorted(state_counts)
        )
        return f"arrangements={sum(state_counts.values())}|states=[{states}]"
    expected_component_assurance_profiles = {
        key: assurance_profile_signature(state_counts)
        for key, state_counts in expected_component_assurance_profiles.items()
    }
    expected_component_assurance_profile_counts = {}
    for profile in expected_component_assurance_profiles.values():
        expected_component_assurance_profile_counts[profile] = expected_component_assurance_profile_counts.get(profile, 0) + 1
    expected_arrangement_component_assurance_profile_counts = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        profile = expected_component_assurance_profiles[component_key]
        expected_arrangement_component_assurance_profile_counts[profile] = expected_arrangement_component_assurance_profile_counts.get(profile, 0) + 1
    assert summary["component_arrangement_assurance_profile_counts"] == dict(sorted(expected_component_assurance_profile_counts.items()))
    assert summary["arrangement_component_assurance_profile_counts"] == dict(sorted(expected_arrangement_component_assurance_profile_counts.items()))
    expected_component_type_assurance_states = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        state = (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"verification={row['verification_status'] or 'unresolved'};"
            f"currency={row['arrangement_currency_status'] or 'unresolved'}"
        )
        counts = expected_component_type_assurance_states.setdefault(component_key, {})
        counts[state] = counts.get(state, 0) + 1
    def type_assurance_profile_signature(state_counts):
        states = ",".join(f"{state}:{state_counts[state]}" for state in sorted(state_counts))
        return f"arrangements={sum(state_counts.values())}|type_assurance_states=[{states}]"
    expected_component_type_assurance_profiles = {
        key: type_assurance_profile_signature(counts)
        for key, counts in expected_component_type_assurance_states.items()
    }
    expected_component_type_assurance_profile_counts = {}
    for profile in expected_component_type_assurance_profiles.values():
        expected_component_type_assurance_profile_counts[profile] = expected_component_type_assurance_profile_counts.get(profile, 0) + 1
    expected_arrangement_component_type_assurance_profile_counts = {}
    for row in register_rows:
        key = tuple(sorted(row["component_arrangement_ids"]))
        profile = expected_component_type_assurance_profiles[key]
        expected_arrangement_component_type_assurance_profile_counts[profile] = expected_arrangement_component_type_assurance_profile_counts.get(profile, 0) + 1
    assert summary["component_arrangement_type_assurance_profile_counts"] == dict(sorted(expected_component_type_assurance_profile_counts.items()))
    assert summary["arrangement_component_type_assurance_profile_counts"] == dict(sorted(expected_arrangement_component_type_assurance_profile_counts.items()))
    expected_component_assurance_coverage_class_counts = {}
    for component_key, state_counts in expected_component_assurance_profiles.items():
        # Reconstruct the selected arrangement assurance coverage from the register rows.
        component_rows = [
            row for row in register_rows
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        coverage_class = (
            "complete" if assured_count == len(component_rows)
            else "partial" if assured_count
            else "none"
        )
        expected_component_assurance_coverage_class_counts[coverage_class] = (
            expected_component_assurance_coverage_class_counts.get(coverage_class, 0) + 1
        )
    expected_arrangement_component_assurance_coverage_class_counts = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        component_rows = [
            item for item in register_rows
            if tuple(sorted(item["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            item["verification_status"] == "verified"
            and item["arrangement_currency_status"] == "current"
            for item in component_rows
        )
        coverage_class = (
            "complete" if assured_count == len(component_rows)
            else "partial" if assured_count
            else "none"
        )
        expected_arrangement_component_assurance_coverage_class_counts[coverage_class] = (
            expected_arrangement_component_assurance_coverage_class_counts.get(coverage_class, 0) + 1
        )
    assert summary["component_arrangement_assurance_coverage_class_counts"] == dict(sorted(expected_component_assurance_coverage_class_counts.items()))
    assert summary["arrangement_component_assurance_coverage_class_counts"] == dict(sorted(expected_arrangement_component_assurance_coverage_class_counts.items()))
    expected_component_assurance_coverage_band_counts = {}
    component_assurance_coverage_percentages = {}
    for component_key in expected_component_assurance_profiles:
        component_rows = [
            row for row in register_rows
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        total_count = len(component_rows)
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        percent = round(assured_count * 100 / total_count, 2) if total_count else 0.0
        component_assurance_coverage_percentages[component_key] = percent
        band = (
            "100%" if percent == 100
            else "75-99%" if percent >= 75
            else "50-74%" if percent >= 50
            else "1-49%" if percent > 0
            else "0%"
        )
        expected_component_assurance_coverage_band_counts[band] = expected_component_assurance_coverage_band_counts.get(band, 0) + 1
    expected_arrangement_component_assurance_coverage_band_counts = {}
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        percent = component_assurance_coverage_percentages[component_key]
        band = (
            "100%" if percent == 100
            else "75-99%" if percent >= 75
            else "50-74%" if percent >= 50
            else "1-49%" if percent > 0
            else "0%"
        )
        expected_arrangement_component_assurance_coverage_band_counts[band] = expected_arrangement_component_assurance_coverage_band_counts.get(band, 0) + 1
    assert summary["component_arrangement_assurance_coverage_band_counts"] == dict(
        sorted(expected_component_assurance_coverage_band_counts.items(),
               key=lambda item: {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}[item[0]])
    )
    assert summary["arrangement_component_assurance_coverage_band_counts"] == dict(
        sorted(expected_arrangement_component_assurance_coverage_band_counts.items(),
               key=lambda item: {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}[item[0]])
    )
    expected_component_assurance_gap_count_pairs = {}
    expected_arrangement_component_assurance_gap_count_pairs = {}
    for component_key in expected_component_assurance_profiles:
        component_rows = [
            row for row in register_rows
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        pair = f"assured={assured_count}|unassured={len(component_rows) - assured_count}"
        expected_component_assurance_gap_count_pairs[pair] = expected_component_assurance_gap_count_pairs.get(pair, 0) + 1
    for row in register_rows:
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        component_rows = [
            item for item in register_rows
            if tuple(sorted(item["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            item["verification_status"] == "verified"
            and item["arrangement_currency_status"] == "current"
            for item in component_rows
        )
        pair = f"assured={assured_count}|unassured={len(component_rows) - assured_count}"
        expected_arrangement_component_assurance_gap_count_pairs[pair] = expected_arrangement_component_assurance_gap_count_pairs.get(pair, 0) + 1
    assert summary["component_assurance_gap_count_pair_counts"] == dict(sorted(expected_component_assurance_gap_count_pairs.items()))
    assert summary["arrangement_component_assurance_gap_count_pair_counts"] == dict(sorted(expected_arrangement_component_assurance_gap_count_pairs.items()))
    assert summary["component_arrangement_count_counts"] == {
        str(value): sum(item["arrangement_count"] == value for item in expected_component_metrics.values())
        for value in sorted({item["arrangement_count"] for item in expected_component_metrics.values()})
    }
    assert summary["component_supersession_count_counts"] == {
        str(value): sum(item["supersession_count"] == value for item in expected_component_metrics.values())
        for value in sorted({item["supersession_count"] for item in expected_component_metrics.values()})
    }
    expected_component_integrity_counts = {}
    for item in expected_component_metrics.values():
        status = item["integrity_status"]
        expected_component_integrity_counts[status] = expected_component_integrity_counts.get(status, 0) + 1
    assert summary["component_integrity_status_counts"] == expected_component_integrity_counts
    expected_component_integrity_finding_count_counts = {}
    expected_component_integrity_finding_code_counts = {}
    for item in expected_component_metrics.values():
        finding_count = len(set(item["integrity_findings"]))
        expected_component_integrity_finding_count_counts[str(finding_count)] = (
            expected_component_integrity_finding_count_counts.get(str(finding_count), 0) + 1
        )
        for finding_code in set(item["integrity_findings"]):
            expected_component_integrity_finding_code_counts[finding_code] = (
                expected_component_integrity_finding_code_counts.get(finding_code, 0) + 1
            )
    assert summary["component_integrity_finding_count_counts"] == expected_component_integrity_finding_count_counts
    assert summary["component_integrity_finding_code_counts"] == expected_component_integrity_finding_code_counts
    assert summary["component_root_count_counts"] == {
        str(value): sum(item["root_count"] == value for item in expected_component_metrics.values())
        for value in sorted({item["root_count"] for item in expected_component_metrics.values()})
    }
    assert summary["component_terminal_count_counts"] == {
        str(value): sum(item["terminal_count"] == value for item in expected_component_metrics.values())
        for value in sorted({item["terminal_count"] for item in expected_component_metrics.values()})
    }
    for field, summary_field in (("root_currency_status", "component_root_currency_status_counts"), ("terminal_currency_status", "component_terminal_currency_status_counts")):
        expected_counts = {}
        for item in expected_component_metrics.values():
            status = item[field]
            if status is not None:
                expected_counts[status] = expected_counts.get(status, 0) + 1
        assert summary[summary_field] == expected_counts

    for field, summary_field in (("root_verification_status", "component_root_verification_status_counts"), ("terminal_verification_status", "component_terminal_verification_status_counts")):
        expected_counts = {}
        for item in expected_component_metrics.values():
            status = item[field]
            if status is not None:
                expected_counts[status] = expected_counts.get(status, 0) + 1
        assert summary[summary_field] == expected_counts

    for field, summary_field in (("root_arrangement_type", "component_root_arrangement_type_counts"), ("terminal_arrangement_type", "component_terminal_arrangement_type_counts")):
        expected_counts = {}
        for item in expected_component_metrics.values():
            value = item[field]
            if value is not None:
                expected_counts[value] = expected_counts.get(value, 0) + 1
        assert summary[summary_field] == expected_counts

    filtered_register = client.get(
        f"{base}/supersession-register",
        params={
            "verification_status": "retired",
            "integrity_status": "issues_found",
            "as_of": now.date().isoformat(),
            "limit": 500,
        },
        headers=api_context["headers"],
    )
    assert filtered_register.status_code == 200, filtered_register.text
    assert filtered_register.json()
    filtered_summary_response = client.get(
        f"{base}/supersession-register-summary",
        params={
            "verification_status": "retired",
            "integrity_status": "issues_found",
            "as_of": now.date().isoformat(),
        },
        headers=api_context["headers"],
    )
    assert filtered_summary_response.status_code == 200, filtered_summary_response.text
    filtered_summary = filtered_summary_response.json()
    assert filtered_summary["arrangement_count"] == len(filtered_register.json())
    assert filtered_summary["arrangement_count"] == int(filtered_register.headers["X-Total-Count"])
    expected_filtered_arrangement_operational_states = {}
    for row in filtered_register.json():
        state = (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"verification={row['verification_status']};"
            f"currency={row['arrangement_currency_status']}"
        )
        expected_filtered_arrangement_operational_states[state] = expected_filtered_arrangement_operational_states.get(state, 0) + 1
    assert filtered_summary["arrangement_operational_state_counts"] == dict(sorted(expected_filtered_arrangement_operational_states.items()))
    assert filtered_summary["supersession_component_count"] == len({
        tuple(sorted(row["component_arrangement_ids"]))
        for row in filtered_register.json()
    })
    assert filtered_summary["linked_arrangement_count"] == sum(
        bool(row["supersession_ids"]) for row in filtered_register.json()
    )
    assert sum(filtered_summary["integrity_status_counts"].values()) == len(filtered_register.json())
    assert sum(filtered_summary["verification_status_counts"].values()) == len(filtered_register.json())
    assert sum(filtered_summary["terminal_currency_status_counts"].values()) == len(filtered_register.json())
    expected_component_verification_pairs = {}
    expected_arrangement_component_verification_pairs = {}
    component_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        pair = (
            f"root={row['root_verification_status'] or 'unresolved'}"
            f"|terminal={row['terminal_verification_status'] or 'unresolved'}"
        )
        component_pairs[component_key] = pair
        expected_arrangement_component_verification_pairs[pair] = (
            expected_arrangement_component_verification_pairs.get(pair, 0) + 1
        )
    for pair in component_pairs.values():
        expected_component_verification_pairs[pair] = (
            expected_component_verification_pairs.get(pair, 0) + 1
        )
    assert filtered_summary["component_endpoint_verification_status_pair_counts"] == dict(
        sorted(expected_component_verification_pairs.items())
    )
    assert filtered_summary["arrangement_component_endpoint_verification_status_pair_counts"] == dict(
        sorted(expected_arrangement_component_verification_pairs.items())
    )
    expected_component_currency_pairs = {}
    expected_arrangement_component_currency_pairs = {}
    component_currency_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        pair = (
            f"root={row['root_currency_status'] or 'unresolved'}"
            f"|terminal={row['terminal_currency_status'] or 'unresolved'}"
        )
        component_currency_pairs[component_key] = pair
        expected_arrangement_component_currency_pairs[pair] = (
            expected_arrangement_component_currency_pairs.get(pair, 0) + 1
        )
    for pair in component_currency_pairs.values():
        expected_component_currency_pairs[pair] = (
            expected_component_currency_pairs.get(pair, 0) + 1
        )
    assert filtered_summary["component_endpoint_currency_status_pair_counts"] == dict(
        sorted(expected_component_currency_pairs.items())
    )
    assert filtered_summary["arrangement_component_endpoint_currency_status_pair_counts"] == dict(
        sorted(expected_arrangement_component_currency_pairs.items())
    )
    expected_component_type_pairs = {}
    expected_arrangement_component_type_pairs = {}
    component_type_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        pair = (
            f"root={row['root_arrangement_type'] or 'unresolved'}"
            f"|terminal={row['terminal_arrangement_type'] or 'unresolved'}"
        )
        component_type_pairs[component_key] = pair
        expected_arrangement_component_type_pairs[pair] = expected_arrangement_component_type_pairs.get(pair, 0) + 1
    for pair in component_type_pairs.values():
        expected_component_type_pairs[pair] = expected_component_type_pairs.get(pair, 0) + 1
    assert filtered_summary["component_endpoint_arrangement_type_pair_counts"] == dict(sorted(expected_component_type_pairs.items()))
    assert filtered_summary["arrangement_component_endpoint_arrangement_type_pair_counts"] == dict(sorted(expected_arrangement_component_type_pairs.items()))
    def operational_state(row, endpoint):
        return (
            f"type={row[f'{endpoint}_arrangement_type'] or 'unresolved'};"
            f"verification={row[f'{endpoint}_verification_status'] or 'unresolved'};"
            f"currency={row[f'{endpoint}_currency_status'] or 'unresolved'}"
        )

    expected_component_operational_pairs = {}
    expected_arrangement_component_operational_pairs = {}
    component_operational_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        pair = f"root[{operational_state(row, 'root')}]|terminal[{operational_state(row, 'terminal')}]"
        component_operational_pairs[component_key] = pair
        expected_arrangement_component_operational_pairs[pair] = expected_arrangement_component_operational_pairs.get(pair, 0) + 1
    for pair in component_operational_pairs.values():
        expected_component_operational_pairs[pair] = expected_component_operational_pairs.get(pair, 0) + 1
    assert filtered_summary["component_endpoint_operational_state_pair_counts"] == dict(sorted(expected_component_operational_pairs.items()))
    assert filtered_summary["arrangement_component_endpoint_operational_state_pair_counts"] == dict(sorted(expected_arrangement_component_operational_pairs.items()))

    expected_component_assurance_pairs = {}
    expected_arrangement_component_assurance_pairs = {}
    component_assurance_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        root_state = (
            f"verification={row['root_verification_status'] or 'unresolved'};"
            f"currency={row['root_currency_status'] or 'unresolved'}"
        )
        terminal_state = (
            f"verification={row['terminal_verification_status'] or 'unresolved'};"
            f"currency={row['terminal_currency_status'] or 'unresolved'}"
        )
        pair = f"root=({root_state})|terminal=({terminal_state})"
        component_assurance_pairs[component_key] = pair
        expected_arrangement_component_assurance_pairs[pair] = expected_arrangement_component_assurance_pairs.get(pair, 0) + 1
    for pair in component_assurance_pairs.values():
        expected_component_assurance_pairs[pair] = expected_component_assurance_pairs.get(pair, 0) + 1
    assert filtered_summary["component_endpoint_assurance_state_pair_counts"] == dict(sorted(expected_component_assurance_pairs.items()))
    assert filtered_summary["arrangement_component_endpoint_assurance_state_pair_counts"] == dict(sorted(expected_arrangement_component_assurance_pairs.items()))
    filtered_component_assurance_state_counts = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        assurance_state = (
            f"verification={row['verification_status'] or 'unresolved'};"
            f"currency={row['arrangement_currency_status'] or 'unresolved'}"
        )
        state_counts = filtered_component_assurance_state_counts.setdefault(component_key, {})
        state_counts[assurance_state] = state_counts.get(assurance_state, 0) + 1
    filtered_component_assurance_profiles = {
        key: assurance_profile_signature(state_counts)
        for key, state_counts in filtered_component_assurance_state_counts.items()
    }
    expected_filtered_component_assurance_profile_counts = {}
    for profile in filtered_component_assurance_profiles.values():
        expected_filtered_component_assurance_profile_counts[profile] = expected_filtered_component_assurance_profile_counts.get(profile, 0) + 1
    expected_filtered_arrangement_component_assurance_profile_counts = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        profile = filtered_component_assurance_profiles[component_key]
        expected_filtered_arrangement_component_assurance_profile_counts[profile] = expected_filtered_arrangement_component_assurance_profile_counts.get(profile, 0) + 1
    assert filtered_summary["component_arrangement_assurance_profile_counts"] == dict(sorted(expected_filtered_component_assurance_profile_counts.items()))
    assert filtered_summary["arrangement_component_assurance_profile_counts"] == dict(sorted(expected_filtered_arrangement_component_assurance_profile_counts.items()))
    filtered_component_type_assurance_states = {}
    for row in filtered_register.json():
        key = tuple(sorted(row["component_arrangement_ids"]))
        state = (
            f"type={row['arrangement_type'] or 'unresolved'};"
            f"verification={row['verification_status'] or 'unresolved'};"
            f"currency={row['arrangement_currency_status'] or 'unresolved'}"
        )
        counts = filtered_component_type_assurance_states.setdefault(key, {})
        counts[state] = counts.get(state, 0) + 1
    filtered_component_type_assurance_profiles = {
        key: type_assurance_profile_signature(counts)
        for key, counts in filtered_component_type_assurance_states.items()
    }
    expected_filtered_component_type_assurance_profile_counts = {}
    for profile in filtered_component_type_assurance_profiles.values():
        expected_filtered_component_type_assurance_profile_counts[profile] = expected_filtered_component_type_assurance_profile_counts.get(profile, 0) + 1
    expected_filtered_arrangement_component_type_assurance_profile_counts = {}
    for row in filtered_register.json():
        key = tuple(sorted(row["component_arrangement_ids"]))
        profile = filtered_component_type_assurance_profiles[key]
        expected_filtered_arrangement_component_type_assurance_profile_counts[profile] = expected_filtered_arrangement_component_type_assurance_profile_counts.get(profile, 0) + 1
    assert filtered_summary["component_arrangement_type_assurance_profile_counts"] == dict(sorted(expected_filtered_component_type_assurance_profile_counts.items()))
    assert filtered_summary["arrangement_component_type_assurance_profile_counts"] == dict(sorted(expected_filtered_arrangement_component_type_assurance_profile_counts.items()))
    filtered_component_assurance_coverage_classes = {}
    expected_filtered_component_assurance_coverage_class_counts = {}
    for component_key in filtered_component_assurance_state_counts:
        component_rows = [
            row for row in filtered_register.json()
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        coverage_class = (
            "complete" if assured_count == len(component_rows)
            else "partial" if assured_count
            else "none"
        )
        filtered_component_assurance_coverage_classes[component_key] = coverage_class
        expected_filtered_component_assurance_coverage_class_counts[coverage_class] = (
            expected_filtered_component_assurance_coverage_class_counts.get(coverage_class, 0) + 1
        )
    expected_filtered_arrangement_component_assurance_coverage_class_counts = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        coverage_class = filtered_component_assurance_coverage_classes[component_key]
        expected_filtered_arrangement_component_assurance_coverage_class_counts[coverage_class] = (
            expected_filtered_arrangement_component_assurance_coverage_class_counts.get(coverage_class, 0) + 1
        )
    assert filtered_summary["component_arrangement_assurance_coverage_class_counts"] == dict(sorted(expected_filtered_component_assurance_coverage_class_counts.items()))
    assert filtered_summary["arrangement_component_assurance_coverage_class_counts"] == dict(sorted(expected_filtered_arrangement_component_assurance_coverage_class_counts.items()))
    filtered_component_assurance_coverage_percentages = {}
    expected_filtered_component_assurance_coverage_band_counts = {}
    for component_key in filtered_component_assurance_state_counts:
        component_rows = [
            row for row in filtered_register.json()
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        percent = round(assured_count * 100 / len(component_rows), 2) if component_rows else 0.0
        filtered_component_assurance_coverage_percentages[component_key] = percent
        band = (
            "100%" if percent == 100
            else "75-99%" if percent >= 75
            else "50-74%" if percent >= 50
            else "1-49%" if percent > 0
            else "0%"
        )
        expected_filtered_component_assurance_coverage_band_counts[band] = expected_filtered_component_assurance_coverage_band_counts.get(band, 0) + 1
    expected_filtered_arrangement_component_assurance_coverage_band_counts = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        percent = filtered_component_assurance_coverage_percentages[component_key]
        band = (
            "100%" if percent == 100
            else "75-99%" if percent >= 75
            else "50-74%" if percent >= 50
            else "1-49%" if percent > 0
            else "0%"
        )
        expected_filtered_arrangement_component_assurance_coverage_band_counts[band] = expected_filtered_arrangement_component_assurance_coverage_band_counts.get(band, 0) + 1
    assert filtered_summary["component_arrangement_assurance_coverage_band_counts"] == dict(
        sorted(expected_filtered_component_assurance_coverage_band_counts.items(),
               key=lambda item: {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}[item[0]])
    )
    assert filtered_summary["arrangement_component_assurance_coverage_band_counts"] == dict(
        sorted(expected_filtered_arrangement_component_assurance_coverage_band_counts.items(),
               key=lambda item: {"100%": 0, "75-99%": 1, "50-74%": 2, "1-49%": 3, "0%": 4}[item[0]])
    )
    expected_filtered_component_assurance_gap_count_pairs = {}
    expected_filtered_arrangement_component_assurance_gap_count_pairs = {}
    for component_key in filtered_component_assurance_state_counts:
        component_rows = [
            row for row in filtered_register.json()
            if tuple(sorted(row["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            row["verification_status"] == "verified"
            and row["arrangement_currency_status"] == "current"
            for row in component_rows
        )
        pair = f"assured={assured_count}|unassured={len(component_rows) - assured_count}"
        expected_filtered_component_assurance_gap_count_pairs[pair] = expected_filtered_component_assurance_gap_count_pairs.get(pair, 0) + 1
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        component_rows = [
            item for item in filtered_register.json()
            if tuple(sorted(item["component_arrangement_ids"])) == component_key
        ]
        assured_count = sum(
            item["verification_status"] == "verified"
            and item["arrangement_currency_status"] == "current"
            for item in component_rows
        )
        pair = f"assured={assured_count}|unassured={len(component_rows) - assured_count}"
        expected_filtered_arrangement_component_assurance_gap_count_pairs[pair] = expected_filtered_arrangement_component_assurance_gap_count_pairs.get(pair, 0) + 1
    assert filtered_summary["component_assurance_gap_count_pair_counts"] == dict(sorted(expected_filtered_component_assurance_gap_count_pairs.items()))
    assert filtered_summary["arrangement_component_assurance_gap_count_pair_counts"] == dict(sorted(expected_filtered_arrangement_component_assurance_gap_count_pairs.items()))

    expected_component_endpoint_count_pairs = {}
    expected_arrangement_component_endpoint_count_pairs = {}
    component_endpoint_count_pairs = {}
    for row in filtered_register.json():
        component_key = tuple(sorted(row["component_arrangement_ids"]))
        pair = f"root={row['root_count']}|terminal={row['terminal_count']}"
        component_endpoint_count_pairs[component_key] = pair
        expected_arrangement_component_endpoint_count_pairs[pair] = expected_arrangement_component_endpoint_count_pairs.get(pair, 0) + 1
    for pair in component_endpoint_count_pairs.values():
        expected_component_endpoint_count_pairs[pair] = expected_component_endpoint_count_pairs.get(pair, 0) + 1
    assert filtered_summary["component_endpoint_count_pair_counts"] == dict(sorted(expected_component_endpoint_count_pairs.items()))
    expected_filtered_arrangement_endpoint_count_pairs = {}
    for row in filtered_register.json():
        pair = f"root={row['root_count']}|terminal={row['terminal_count']}"
        expected_filtered_arrangement_endpoint_count_pairs[pair] = expected_filtered_arrangement_endpoint_count_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_endpoint_count_pair_counts"] == dict(sorted(expected_filtered_arrangement_endpoint_count_pairs.items()))
    expected_filtered_arrangement_endpoint_verification_pairs = {}
    for row in filtered_register.json():
        root_status = row["root_verification_status"] or "unresolved"
        terminal_status = row["terminal_verification_status"] or "unresolved"
        pair = f"root={root_status}|terminal={terminal_status}"
        expected_filtered_arrangement_endpoint_verification_pairs[pair] = expected_filtered_arrangement_endpoint_verification_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_endpoint_verification_status_pair_counts"] == dict(sorted(expected_filtered_arrangement_endpoint_verification_pairs.items()))
    expected_filtered_arrangement_endpoint_currency_pairs = {}
    for row in filtered_register.json():
        root_status = row["root_currency_status"] or "unresolved"
        terminal_status = row["terminal_currency_status"] or "unresolved"
        pair = f"root={root_status}|terminal={terminal_status}"
        expected_filtered_arrangement_endpoint_currency_pairs[pair] = expected_filtered_arrangement_endpoint_currency_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_endpoint_currency_status_pair_counts"] == dict(sorted(expected_filtered_arrangement_endpoint_currency_pairs.items()))
    expected_filtered_arrangement_endpoint_type_pairs = {}
    for row in filtered_register.json():
        root_type = row["root_arrangement_type"] or "unresolved"
        terminal_type = row["terminal_arrangement_type"] or "unresolved"
        pair = f"root={root_type}|terminal={terminal_type}"
        expected_filtered_arrangement_endpoint_type_pairs[pair] = expected_filtered_arrangement_endpoint_type_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_endpoint_arrangement_type_pair_counts"] == dict(sorted(expected_filtered_arrangement_endpoint_type_pairs.items()))
    expected_filtered_arrangement_endpoint_assurance_pairs = {}
    for row in filtered_register.json():
        root_state = (
            f"verification={row['root_verification_status'] or 'unresolved'};"
            f"currency={row['root_currency_status'] or 'unresolved'}"
        )
        terminal_state = (
            f"verification={row['terminal_verification_status'] or 'unresolved'};"
            f"currency={row['terminal_currency_status'] or 'unresolved'}"
        )
        pair = f"root=({root_state})|terminal=({terminal_state})"
        expected_filtered_arrangement_endpoint_assurance_pairs[pair] = expected_filtered_arrangement_endpoint_assurance_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_endpoint_assurance_state_pair_counts"] == dict(sorted(expected_filtered_arrangement_endpoint_assurance_pairs.items()))
    expected_filtered_arrangement_component_size_pairs = {}
    for row in filtered_register.json():
        pair = (
            f"arrangements={len(row['component_arrangement_ids'])}"
            f"|supersessions={len(row['supersession_ids'])}"
        )
        expected_filtered_arrangement_component_size_pairs[pair] = expected_filtered_arrangement_component_size_pairs.get(pair, 0) + 1
    assert filtered_summary["arrangement_component_size_pair_counts"] == dict(sorted(expected_filtered_arrangement_component_size_pairs.items()))
    expected_filtered_component_topology_signatures = {}
    for row in filtered_register.json():
        signature = (
            f"arrangements={len(row['component_arrangement_ids'])}"
            f"|supersessions={len(row['supersession_ids'])}"
            f"|roots={row['root_count']}"
            f"|terminals={row['terminal_count']}"
        )
        expected_filtered_component_topology_signatures[signature] = expected_filtered_component_topology_signatures.get(signature, 0) + 1
    assert filtered_summary["arrangement_component_topology_signature_counts"] == dict(sorted(expected_filtered_component_topology_signatures.items()))
    assert filtered_summary["arrangement_component_endpoint_count_pair_counts"] == dict(sorted(expected_arrangement_component_endpoint_count_pairs.items()))

    assert set(filtered_summary["verification_status_counts"]) == {"unverified", "verified", "review_required", "retired"}
    assert set(filtered_summary["integrity_status_counts"]) == {"not_linked", "consistent", "issues_found"}
    assert set(filtered_summary["terminal_currency_status_counts"]) == {
        "unverified", "review_required", "retired", "expired", "review_due", "current", "undated"
    }

    invalid_summary_filter = client.get(
        f"{base}/supersession-register-summary",
        params={"terminal_currency_status": "available"},
        headers=api_context["headers"],
    )
    assert invalid_summary_filter.status_code == 422


    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(text("""
                UPDATE safety_emergency_evacuation_arrangement_supersessions
                SET reason = 'rewritten'
                WHERE superseded_arrangement_id = :old_id
            """), {"old_id": old_id})
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text("""
                DELETE FROM safety_emergency_evacuation_arrangement_supersessions
                WHERE superseded_arrangement_id = :old_id
            """), {"old_id": old_id})
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(text("TRUNCATE TABLE safety_emergency_evacuation_arrangement_supersessions"))
        db.rollback()

        invalid_prior_insert = text("""
            INSERT INTO safety_emergency_evacuation_arrangement_supersessions (
                id, company_id, superseded_arrangement_id, replacement_arrangement_id,
                reason, evidence, reference, superseded_at, superseded_by_user_id
            ) VALUES (
                :id, :company_id, :prior_id, :replacement_id,
                'Database guard test', 'Database guard evidence', :reference,
                :superseded_at, :actor_id
            )
        """)
        with pytest.raises(DBAPIError):
            db.execute(invalid_prior_insert, {
                "id": uuid.uuid4(), "company_id": company_id,
                "prior_id": unverified_replacement_id, "replacement_id": third_id,
                "reference": "TEST-INVALID-PRIOR-STATUS",
                "superseded_at": now + timedelta(minutes=5),
                "actor_id": uuid.UUID(api_context["user_id"]),
            })
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(invalid_prior_insert, {
                "id": uuid.uuid4(), "company_id": company_id,
                "prior_id": guard_prior_id, "replacement_id": unverified_replacement_id,
                "reference": "TEST-INVALID-REPLACEMENT-STATUS",
                "superseded_at": now + timedelta(minutes=5),
                "actor_id": uuid.UUID(api_context["user_id"]),
            })
        db.rollback()

        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_supersessions DISABLE TRIGGER USER"))
        db.execute(text("""
            DELETE FROM safety_emergency_evacuation_arrangement_supersessions
            WHERE company_id = :company_id
              AND (superseded_arrangement_id IN (:old_id, :replacement_id, :third_id)
                   OR replacement_arrangement_id IN (:old_id, :replacement_id, :third_id))
        """), {"company_id": company_id, "old_id": created_ids[0], "replacement_id": created_ids[1], "third_id": created_ids[2]})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_supersessions ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events DISABLE TRIGGER USER"))
        db.execute(text("""
            DELETE FROM safety_emergency_evacuation_arrangement_verification_events
            WHERE company_id = :company_id AND arrangement_id IN (:old_id, :replacement_id, :third_id, :guard_prior_id, :unverified_replacement_id)
        """), {"company_id": company_id, "old_id": created_ids[0], "replacement_id": created_ids[1], "third_id": created_ids[2], "guard_prior_id": created_ids[3], "unverified_replacement_id": created_ids[4]})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangement_verification_events ENABLE TRIGGER USER"))
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements DISABLE TRIGGER USER"))
        db.execute(text("""
            DELETE FROM safety_emergency_evacuation_arrangements
            WHERE company_id = :company_id AND id IN (:old_id, :replacement_id, :third_id, :guard_prior_id, :unverified_replacement_id)
        """), {"company_id": company_id, "old_id": created_ids[0], "replacement_id": created_ids[1], "third_id": created_ids[2], "guard_prior_id": created_ids[3], "unverified_replacement_id": created_ids[4]})
        db.execute(text("ALTER TABLE safety_emergency_evacuation_arrangements ENABLE TRIGGER USER"))
        db.commit()



def test_safety_hazard_reporting_api_is_company_scoped_and_supports_filtered_register(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"HAZAPI-{uuid.uuid4().hex[:8].upper()}",
            first_name="Hazard",
            last_name="Reporter",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    created = client.post(base, json={
        "hazard_code": f" haz-api-{uuid.uuid4().hex[:8]} ",
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": " machinery ",
        "severity": "high",
        "description": "  Hydraulic hose is leaking beside the operating area.  ",
        "immediate_action": "  Machine isolated and area kept clear.  ",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    hazard = created.json()
    assert hazard["hazard_code"].startswith("HAZ-API-")
    assert hazard["status"] == "reported"
    assert hazard["category"] == "machinery"
    assert hazard["description"] == "Hydraulic hose is leaking beside the operating area."
    assert hazard["immediate_action"] == "Machine isolated and area kept clear."

    listed = client.get(base, params={"status": "reported", "severity": "high", "category": "machinery"}, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert hazard["id"] in [row["id"] for row in listed.json()]

    fetched = client.get(f"{base}/{hazard['id']}", headers=api_context["headers"])
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["id"] == hazard["id"]

    invalid_range = client.get(base, params={
        "reported_from": (now + timedelta(days=1)).isoformat(),
        "reported_to": now.isoformat(),
    }, headers=api_context["headers"])
    assert invalid_range.status_code == 422, invalid_range.text

    naive_timestamp = client.post(base, json={
        "hazard_code": f"HAZ-NAIVE-{uuid.uuid4().hex[:6]}",
        "reported_at": now.replace(tzinfo=None).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "moderate",
        "description": "A report with an invalid naive timestamp.",
    }, headers=api_context["headers"])
    assert naive_timestamp.status_code == 422, naive_timestamp.text

    with SessionLocal() as db:
        db.execute(delete(SafetyHazard).where(SafetyHazard.company_id == company_id, SafetyHazard.id == uuid.UUID(hazard["id"])))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_hazard_status_lifecycle_is_ordered_and_audited(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=15)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id, company_id=company_id,
            employee_number=f"HAZLIFE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Hazard", last_name="Lifecycle", is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    created = client.post(base, json={
        "hazard_code": f"HAZ-LIFE-{uuid.uuid4().hex[:8]}",
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery", "severity": "high",
        "description": "Hydraulic leak creates a slip and equipment hazard.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    hazard = created.json()
    transition_url = f"{base}/{hazard['id']}/transitions"

    invalid_skip = client.post(transition_url, json={
        "new_status": "closed", "event_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Attempted premature closure.",
    }, headers=api_context["headers"])
    assert invalid_skip.status_code == 409

    missing_resolution = client.post(transition_url, json={
        "new_status": "resolved", "event_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Work area inspected.",
    }, headers=api_context["headers"])
    assert missing_resolution.status_code == 422

    current = hazard
    for status_value, minute, notes, resolution in [
        ("acknowledged", 1, "Supervisor acknowledged the report.", None),
        ("immediate_action", 2, "Machine isolated and area barricaded.", None),
        ("under_assessment", 3, "Cause and exposure assessed.", None),
        ("monitoring", 4, "Controls monitored during the shift.", None),
        ("resolved", 5, "Leak repaired and area made safe.", "Hose replaced and area cleaned; safe condition verified."),
        ("under_assessment", 6, "Follow-up inspection found continuing leakage.", None),
        ("resolved", 7, "Leak repaired again and pressure tested.", "Replacement hose fitted and pressure test passed."),
        ("closed", 8, "Closeout reviewed and accepted.", None),
    ]:
        response = client.post(transition_url, json={
            "new_status": status_value,
            "event_at": (now + timedelta(minutes=minute)).isoformat(),
            "notes": notes, "resolution_notes": resolution,
        }, headers=api_context["headers"])
        assert response.status_code == 200, response.text
        current = response.json()
        assert current["status"] == status_value
        if minute == 6:
            assert current["resolved_at"] is None
            assert current["resolution_notes"] is None
    assert current["resolved_at"] is not None
    assert current["resolution_notes"] == "Replacement hose fitted and pressure test passed."

    with SessionLocal() as db:
        events = db.execute(text("""
            SELECT details FROM audit_logs
            WHERE company_id = :company_id
              AND entity_type = 'safety_hazard'
              AND entity_id = :entity_id
              AND action = 'safety_hazard.status_changed'
            ORDER BY created_at
        """), {"company_id": company_id, "entity_id": str(hazard["id"])}).all()
        assert len(events) == 8
        transition_details = [row[0] for row in events]
        reopened_details = next(
            details for details in transition_details
            if details.get("new_status") == "under_assessment"
            and details.get("previous_status") == "resolved"
        )
        assert datetime.fromisoformat(
            reopened_details["previous_resolution"]["resolved_at"]
        ) == now + timedelta(minutes=5)
        assert reopened_details["previous_resolution"]["resolution_notes"] == (
            "Hose replaced and area cleaned; safe condition verified."
        )
        db.execute(delete(SafetyHazard).where(SafetyHazard.id == uuid.UUID(hazard["id"]), SafetyHazard.company_id == company_id))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()



def test_safety_hazard_status_lifecycle_requires_valid_transitions_and_resolution_evidence(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(minutes=15)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"HAZLIFE-{uuid.uuid4().hex[:8].upper()}",
            first_name="Hazard",
            last_name="Lifecycle",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    created = client.post(base, json={
        "hazard_code": f"HAZ-LIFE-{uuid.uuid4().hex[:8]}",
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "high",
        "description": "A hydraulic hose is leaking near an active work area.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    hazard_id = created.json()["id"]
    transition_url = f"{base}/{hazard_id}/status"

    direct_close = client.post(transition_url, json={
        "status": "closed",
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Attempted premature closure.",
    }, headers=api_context["headers"])
    assert direct_close.status_code == 409, direct_close.text

    acknowledged = client.post(transition_url, json={
        "status": "acknowledged",
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "notes": "Supervisor has reviewed the report.",
    }, headers=api_context["headers"])
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["status"] == "acknowledged"

    assigned_without_owner = client.post(transition_url, json={
        "status": "action_assigned",
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "notes": "Assign corrective action.",
    }, headers=api_context["headers"])
    assert assigned_without_owner.status_code == 422, assigned_without_owner.text

    assessed = client.post(transition_url, json={
        "status": "under_assessment",
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "notes": "Site inspection and risk assessment commenced.",
    }, headers=api_context["headers"])
    assert assessed.status_code == 200, assessed.text

    resolved_without_notes = client.post(transition_url, json={
        "status": "resolved",
        "event_at": (now + timedelta(minutes=5)).isoformat(),
        "notes": "   ",
    }, headers=api_context["headers"])
    assert resolved_without_notes.status_code == 422, resolved_without_notes.text

    resolved = client.post(transition_url, json={
        "status": "resolved",
        "event_at": (now + timedelta(minutes=6)).isoformat(),
        "notes": "Hose replaced, pressure tested and work area inspected.",
    }, headers=api_context["headers"])
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_at"] is not None
    assert resolved.json()["resolution_notes"] == "Hose replaced, pressure tested and work area inspected."

    reopened = client.post(transition_url, json={
        "status": "under_assessment",
        "event_at": (now + timedelta(minutes=7)).isoformat(),
        "notes": "Follow-up inspection identified continuing leakage.",
    }, headers=api_context["headers"])
    assert reopened.status_code == 200, reopened.text
    assert reopened.json()["status"] == "under_assessment"
    assert reopened.json()["resolved_at"] is None
    assert reopened.json()["resolution_notes"] is None

    history = client.get(
        f"{base}/{hazard_id}/status-history",
        headers=api_context["headers"],
    )
    assert history.status_code == 200, history.text
    history_rows = history.json()
    assert [row["new_status"] for row in history_rows] == [
        "acknowledged", "under_assessment", "resolved", "under_assessment"
    ]
    assert [row["previous_status"] for row in history_rows] == [
        "reported", "acknowledged", "under_assessment", "resolved"
    ]
    assert [row["notes"] for row in history_rows][-1] == (
        "Follow-up inspection identified continuing leakage."
    )
    assert history_rows[-1]["previous_resolution"]["resolution_notes"] == (
        "Hose replaced, pressure tested and work area inspected."
    )
    assert all(row["actor_user_id"] for row in history_rows)
    assert all(row["recorded_at"] for row in history_rows)

    limited_history = client.get(
        f"{base}/{hazard_id}/status-history?limit=2&offset=1",
        headers=api_context["headers"],
    )
    assert limited_history.status_code == 200, limited_history.text
    assert [row["new_status"] for row in limited_history.json()] == [
        "under_assessment", "resolved"
    ]

    with SessionLocal() as db:
        db.execute(delete(SafetyHazard).where(SafetyHazard.company_id == company_id, SafetyHazard.id == uuid.UUID(hazard_id)))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_hazard_assignments_are_company_scoped_chronological_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_one_id, employee_two_id = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add_all([
            Employee(
                id=employee_one_id, company_id=company_id,
                employee_number=f"HAZASG-{uuid.uuid4().hex[:8].upper()}",
                first_name="Initial", last_name="Assignee", is_active=True,
                employment_legacy_compatibility=True,
            ),
            Employee(
                id=employee_two_id, company_id=company_id,
                employee_number=f"HAZASG-{uuid.uuid4().hex[:8].upper()}",
                first_name="Replacement", last_name="Assignee", is_active=True,
                employment_legacy_compatibility=True,
            ),
        ])
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    created = client.post(base, json={
        "hazard_code": f"HAZ-ASG-{uuid.uuid4().hex[:8]}",
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_one_id),
        "assigned_to_employee_id": str(employee_one_id),
        "category": "machinery",
        "severity": "high",
        "description": "A damaged machine guard leaves a moving part exposed.",
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    hazard_id = created.json()["id"]
    assignment_url = f"{base}/{hazard_id}/assignments"

    initial = client.get(assignment_url, headers=api_context["headers"])
    assert initial.status_code == 200, initial.text
    assert len(initial.json()) == 1
    assert initial.json()[0]["previous_employee_id"] is None
    assert initial.json()[0]["new_employee_id"] == str(employee_one_id)

    reassigned = client.post(assignment_url, json={
        "assigned_to_employee_id": str(employee_two_id),
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "Responsibility transferred to the workshop supervisor.",
    }, headers=api_context["headers"])
    assert reassigned.status_code == 201, reassigned.text
    assert reassigned.json()["previous_employee_id"] == str(employee_one_id)
    assert reassigned.json()["new_employee_id"] == str(employee_two_id)

    stale = client.post(assignment_url, json={
        "assigned_to_employee_id": str(employee_one_id),
        "event_at": (now + timedelta(minutes=1)).isoformat(),
        "notes": "A stale assignment event must be rejected.",
    }, headers=api_context["headers"])
    assert stale.status_code == 422, stale.text

    unassigned = client.post(assignment_url, json={
        "assigned_to_employee_id": None,
        "event_at": (now + timedelta(minutes=2)).isoformat(),
        "notes": "Responsibility removed pending a formal action owner.",
    }, headers=api_context["headers"])
    assert unassigned.status_code == 201, unassigned.text
    assert unassigned.json()["previous_employee_id"] == str(employee_two_id)
    assert unassigned.json()["new_employee_id"] is None

    assessed = client.post(f"{base}/{hazard_id}/status", json={
        "status": "under_assessment",
        "event_at": (now + timedelta(minutes=2, seconds=30)).isoformat(),
        "notes": "The reported hazard is being assessed before corrective action is assigned.",
    }, headers=api_context["headers"])
    assert assessed.status_code == 200, assessed.text

    assigned_status = client.post(f"{base}/{hazard_id}/status", json={
        "status": "action_assigned",
        "assigned_to_employee_id": str(employee_two_id),
        "event_at": (now + timedelta(minutes=3)).isoformat(),
        "notes": "Corrective action assigned to the workshop supervisor.",
    }, headers=api_context["headers"])
    assert assigned_status.status_code == 200, assigned_status.text

    prohibited_unassign = client.post(assignment_url, json={
        "assigned_to_employee_id": None,
        "event_at": (now + timedelta(minutes=4)).isoformat(),
        "notes": "Cannot remove the owner of an assigned action.",
    }, headers=api_context["headers"])
    assert prohibited_unassign.status_code == 409, prohibited_unassign.text

    history = client.get(assignment_url, headers=api_context["headers"])
    assert history.status_code == 200, history.text
    rows = history.json()
    assert len(rows) == 4
    assert [row["new_employee_id"] for row in rows] == [
        str(employee_one_id), str(employee_two_id), None, str(employee_two_id)
    ]
    assert all(row["recorded_by_user_id"] for row in rows)

    paged = client.get(f"{assignment_url}?limit=2&offset=1", headers=api_context["headers"])
    assert paged.status_code == 200, paged.text
    assert [row["new_employee_id"] for row in paged.json()] == [str(employee_two_id), None]

    with SessionLocal() as db:
        event_id = uuid.UUID(rows[0]["id"])
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_hazard_assignment_events SET details = 'rewritten' WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()
        with pytest.raises(DBAPIError):
            db.execute(
                text("DELETE FROM safety_hazard_assignment_events WHERE id = :id"),
                {"id": event_id},
            )
            db.flush()
        db.rollback()
        db.execute(text("ALTER TABLE safety_hazard_assignment_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyHazardAssignmentEvent).where(
            SafetyHazardAssignmentEvent.company_id == company_id,
            SafetyHazardAssignmentEvent.hazard_id == uuid.UUID(hazard_id),
        ))
        db.execute(delete(SafetyHazard).where(
            SafetyHazard.company_id == company_id,
            SafetyHazard.id == uuid.UUID(hazard_id),
        ))
        db.execute(text("ALTER TABLE safety_hazard_assignment_events ENABLE TRIGGER USER"))
        db.execute(delete(Employee).where(
            Employee.company_id == company_id,
            Employee.id.in_([employee_one_id, employee_two_id]),
        ))
        db.commit()


def test_safety_hazard_risk_assessments_are_scoped_chronological_and_append_only(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"RISK-{uuid.uuid4().hex[:10].upper()}",
            first_name="Risk",
            last_name="Assessor",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    hazard_response = client.post(base, json={
        "hazard_code": f"HAZ-RISK-{uuid.uuid4().hex[:8].upper()}",
        "reported_at": now.isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "workplace",
        "severity": "high",
        "description": "Risk assessment history regression hazard.",
    }, headers=api_context["headers"])
    assert hazard_response.status_code == 201, hazard_response.text
    hazard_id = uuid.UUID(hazard_response.json()["id"])

    assessment_payload = {
        "assessed_by_employee_id": str(employee_id),
        "assessed_at": (now + timedelta(minutes=5)).isoformat(),
        "inherent_likelihood": 4,
        "inherent_consequence": 5,
        "controls_considered": "Area isolated and equipment locked out.",
        "residual_likelihood": 2,
        "residual_consequence": 5,
        "assessment_notes": "Residual consequence remains serious if controls fail.",
        "review_due_at": (now + timedelta(days=7)).isoformat(),
    }
    assessment_url = f"{base}/{hazard_id}/risk-assessments"
    future_assessment = dict(assessment_payload)
    future_assessment["assessed_at"] = (now + timedelta(minutes=10)).isoformat()
    future_assessment["review_due_at"] = (now + timedelta(days=17)).isoformat()
    future_rejected = client.post(
        assessment_url, json=future_assessment, headers=api_context["headers"]
    )
    assert future_rejected.status_code == 422, future_rejected.text

    created = client.post(assessment_url, json=assessment_payload, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    assessment_id = uuid.UUID(created.json()["id"])
    assert created.json()["inherent_likelihood"] == 4
    assert created.json()["residual_likelihood"] == 2

    history = client.get(assessment_url, headers=api_context["headers"])
    assert history.status_code == 200, history.text
    assert [item["id"] for item in history.json()] == [str(assessment_id)]

    earlier = dict(assessment_payload)
    earlier["assessed_at"] = now.isoformat()
    rejected = client.post(assessment_url, json=earlier, headers=api_context["headers"])
    assert rejected.status_code == 422, rejected.text

    with SessionLocal() as db:
        with pytest.raises(DBAPIError):
            db.execute(
                text("UPDATE safety_hazard_risk_assessment_events SET assessment_notes = 'rewritten' WHERE id = :id"),
                {"id": assessment_id},
            )
            db.flush()
        db.rollback()
        # The database trigger remains active for application writes; test teardown
        # alone bypasses it to remove this isolated append-only history row.
        db.execute(text("ALTER TABLE safety_hazard_risk_assessment_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyHazardRiskAssessmentEvent).where(
            SafetyHazardRiskAssessmentEvent.company_id == company_id,
            SafetyHazardRiskAssessmentEvent.hazard_id == hazard_id,
        ))
        db.execute(text("ALTER TABLE safety_hazard_risk_assessment_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyHazard).where(
            SafetyHazard.id == hazard_id,
            SafetyHazard.company_id == company_id,
        ))
        db.execute(delete(Employee).where(Employee.id == employee_id, Employee.company_id == company_id))
        db.commit()


def test_safety_hazard_overdue_risk_register_uses_latest_assessment_per_open_hazard(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"RISKDUE-{uuid.uuid4().hex[:10].upper()}",
            first_name="Risk",
            last_name="Reviewer",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    base = f"/api/v1/companies/{company_id}/safety/hazards"
    hazard_response = client.post(base, json={
        "hazard_code": f"HAZ-DUE-{uuid.uuid4().hex[:8].upper()}",
        "reported_at": (now - timedelta(days=40)).isoformat(),
        "reported_by_employee_id": str(employee_id),
        "category": "machinery",
        "severity": "high",
        "description": "Overdue risk review register regression hazard.",
    }, headers=api_context["headers"])
    assert hazard_response.status_code == 201, hazard_response.text
    hazard_id = uuid.UUID(hazard_response.json()["id"])

    assessment_url = f"{base}/{hazard_id}/risk-assessments"
    common = {
        "assessed_by_employee_id": str(employee_id),
        "inherent_likelihood": 4,
        "inherent_consequence": 4,
        "controls_considered": "Guard inspected and work area isolated.",
        "residual_likelihood": 2,
        "residual_consequence": 4,
        "assessment_notes": "Residual risk remains subject to periodic review.",
    }
    first = {
        **common,
        "assessed_at": (now - timedelta(days=30)).isoformat(),
        "review_due_at": (now - timedelta(days=20)).isoformat(),
    }
    second = {
        **common,
        "assessed_at": (now - timedelta(days=10)).isoformat(),
        "review_due_at": (now - timedelta(days=2)).isoformat(),
    }
    for payload in (first, second):
        response = client.post(assessment_url, json=payload, headers=api_context["headers"])
        assert response.status_code == 201, response.text
    latest_id = response.json()["id"]

    register = client.get(
        f"{base}/risk-assessments/overdue?as_of={now.isoformat().replace('+', '%2B')}",
        headers=api_context["headers"],
    )
    assert register.status_code == 200, register.text
    assert [row["id"] for row in register.json()] == [latest_id]
    returned_due_at = datetime.fromisoformat(register.json()[0]["review_due_at"])
    expected_due_at = datetime.fromisoformat(second["review_due_at"])
    assert returned_due_at == expected_due_at

    invalid_timezone = client.get(
        f"{base}/risk-assessments/overdue?as_of=2026-12-31T12:00:00",
        headers=api_context["headers"],
    )
    assert invalid_timezone.status_code == 422, invalid_timezone.text

    with SessionLocal() as db:
        db.execute(text("ALTER TABLE safety_hazard_risk_assessment_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyHazardRiskAssessmentEvent).where(
            SafetyHazardRiskAssessmentEvent.company_id == company_id,
            SafetyHazardRiskAssessmentEvent.hazard_id == hazard_id,
        ))
        db.execute(text("ALTER TABLE safety_hazard_risk_assessment_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyHazard).where(
            SafetyHazard.id == hazard_id,
            SafetyHazard.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()



def _create_independent_safety_approver(api_context):
    from app.models import AuthSession, CompanyMembership, MembershipRole, User
    from app.security import hash_password

    company_id = uuid.UUID(api_context["company"]["id"])
    username = f"safety-approver-{uuid.uuid4().hex[:12]}"
    password = "Safety-Approver-Test-2027!"
    with SessionLocal() as db:
        user = User(
            username=username,
            email=f"{username}@example.test",
            password_hash=hash_password(password),
            is_active=True,
        )
        db.add(user)
        db.flush()
        membership = CompanyMembership(
            user_id=user.id,
            company_id=company_id,
            is_active=True,
        )
        db.add(membership)
        db.flush()
        db.add(MembershipRole(
            membership_id=membership.id,
            company_id=company_id,
            role_id=uuid.UUID(api_context["role_id"]),
            scope_type="company",
        ))
        user_id = user.id
        membership_id = membership.id
        db.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": username, "password": password},
    )
    assert login.status_code == 200, login.text
    return {
        "user_id": str(user_id),
        "membership_id": str(membership_id),
        "headers": {"Authorization": f"Bearer {login.json()['access_token']}"},
    }


def _delete_independent_safety_approver(approver):
    from app.models import AuthSession, AuditLog, CompanyMembership, MembershipRole, User

    user_id = uuid.UUID(approver["user_id"])
    membership_id = uuid.UUID(approver["membership_id"])
    with SessionLocal() as db:
        db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
        db.execute(delete(MembershipRole).where(MembershipRole.membership_id == membership_id))
        db.execute(delete(CompanyMembership).where(CompanyMembership.id == membership_id))
        db.execute(delete(User).where(User.id == user_id))
        db.commit()


def test_safety_stop_work_action_requires_management_approval_before_resumption(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_ids = [uuid.uuid4(), uuid.uuid4()]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        for index, employee_id in enumerate(employee_ids):
            db.add(Employee(
                id=employee_id,
                company_id=company_id,
                employee_number=f"STOP-{uuid.uuid4().hex[:8].upper()}",
                first_name="Stop",
                last_name=f"Worker{index}",
                is_active=True,
                employment_legacy_compatibility=True,
            ))
        db.commit()

    approver = _create_independent_safety_approver(api_context)
    approver["company_id"] = str(company_id)
    base = f"/api/v1/companies/{company_id}/safety/stop-work-actions"
    created = client.post(base, json={
        "action_code": f"SW-{uuid.uuid4().hex[:10]}",
        "stopped_by_employee_id": str(employee_ids[0]),
        "stopped_at": now.isoformat(),
        "scope_type": "employee",
        "reason": "Unsafe work condition requires immediate cessation.",
        "protective_measures": "Area isolated pending inspection.",
        "management_approval_required": True,
        "targets": [{"target_type": "employee", "target_id": str(employee_ids[0])}],
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    action_id = uuid.UUID(created.json()["id"])
    assert created.json()["status"] == "active"
    assert created.json()["targets"][0]["employee_id"] == str(employee_ids[0])

    resume_payload = {
        "resumed_by_employee_id": str(employee_ids[1]),
        "resumed_at": (now + timedelta(minutes=2)).isoformat(),
        "resume_notes": "Inspection completed and safe conditions restored.",
    }
    blocked = client.post(f"{base}/{action_id}/resume", json=resume_payload, headers=api_context["headers"])
    assert blocked.status_code == 409, blocked.text

    self_approval = client.post(
        f"{base}/{action_id}/management-approval",
        params={"approved_at": (now + timedelta(minutes=1)).isoformat()},
        headers=api_context["headers"],
    )
    assert self_approval.status_code == 409, self_approval.text

    future_approval = client.post(
        f"{base}/{action_id}/management-approval",
        params={"approved_at": (now + timedelta(minutes=10)).isoformat()},
        headers=approver["headers"],
    )
    assert future_approval.status_code == 422, future_approval.text

    approval_started_at = datetime.now(timezone.utc)
    approved = client.post(
        f"{base}/{action_id}/management-approval",
        params={"approved_at": (now + timedelta(minutes=1)).isoformat()},
        headers=approver["headers"],
    )
    approval_finished_at = datetime.now(timezone.utc)
    assert approved.status_code == 200, approved.text
    assert approved.json()["management_approved_by_user_id"] == approver["user_id"]
    recorded_approval_at = datetime.fromisoformat(approved.json()["management_approved_at"])
    assert approval_started_at <= recorded_approval_at <= approval_finished_at

    resumed = client.post(f"{base}/{action_id}/resume", json=resume_payload, headers=api_context["headers"])
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["status"] == "resumed"
    assert resumed.json()["resumed_by_employee_id"] == str(employee_ids[1])

    listed = client.get(base, params={"status": "resumed"}, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == str(action_id) for item in listed.json())

    with SessionLocal() as db:
        db.execute(delete(SafetyStopWorkTarget).where(
            SafetyStopWorkTarget.company_id == company_id,
            SafetyStopWorkTarget.stop_work_action_id == action_id,
        ))
        db.execute(delete(SafetyStopWorkAction).where(
            SafetyStopWorkAction.company_id == company_id,
            SafetyStopWorkAction.id == action_id,
        ))
        db.execute(delete(Employee).where(Employee.company_id == company_id, Employee.id.in_(employee_ids)))
        db.commit()
    _delete_independent_safety_approver(approver)



def test_safety_operational_restriction_requires_management_approval_before_clearance(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    employee_id = uuid.uuid4()
    now = datetime.now(timezone.utc).replace(microsecond=0)
    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"RESTRICT-{uuid.uuid4().hex[:10].upper()}",
            first_name="Restriction",
            last_name="Subject",
            is_active=True,
            employment_legacy_compatibility=True,
        ))
        db.commit()

    approver = _create_independent_safety_approver(api_context)
    approver["company_id"] = str(company_id)
    base = f"/api/v1/companies/{company_id}/safety/operational-restrictions"
    created = client.post(base, json={
        "restriction_code": f"OR-{uuid.uuid4().hex[:10]}",
        "restriction_type": "employee_task_restricted",
        "severity": "high",
        "management_approval_required": True,
        "reason": "Employee must not undertake the identified safety-critical task pending clearance.",
        "scope_code": "TASK-EXCAVATION",
        "controls": "Assign alternative duties until management review.",
        "imposed_at": now.isoformat(),
        "review_due_at": (now + timedelta(days=2)).isoformat(),
        "imposed_by_employee_id": str(employee_id),
        "targets": [{"target_type": "employee", "target_id": str(employee_id)}],
    }, headers=api_context["headers"])
    assert created.status_code == 201, created.text
    restriction_id = uuid.UUID(created.json()["id"])
    assert created.json()["status"] == "active"
    assert created.json()["targets"][0]["employee_id"] == str(employee_id)

    clear_payload = {
        "cleared_at": (now + timedelta(minutes=2)).isoformat(),
        "clearance_notes": "The work restriction has been reviewed and the required controls verified.",
    }
    blocked = client.post(f"{base}/{restriction_id}/clear", json=clear_payload, headers=api_context["headers"])
    assert blocked.status_code == 409, blocked.text
    unapproved_clearance = client.post(
        f"{base}/{restriction_id}/clear",
        json=clear_payload,
        headers=approver["headers"],
    )
    assert unapproved_clearance.status_code == 409, unapproved_clearance.text

    self_approval = client.post(
        f"{base}/{restriction_id}/management-approval",
        json={"approved_at": (now + timedelta(minutes=1)).isoformat()},
        headers=api_context["headers"],
    )
    assert self_approval.status_code == 409, self_approval.text

    future_approval = client.post(
        f"{base}/{restriction_id}/management-approval",
        json={"approved_at": (now + timedelta(minutes=10)).isoformat()},
        headers=approver["headers"],
    )
    assert future_approval.status_code == 422, future_approval.text

    approval_started_at = datetime.now(timezone.utc)
    approved = client.post(
        f"{base}/{restriction_id}/management-approval",
        json={"approved_at": (now + timedelta(minutes=1)).isoformat()},
        headers=approver["headers"],
    )
    approval_finished_at = datetime.now(timezone.utc)
    assert approved.status_code == 200, approved.text
    assert approved.json()["management_approved_by_user_id"] == approver["user_id"]
    recorded_approval_at = datetime.fromisoformat(approved.json()["management_approved_at"])
    assert approval_started_at <= recorded_approval_at <= approval_finished_at

    future_clearance = client.post(
        f"{base}/{restriction_id}/clear",
        json={
            **clear_payload,
            "cleared_at": (now + timedelta(minutes=10)).isoformat(),
        },
        headers=approver["headers"],
    )
    assert future_clearance.status_code == 422, future_clearance.text

    clearance_started_at = datetime.now(timezone.utc)
    cleared = client.post(f"{base}/{restriction_id}/clear", json=clear_payload, headers=approver["headers"])
    clearance_finished_at = datetime.now(timezone.utc)
    assert cleared.status_code == 200, cleared.text
    recorded_clearance_at = datetime.fromisoformat(cleared.json()["cleared_at"])
    assert clearance_started_at <= recorded_clearance_at <= clearance_finished_at
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["status"] == "cleared"
    assert cleared.json()["cleared_by_user_id"] == approver["user_id"]

    listed = client.get(base, params={"status": "cleared", "severity": "high"}, headers=api_context["headers"])
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == str(restriction_id) for item in listed.json())

    with SessionLocal() as db:
        db.execute(delete(SafetyRestrictionTarget).where(
            SafetyRestrictionTarget.company_id == company_id,
            SafetyRestrictionTarget.restriction_id == restriction_id,
        ))
        db.execute(delete(SafetyOperationalRestriction).where(
            SafetyOperationalRestriction.company_id == company_id,
            SafetyOperationalRestriction.id == restriction_id,
        ))
        db.execute(delete(Employee).where(Employee.company_id == company_id, Employee.id == employee_id))
        db.commit()
    _delete_independent_safety_approver(approver)


def test_safety_incident_database_accepts_every_supported_event_type(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    employee_id = uuid.uuid4()
    incident_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        employee = Employee(
            id=employee_id,
            company_id=company_id,
            employee_number=f"EVENT-{uuid.uuid4().hex[:10].upper()}",
            first_name="Event",
            last_name="Type",
            is_active=True,
            employment_legacy_compatibility=True,
        )
        db.add(employee)
        db.flush()

        db.add(SafetyIncident(
            id=incident_id,
            company_id=company_id,
            incident_code=f"INC-EVENT-{uuid.uuid4().hex[:10].upper()}",
            occurred_at=now,
            reported_at=now,
            reported_by_employee_id=employee_id,
            category="workplace",
            severity="moderate",
            status="reported",
            description="A test incident for event-type constraint parity.",
            created_by_user_id=user_id,
        ))
        db.flush()

        db.add_all([
            SafetyIncidentEvent(
                company_id=company_id,
                incident_id=incident_id,
                event_type=event_type,
                event_at=now + timedelta(seconds=index),
                recorded_by_user_id=user_id,
                details=f"Supported event type test: {event_type}",
            )
            for index, event_type in enumerate(SAFETY_INCIDENT_EVENT_TYPES)
        ])
        db.commit()

        persisted_count = db.scalar(
            select(func.count()).select_from(SafetyIncidentEvent).where(
                SafetyIncidentEvent.company_id == company_id,
                SafetyIncidentEvent.incident_id == incident_id,
            )
        )
        assert persisted_count == len(SAFETY_INCIDENT_EVENT_TYPES)

        db.execute(text("ALTER TABLE safety_incident_events DISABLE TRIGGER USER"))
        db.execute(delete(SafetyIncidentEvent).where(
            SafetyIncidentEvent.company_id == company_id,
            SafetyIncidentEvent.incident_id == incident_id,
        ))
        db.execute(text("ALTER TABLE safety_incident_events ENABLE TRIGGER USER"))
        db.execute(delete(SafetyIncident).where(
            SafetyIncident.id == incident_id,
            SafetyIncident.company_id == company_id,
        ))
        db.execute(delete(Employee).where(
            Employee.id == employee_id,
            Employee.company_id == company_id,
        ))
        db.commit()

def test_safety_event_time_guard_covers_incident_and_hazard_mutations():
    from inspect import getsource

    from app.api import safety_incidents as safety_api

    guarded_routes = (
        "create_safety_incident",
        "assign_safety_incident",
        "record_safety_incident_evacuation_activation",
        "transition_safety_incident",
        "create_safety_incident_action",
        "reassign_safety_incident_action",
        "create_safety_incident_finding",
        "supersede_safety_incident_finding",
        "create_safety_hazard",
        "transition_safety_hazard",
        "change_safety_hazard_status",
        "change_safety_hazard_assignment",
    )
    for route_name in guarded_routes:
        route = getattr(safety_api, route_name)
        assert "require_safety_event_time_not_future" in getsource(route), route_name

