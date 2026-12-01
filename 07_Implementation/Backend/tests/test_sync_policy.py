import uuid
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.access_control_catalogue import PERMISSIONS
from app.schemas.sync import SyncChangeSubmission
from app.models import Employee, Project
from app.services.sync_delivery import (
    build_android_delivery_statement,
    serialize_sync_entity,
)
from app.sync_policy import (
    SYNC_ENTITY_POLICIES,
    get_sync_entity_policy,
    get_sync_write_permission,
    validate_sync_payload,
)


def _submission(**overrides):
    data = {
        "change_id": str(uuid.uuid4()),
        "entity_type": "employee",
        "entity_id": str(uuid.uuid4()),
        "operation_type": "update",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "base_revision": 1,
        "payload": {"first_name": "Solomon"},
    }
    data.update(overrides)
    return data


def test_every_sync_policy_permission_exists_in_catalogue():
    for policy in SYNC_ENTITY_POLICIES.values():
        assert policy.delivery_permission in PERMISSIONS
        assert policy.read_permission in PERMISSIONS
        for permission in (
            policy.create_permission,
            policy.update_permission,
            policy.delete_permission,
        ):
            if permission is not None:
                assert permission in PERMISSIONS


def test_android_delivery_is_disabled_for_every_initial_entity_policy():
    assert SYNC_ENTITY_POLICIES
    assert all(not policy.android_enabled for policy in SYNC_ENTITY_POLICIES.values())


def test_sync_entity_type_normalisation_and_unknown_type_fail_closed():
    assert get_sync_entity_policy(" Employee ").entity_type == "employee"
    with pytest.raises(ValueError, match="no registered delivery policy"):
        get_sync_entity_policy("payroll_rate")


def test_operation_permissions_are_explicit_and_unsupported_delete_is_denied():
    assert get_sync_write_permission("employee", "update") == "employees.update"
    assert get_sync_write_permission("project", "create") == "projects.manage"
    with pytest.raises(ValueError, match="not supported"):
        get_sync_write_permission("employee", "delete")


def test_employee_payload_allows_only_the_explicit_projection_fields():
    payload = {"first_name": "Solomon", "preferred_name": "Sol"}
    assert validate_sync_payload("employee", "update", payload) is payload


@pytest.mark.parametrize(
    "payload",
    [
        {"first_name": "Solomon", "tin": "restricted"},
        {"first_name": "Solomon", "npf_number": "restricted"},
        {"first_name": "Solomon", "medical_notes": "restricted"},
        {"first_name": "Solomon", "pay_rate": "100.00"},
        {"first_name": "Solomon", "nested": {"unexpected": True}},
        {"first_name": "Solomon", "items": ["unexpected"]},
    ],
)
def test_employee_payload_rejects_sensitive_unknown_and_nested_fields(payload):
    with pytest.raises(ValueError):
        validate_sync_payload("employee", "update", payload)


def test_project_payload_uses_a_separate_allowlist():
    assert validate_sync_payload(
        "project", "update", {"name": "Camp road works", "priority": "high"}
    ) == {"name": "Camp road works", "priority": "high"}
    with pytest.raises(ValueError, match="not approved"):
        validate_sync_payload("project", "update", {"name": "Project", "budget": "1"})


def test_delete_payload_is_limited_to_the_tombstone_marker():
    assert validate_sync_payload("project", "delete", {"deleted": True}) == {
        "deleted": True
    }
    with pytest.raises(ValueError, match="deleted marker"):
        validate_sync_payload("project", "delete", {"name": "Still has data"})


def test_inbound_schema_rejects_unknown_entity_and_sensitive_payload_field():
    with pytest.raises(ValidationError, match="no registered delivery policy"):
        SyncChangeSubmission(**_submission(entity_type="medical_record"))

    with pytest.raises(ValidationError, match="not approved"):
        SyncChangeSubmission(**_submission(payload={
            "first_name": "Solomon",
            "tin": "restricted",
        }))


def test_inbound_schema_accepts_only_registered_safe_employee_projection():
    change = SyncChangeSubmission(**_submission())
    assert change.entity_type == "employee"
    assert change.payload == {"first_name": "Solomon"}


def test_sync_payload_rejects_empty_objects_non_string_keys_and_null_characters():
    with pytest.raises(ValueError, match="at least one approved field"):
        validate_sync_payload("employee", "update", {})
    with pytest.raises(ValueError, match="field names must be strings"):
        validate_sync_payload("employee", "update", {1: "invalid"})
    with pytest.raises(ValueError, match="null characters"):
        validate_sync_payload("employee", "update", {"first_name": "Bad\x00Name"})


def test_employee_delivery_serializer_is_an_explicit_safe_projection():
    employee = Employee(
        id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        employee_number="LAB001",
        first_name="Solomon",
        middle_name="Sensitive Middle Name",
        last_name="Worker",
        preferred_name="Sol",
        is_active=True,
    )
    payload = serialize_sync_entity("employee", employee)

    assert set(payload) == SYNC_ENTITY_POLICIES["employee"].delivery_fields
    assert payload["employee_number"] == "LAB001"
    assert "middle_name" not in payload
    assert "company_id" in payload


def test_project_delivery_serializer_is_explicit_and_json_compatible():
    project = Project(
        id=uuid.uuid4(),
        company_id=uuid.uuid4(),
        code="ROAD-01",
        name="Camp access road",
        description="Road works",
        start_date=date(2026, 12, 1),
        end_date=None,
        status="planned",
        priority="high",
        is_active=True,
    )
    payload = serialize_sync_entity("project", project)

    assert set(payload) == SYNC_ENTITY_POLICIES["project"].delivery_fields
    assert payload["start_date"] == "2026-12-01"
    assert payload["end_date"] is None
    assert isinstance(payload["id"], str)


def test_delivery_serializer_rejects_model_entity_mismatch():
    with pytest.raises(ValueError, match="No delivery serializer"):
        serialize_sync_entity("employee", SimpleNamespace(id=uuid.uuid4()))


@pytest.mark.parametrize("entity_type", ["employee", "project"])
def test_android_delivery_entry_point_fails_closed_while_policy_disabled(
    entity_type,
):
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(
            None, None, uuid.uuid4(), entity_type
        )
