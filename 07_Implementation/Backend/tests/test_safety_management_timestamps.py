import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

pytest_plugins = ("test_api",)

from test_api import client

from app.database import SessionLocal
from app.models import AuditLog, Employee


def test_safety_management_approval_and_clearance_use_server_time(api_context):
    company_id = api_context["company"]["id"]
    employee_id = uuid.uuid4()
    before = datetime.now(timezone.utc)

    with SessionLocal() as db:
        db.add(Employee(
            id=employee_id,
            company_id=uuid.UUID(company_id),
            employee_number=f"SAFE-{uuid.uuid4().hex[:10].upper()}",
            first_name="Safety",
            last_name="Manager",
            is_active=True,
        ))
        db.commit()

    headers = api_context["headers"]
    future_claim = (before + timedelta(days=365)).isoformat()
    stopped_at = (before - timedelta(minutes=10)).isoformat()

    stop_work = client.post(
        f"/api/v1/companies/{company_id}/safety/stop-work-actions",
        json={
            "action_code": f"SW-{uuid.uuid4().hex[:10].upper()}",
            "stopped_by_employee_id": str(employee_id),
            "stopped_at": stopped_at,
            "scope_type": "other",
            "reason": "Test stop-work action for server timestamp verification.",
            "management_approval_required": True,
            "targets": [],
        },
        headers=headers,
    )
    assert stop_work.status_code == 201, stop_work.text

    stop_approval_url = f"/api/v1/companies/{company_id}/safety/stop-work-actions/{stop_work.json()['id']}/management-approval"
    rejected_stop_time = client.post(
        stop_approval_url,
        params={"approved_at": future_claim},
        headers=headers,
    )
    assert rejected_stop_time.status_code == 422, rejected_stop_time.text
    stop_approval = client.post(stop_approval_url, headers=headers)
    assert stop_approval.status_code == 200, stop_approval.text
    stop_approved_at = datetime.fromisoformat(stop_approval.json()["management_approved_at"])
    assert before <= stop_approved_at <= datetime.now(timezone.utc) + timedelta(seconds=5)

    with SessionLocal() as db:
        stop_audit = db.scalar(select(AuditLog).where(
            AuditLog.action == "safety_stop_work.resumption_approved",
            AuditLog.entity_id == stop_work.json()["id"],
        ))
        assert stop_audit is not None
        assert datetime.fromisoformat(stop_audit.details["approved_at"]) == stop_approved_at

    restriction = client.post(
        f"/api/v1/companies/{company_id}/safety/operational-restrictions",
        json={
            "restriction_code": f"OR-{uuid.uuid4().hex[:10].upper()}",
            "restriction_type": "employee_task_restricted",
            "severity": "high",
            "management_approval_required": True,
            "reason": "Test restriction for server timestamp verification.",
            "imposed_at": stopped_at,
            "imposed_by_employee_id": str(employee_id),
            "targets": [{"target_type": "employee", "target_id": str(employee_id)}],
        },
        headers=headers,
    )
    assert restriction.status_code == 201, restriction.text

    restriction_id = restriction.json()["id"]
    restriction_approval_url = f"/api/v1/companies/{company_id}/safety/operational-restrictions/{restriction_id}/management-approval"
    rejected_restriction_time = client.post(
        restriction_approval_url,
        json={"approved_at": future_claim},
        headers=headers,
    )
    assert rejected_restriction_time.status_code == 422, rejected_restriction_time.text
    restriction_approval = client.post(
        restriction_approval_url,
        json={},
        headers=headers,
    )
    assert restriction_approval.status_code == 200, restriction_approval.text
    restriction_approved_at = datetime.fromisoformat(
        restriction_approval.json()["management_approved_at"]
    )
    assert before <= restriction_approved_at <= datetime.now(timezone.utc) + timedelta(seconds=5)

    with SessionLocal() as db:
        restriction_audit = db.scalar(select(AuditLog).where(
            AuditLog.action == "safety_operational_restriction.clearance_approved",
            AuditLog.entity_id == restriction_id,
        ))
        assert restriction_audit is not None
        assert datetime.fromisoformat(restriction_audit.details["approved_at"]) == restriction_approved_at

    clearance_url = f"/api/v1/companies/{company_id}/safety/operational-restrictions/{restriction_id}/clear"
    rejected_clearance_time = client.post(
        clearance_url,
        json={
            "cleared_at": future_claim,
            "clearance_notes": "The test restriction controls were checked and verified.",
        },
        headers=headers,
    )
    assert rejected_clearance_time.status_code == 422, rejected_clearance_time.text
    cleared = client.post(
        clearance_url,
        json={"clearance_notes": "The test restriction controls were checked and verified."},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    cleared_at = datetime.fromisoformat(cleared.json()["cleared_at"])
    assert before <= cleared_at <= datetime.now(timezone.utc) + timedelta(seconds=5)

    with SessionLocal() as db:
        clearance_audit = db.scalar(select(AuditLog).where(
            AuditLog.action == "safety_operational_restriction.cleared",
            AuditLog.entity_id == restriction_id,
        ))
        assert clearance_audit is not None
        assert datetime.fromisoformat(clearance_audit.details["cleared_at"]) == cleared_at
