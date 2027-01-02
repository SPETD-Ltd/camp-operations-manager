import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from fastapi import HTTPException
from pydantic import ValidationError

from app.access_control_catalogue import PERMISSIONS
from app.schemas.sync import SyncChangeSubmission
from app.models import (
    Employee, Project, OperationalTask, OperationalTaskContributor,
    Position, CompetencyDefinition, AuthorisationDefinition,
    Permission, RolePermission, Site, Department, EmploymentAssignment,
    EmploymentPeriod, EmploymentStatusEvent,
    ReferenceDataCategory, ReferenceDataItem, ReferenceDataItemVersion,
    ProjectSiteAssignment, ProjectDepartmentAssignment, ProjectTeamAppointment,
)
from app.database import SessionLocal
from tests.test_api import api_context
from app.services.sync_delivery_ledger import record_device_delivery
from app.services.sync_delivery import (
    SyncSerializationContext,
    build_android_delivery_statement,
    build_sync_entity_scope_statement,
    SYNC_ENTITY_MODELS,
    build_task_workforce_requirement_serialization_context,
    serialize_sync_entity,
)
from app.sync_policy import (
    SYNC_ENTITY_POLICIES,
    SyncEntityPolicy,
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


def _ensure_role_permission(db, role_id, permission_id):
    """Grant a test permission only when the role does not already have it."""
    existing = db.scalar(
        select(RolePermission.role_id).where(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id,
        )
    )
    if existing is None:
        db.add(RolePermission(role_id=role_id, permission_id=permission_id))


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


def test_sync_entity_policy_inbound_default_is_fail_closed():
    future_policy = SyncEntityPolicy(
        entity_type="future_entity",
        delivery_permission="sync.delivery.future_entity",
        read_permission="future.read",
        scope_kind="future",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset(),
        update_fields=frozenset(),
        delivery_fields=frozenset(),
    )

    assert future_policy.inbound_enabled is False
    assert SYNC_ENTITY_POLICIES["employee"].inbound_enabled is True
    assert SYNC_ENTITY_POLICIES["project"].inbound_enabled is True
    assert all(
        not policy.inbound_enabled
        for entity_type, policy in SYNC_ENTITY_POLICIES.items()
        if entity_type not in {"employee", "project"}
    )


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


def test_inventory_tool_serializers_are_explicit_and_privacy_filtered():
    from app.models import (
        InventoryToolAsset, InventoryToolEvent, InventoryToolCustodyHandover,
        InventoryToolCustodyHandoverLine, InventoryToolMissingInvestigation,
    )

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    asset_id = uuid.uuid4()
    item_id = uuid.uuid4()
    location_id = uuid.uuid4()
    project_id = uuid.uuid4()
    employee_a = uuid.uuid4()
    employee_b = uuid.uuid4()
    user_id = uuid.uuid4()

    asset = InventoryToolAsset(
        id=asset_id, company_id=company_id, item_id=item_id,
        asset_tag="DRILL-SYNC-01", serial_number="SERIAL-001",
        current_location_id=location_id, stock_condition="available",
        status="in_stock", current_custodian_employee_id=None,
        current_project_id=None, registered_at=now,
        registered_by_user_id=user_id, notes="private asset note",
        created_at=now, updated_at=now,
    )
    asset_payload = serialize_sync_entity("inventory_tool_asset", asset)
    assert set(asset_payload) == SYNC_ENTITY_POLICIES["inventory_tool_asset"].delivery_fields
    assert asset_payload["asset_tag"] == "DRILL-SYNC-01"
    assert "registered_by_user_id" not in asset_payload
    assert "notes" not in asset_payload

    event = InventoryToolEvent(
        id=uuid.uuid4(), company_id=company_id, tool_asset_id=asset_id,
        event_type="issued", occurred_at=now, from_location_id=location_id,
        to_location_id=None, from_employee_id=None, to_employee_id=employee_a,
        project_id=project_id, stock_transaction_line_id=uuid.uuid4(),
        custody_handover_line_id=None, missing_investigation_id=None,
        actor_user_id=user_id, notes="private event note", created_at=now,
    )
    event_payload = serialize_sync_entity("inventory_tool_event", event)
    assert set(event_payload) == SYNC_ENTITY_POLICIES["inventory_tool_event"].delivery_fields
    assert event_payload["event_type"] == "issued"
    assert event_payload["to_employee_id"] == str(employee_a)
    assert "actor_user_id" not in event_payload
    assert "notes" not in event_payload

    handover = InventoryToolCustodyHandover(
        id=uuid.uuid4(), company_id=company_id, handover_code="HAND-SYNC-01",
        project_id=project_id, outgoing_employee_id=employee_a,
        incoming_employee_id=employee_b, status="pending",
        created_by_user_id=user_id, acknowledged_at=None,
        acknowledged_by_user_id=None, acknowledgement_notes="private ack",
        cancelled_at=None, cancelled_by_user_id=None,
        cancellation_reason=None, notes="private handover note",
        created_at=now, updated_at=now,
    )
    handover_line = InventoryToolCustodyHandoverLine(
        id=uuid.uuid4(), company_id=company_id, handover_id=handover.id,
        tool_asset_id=asset_id, asset_tag="DRILL-SYNC-01",
        from_employee_id=employee_a, to_employee_id=employee_b,
    )
    handover.lines = [handover_line]
    handover_payload = serialize_sync_entity("inventory_tool_custody_handover", handover)
    assert set(handover_payload) == SYNC_ENTITY_POLICIES["inventory_tool_custody_handover"].delivery_fields
    assert len(handover_payload["lines"]) == 1
    assert handover_payload["lines"][0]["asset_tag"] == "DRILL-SYNC-01"
    assert "notes" not in handover_payload
    assert "acknowledgement_notes" not in handover_payload
    assert "cancellation_reason" not in handover_payload
    assert "created_by_user_id" not in handover_payload

    investigation = InventoryToolMissingInvestigation(
        id=uuid.uuid4(), company_id=company_id,
        investigation_code="MISS-SYNC-01", tool_asset_id=asset_id,
        project_id=project_id, last_issue_transaction_line_id=uuid.uuid4(),
        last_known_custodian_employee_id=employee_a, reported_at=now,
        reported_by_user_id=user_id, report_reason="private report reason",
        report_notes="private report note", status="open",
        resolved_at=None, resolved_by_user_id=None,
        resolution_notes=None, found_by_employee_id=None,
        created_at=now, updated_at=now,
    )
    missing_payload = serialize_sync_entity("inventory_tool_missing_investigation", investigation)
    assert set(missing_payload) == SYNC_ENTITY_POLICIES["inventory_tool_missing_investigation"].delivery_fields
    assert missing_payload["status"] == "open"
    assert "report_reason" not in missing_payload
    assert "report_notes" not in missing_payload
    assert "reported_by_user_id" not in missing_payload
    assert "resolution_notes" not in missing_payload


def test_inventory_tool_scope_resolvers_follow_current_asset_and_project_scope(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import (
        InventoryToolAsset, InventoryToolEvent, InventoryToolCustodyHandover,
        InventoryToolMissingInvestigation,
    )

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company_id, permission: calls.append((company_id, permission)),
    )
    company_id = uuid.uuid4()
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    expected = {
        "inventory_tool_asset": InventoryToolAsset,
        "inventory_tool_event": InventoryToolEvent,
        "inventory_tool_custody_handover": InventoryToolCustodyHandover,
        "inventory_tool_missing_investigation": InventoryToolMissingInvestigation,
    }
    for entity_type, model in expected.items():
        statement = sync_delivery.build_sync_entity_scope_statement(
            None, auth, company_id, entity_type
        )
        assert statement.column_descriptions[0]["entity"] is model
        assert "inventory.tools.read" in statement.compile().params.values()
        assert calls[-1] == (
            company_id, SYNC_ENTITY_POLICIES[entity_type].delivery_permission
        )
    assert "current_location_id" in str(
        sync_delivery.build_sync_entity_scope_statement(
            None, auth, company_id, "inventory_tool_asset"
        )
    )
    assert "current_project_id" in str(
        sync_delivery.build_sync_entity_scope_statement(
            None, auth, company_id, "inventory_tool_asset"
        )
    )


def test_inventory_tool_policies_are_gm_only_and_outbox_updates_are_supported():
    for entity_type in (
        "inventory_tool_asset", "inventory_tool_event",
        "inventory_tool_custody_handover",
        "inventory_tool_missing_investigation",
    ):
        policy = get_sync_entity_policy(entity_type)
        assert policy.delivery_permission in PERMISSIONS
        assert policy.read_permission == "inventory.tools.read"
        assert policy.android_enabled is False
        assert policy.inbound_enabled is False
        with pytest.raises(ValueError, match="Inbound changes are disabled"):
            validate_sync_payload(entity_type, "create", {})

    handover_line = {
        "id": str(uuid.uuid4()), "tool_asset_id": str(uuid.uuid4()),
        "asset_tag": "DRILL-001", "from_employee_id": str(uuid.uuid4()),
        "to_employee_id": str(uuid.uuid4()),
    }
    handover_create = {
        "handover_code": "HAND-001", "project_id": str(uuid.uuid4()),
        "outgoing_employee_id": str(uuid.uuid4()),
        "incoming_employee_id": str(uuid.uuid4()), "status": "pending",
        "acknowledged_at": None, "cancelled_at": None,
        "lines": [handover_line],
    }
    assert validate_sync_payload(
        "inventory_tool_custody_handover", "create", handover_create,
        purpose="outbox",
    ) == handover_create
    handover_update = {"status": "acknowledged", "acknowledged_at": datetime.now(timezone.utc).isoformat(), "cancelled_at": None, "updated_at": datetime.now(timezone.utc).isoformat()}
    assert validate_sync_payload(
        "inventory_tool_custody_handover", "update", handover_update,
        purpose="outbox",
    ) == handover_update
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_tool_custody_handover", "create",
            {**handover_create, "lines": [{**handover_line, "notes": "private"}]},
            purpose="outbox",
        )


def test_inventory_stock_request_projection_policy_and_scope_are_explicit():
    import app.services.sync_delivery as sync_delivery
    from app.models import InventoryStockRequest, InventoryStockRequestLine

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    employee_id = uuid.uuid4()
    project_id = uuid.uuid4()
    item_id = uuid.uuid4()
    request = InventoryStockRequest(
        id=uuid.uuid4(), company_id=company_id, request_code="REQ-SYNC-01",
        requested_by_employee_id=employee_id, project_id=project_id,
        project_location_id=uuid.uuid4(), requested_at=now, needed_by=now,
        purpose="private operational purpose", status="approved",
        created_by_user_id=uuid.uuid4(), approved_by_user_id=uuid.uuid4(),
        approved_at=now, approval_notes="private approval note",
        created_at=now, updated_at=now,
    )
    line = InventoryStockRequestLine(
        id=uuid.uuid4(), company_id=company_id, request_id=request.id,
        line_number=1, item_id=item_id, quantity_requested=Decimal("5"),
        quantity_approved=Decimal("4.5"), unit="pcs", container_state=None,
        technical_specification="private technical specification",
    )
    request.lines = [line]
    payload = serialize_sync_entity("inventory_stock_request", request)
    policy = get_sync_entity_policy("inventory_stock_request")
    assert set(payload) == policy.delivery_fields
    assert payload["status"] == "approved"
    assert payload["lines"][0]["quantity_requested"] == "5.000"
    assert payload["lines"][0]["quantity_approved"] == "4.500"
    assert "purpose" not in payload
    assert "approval_notes" not in payload
    assert "created_by_user_id" not in payload
    assert "approved_by_user_id" not in payload
    assert "technical_specification" not in payload["lines"][0]

    assert policy.delivery_permission == "sync.delivery.inventory_stock_request"
    assert policy.read_permission == "inventory.requests.read"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False

    request_line = {
        "id": str(uuid.uuid4()), "line_number": 1,
        "item_id": str(uuid.uuid4()), "quantity_requested": "5.000",
        "quantity_approved": None, "unit": "pcs", "container_state": None,
    }
    create_payload = {
        "request_code": "REQ-001",
        "requested_by_employee_id": str(uuid.uuid4()),
        "project_id": str(uuid.uuid4()), "project_location_id": None,
        "requested_at": now.isoformat(), "needed_by": None,
        "lines": [request_line],
    }
    assert validate_sync_payload(
        "inventory_stock_request", "create", create_payload, purpose="outbox"
    ) == create_payload
    update_payload = {"status": "submitted"}
    assert validate_sync_payload(
        "inventory_stock_request", "update", update_payload, purpose="outbox"
    ) == update_payload
    decision_update = {
        "status": "approved", "approved_at": now.isoformat(),
        "lines": [{**request_line, "quantity_approved": "4.000"}],
    }
    assert validate_sync_payload(
        "inventory_stock_request", "update", decision_update, purpose="outbox"
    ) == decision_update
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_stock_request", "update",
            {**decision_update, "lines": [{**request_line, "notes": "private"}]},
            purpose="outbox",
        )
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_stock_request", "create",
            {**create_payload, "lines": [{**request_line, "technical_specification": "private"}]},
            purpose="outbox",
        )
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_stock_request", "create", {})

    calls = []
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company, permission: calls.append((company, permission)),
    )
    try:
        auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
        statement = sync_delivery.build_sync_entity_scope_statement(
            None, auth, company_id, "inventory_stock_request"
        )
        sql = str(statement)
        assert statement.column_descriptions[0]["entity"] is InventoryStockRequest
        assert calls == [(company_id, "sync.delivery.inventory_stock_request")]
        assert "inventory_stock_requests.project_id" in sql
        assert "inventory.requests.read" in statement.compile().params.values()
    finally:
        monkeypatch.undo()


def test_inventory_stock_reservation_delivery_policy_projection_and_scope(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import InventoryStockReservation

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    reservation = InventoryStockReservation(
        id=uuid.uuid4(), company_id=company_id, reservation_code="RSV-SYNC-01",
        request_line_id=uuid.uuid4(), item_id=uuid.uuid4(), location_id=uuid.uuid4(),
        project_id=uuid.uuid4(), quantity_reserved=Decimal("2.5"), unit="pcs",
        stock_condition="available", container_state=None, status="released",
        reserved_at=now, created_by_user_id=uuid.uuid4(), released_at=now,
        released_by_user_id=uuid.uuid4(), release_reason="private release reason",
        created_at=now, updated_at=now,
    )
    payload = serialize_sync_entity("inventory_stock_reservation", reservation)
    policy = get_sync_entity_policy("inventory_stock_reservation")
    assert set(payload) == policy.delivery_fields
    assert payload["quantity_reserved"] == "2.500"
    assert payload["status"] == "released"
    assert payload["location_id"] == str(reservation.location_id)
    assert "release_reason" not in payload
    assert "created_by_user_id" not in payload
    assert "released_by_user_id" not in payload
    assert policy.delivery_permission == "sync.delivery.inventory_stock_reservation"
    assert policy.read_permission == "inventory.reservations.read"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False

    create_payload = {
        "reservation_code": "RSV-001",
        "request_line_id": str(uuid.uuid4()),
        "item_id": str(uuid.uuid4()),
        "location_id": str(uuid.uuid4()),
        "project_id": None,
        "quantity_reserved": "2.500",
        "unit": "pcs", "stock_condition": "available",
        "container_state": None, "status": "active",
        "reserved_at": now.isoformat(),
    }
    assert validate_sync_payload(
        "inventory_stock_reservation", "create", create_payload, purpose="outbox"
    ) == create_payload
    update_payload = {"status": "released", "released_at": now.isoformat(), "updated_at": now.isoformat()}
    assert validate_sync_payload(
        "inventory_stock_reservation", "update", update_payload, purpose="outbox"
    ) == update_payload
    with pytest.raises(ValueError, match="not approved"):
        validate_sync_payload(
            "inventory_stock_reservation", "update",
            {**update_payload, "release_reason": "private"}, purpose="outbox"
        )
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_stock_reservation", "create", {})

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company, permission: calls.append((company, permission)),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_reservation"
    )
    sql = str(statement)
    assert statement.column_descriptions[0]["entity"] is InventoryStockReservation
    assert calls == [(company_id, "sync.delivery.inventory_stock_reservation")]
    assert "inventory_stock_reservations.location_id" in sql
    assert "inventory.reservations.read" in statement.compile().params.values()


def test_inventory_stock_issue_and_return_source_document_policies_are_explicit(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import (
        InventoryStockIssue, InventoryStockReturn, InventoryStockReturnLine,
    )

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    location_id = uuid.uuid4()
    issue = InventoryStockIssue(
        id=uuid.uuid4(), company_id=company_id, issue_code="ISS-SYNC-01",
        request_id=uuid.uuid4(), location_id=location_id, issued_at=now,
        issued_to_employee_id=uuid.uuid4(), stock_transaction_id=uuid.uuid4(),
        status="acknowledged", notes="private issue note",
        created_by_user_id=uuid.uuid4(), issued_by_user_id=uuid.uuid4(),
        acknowledged_at=now, acknowledged_by_user_id=uuid.uuid4(),
        acknowledgement_notes="private acknowledgement",
        created_at=now, updated_at=now,
    )
    issue_payload = serialize_sync_entity("inventory_stock_issue", issue)
    issue_policy = get_sync_entity_policy("inventory_stock_issue")
    assert set(issue_payload) == issue_policy.delivery_fields
    assert issue_payload["status"] == "acknowledged"
    assert issue_payload["location_id"] == str(location_id)
    assert "notes" not in issue_payload
    assert "acknowledgement_notes" not in issue_payload
    assert "issued_by_user_id" not in issue_payload
    assert "acknowledged_by_user_id" not in issue_payload
    assert issue_policy.read_permission == "inventory.issues.read"
    assert issue_policy.android_enabled is False and issue_policy.inbound_enabled is False

    stock_return = InventoryStockReturn(
        id=uuid.uuid4(), company_id=company_id, return_code="RET-SYNC-01",
        original_issue_id=issue.id, location_id=location_id,
        returned_by_employee_id=uuid.uuid4(), received_by_employee_id=uuid.uuid4(),
        returned_at=now, stock_transaction_id=uuid.uuid4(), status="posted",
        notes="private return note", created_by_user_id=uuid.uuid4(),
        received_by_user_id=uuid.uuid4(), posted_at=now, posted_by_user_id=uuid.uuid4(),
        acknowledgement_notes="private acknowledgement", created_at=now, updated_at=now,
    )
    line = InventoryStockReturnLine(
        id=uuid.uuid4(), company_id=company_id, return_id=stock_return.id,
        original_issue_transaction_line_id=uuid.uuid4(), item_id=uuid.uuid4(),
        quantity_returned=Decimal("1.25"), unit="pcs", return_condition="damaged",
        stock_condition="damaged", container_state=None, notes="private line note",
    )
    stock_return.lines = [line]
    return_payload = serialize_sync_entity("inventory_stock_return", stock_return)
    return_policy = get_sync_entity_policy("inventory_stock_return")
    assert set(return_payload) == return_policy.delivery_fields
    assert return_payload["status"] == "posted"
    assert return_payload["lines"][0]["quantity_returned"] == "1.250"
    assert return_payload["lines"][0]["return_condition"] == "damaged"
    assert "notes" not in return_payload
    assert "acknowledgement_notes" not in return_payload
    assert "created_by_user_id" not in return_payload
    assert "posted_by_user_id" not in return_payload
    assert "notes" not in return_payload["lines"][0]
    assert return_policy.read_permission == "inventory.returns.read"
    assert return_policy.android_enabled is False and return_policy.inbound_enabled is False

    line_payload = {
        "id": str(line.id),
        "original_issue_transaction_line_id": str(line.original_issue_transaction_line_id),
        "item_id": str(line.item_id), "quantity_returned": "1.250",
        "unit": "pcs", "return_condition": "damaged",
        "stock_condition": "damaged", "container_state": None,
    }
    create_payload = {
        "return_code": "RET-001", "original_issue_id": str(issue.id),
        "location_id": str(location_id), "returned_by_employee_id": str(uuid.uuid4()),
        "received_by_employee_id": str(uuid.uuid4()), "returned_at": now.isoformat(),
        "stock_transaction_id": str(uuid.uuid4()), "status": "draft",
        "lines": [line_payload],
    }
    assert validate_sync_payload(
        "inventory_stock_return", "create", create_payload, purpose="outbox"
    ) == create_payload
    update_payload = {"status": "posted", "posted_at": now.isoformat(), "updated_at": now.isoformat()}
    assert validate_sync_payload(
        "inventory_stock_return", "update", update_payload, purpose="outbox"
    ) == update_payload
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_stock_return", "create",
            {**create_payload, "lines": [{**line_payload, "notes": "private"}]},
            purpose="outbox",
        )
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_stock_return", "create", {})

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company, permission: calls.append((company, permission)),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    issue_statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_issue"
    )
    return_statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_return"
    )
    assert issue_statement.column_descriptions[0]["entity"] is InventoryStockIssue
    assert return_statement.column_descriptions[0]["entity"] is InventoryStockReturn
    assert "inventory_stock_issues.location_id" in str(issue_statement)
    assert "inventory_stock_returns.location_id" in str(return_statement)
    assert calls == [
        (company_id, "sync.delivery.inventory_stock_issue"),
        (company_id, "sync.delivery.inventory_stock_return"),
    ]


def test_inventory_stock_transfer_source_document_policies_and_two_location_scope(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import (
        InventoryStockTransfer, InventoryStockTransferLine,
        InventoryStockTransferReceipt, InventoryStockTransferReceiptLine,
        InventoryStockTransferDiscrepancy, InventoryStockTransferDiscrepancyLine,
    )

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    source_id, destination_id = uuid.uuid4(), uuid.uuid4()
    item_id = uuid.uuid4()
    transfer = InventoryStockTransfer(
        id=uuid.uuid4(), company_id=company_id, transfer_code="TRF-SYNC-01",
        source_location_id=source_id, destination_location_id=destination_id,
        status="in_transit", requested_at=now, dispatched_at=now,
        dispatched_by_employee_id=uuid.uuid4(), dispatched_by_user_id=uuid.uuid4(),
        dispatch_transaction_id=uuid.uuid4(), created_by_user_id=uuid.uuid4(),
        notes="private transfer note", created_at=now, updated_at=now,
    )
    transfer_line = InventoryStockTransferLine(
        id=uuid.uuid4(), company_id=company_id, transfer_id=transfer.id,
        line_number=1, item_id=item_id, quantity_dispatched=Decimal("3.5"),
        unit="pcs", stock_condition="available", container_state=None,
        notes="private line note",
    )
    transfer.lines = [transfer_line]
    transfer_payload = serialize_sync_entity("inventory_stock_transfer", transfer)
    transfer_policy = get_sync_entity_policy("inventory_stock_transfer")
    assert set(transfer_payload) == transfer_policy.delivery_fields
    assert transfer_payload["status"] == "in_transit"
    assert transfer_payload["lines"][0]["quantity_dispatched"] == "3.500"
    assert transfer_payload["source_location_id"] == str(source_id)
    assert transfer_payload["destination_location_id"] == str(destination_id)
    assert "notes" not in transfer_payload
    assert "notes" not in transfer_payload["lines"][0]
    assert "created_by_user_id" not in transfer_payload
    assert "dispatched_by_user_id" not in transfer_payload

    receipt = InventoryStockTransferReceipt(
        id=uuid.uuid4(), company_id=company_id, transfer_id=transfer.id,
        receipt_code="TRR-SYNC-01", received_at=now,
        received_by_employee_id=uuid.uuid4(), stock_transaction_id=uuid.uuid4(),
        status="posted", created_by_user_id=uuid.uuid4(),
        received_by_user_id=uuid.uuid4(), posted_at=now,
        posted_by_user_id=uuid.uuid4(), notes="private receipt note",
        created_at=now, updated_at=now,
    )
    receipt_line = InventoryStockTransferReceiptLine(
        id=uuid.uuid4(), company_id=company_id, receipt_id=receipt.id,
        transfer_line_id=transfer_line.id, item_id=item_id,
        quantity_received=Decimal("1.25"), stock_condition="damaged",
        container_state=None, notes="private receipt line note",
    )
    receipt.lines = [receipt_line]
    receipt_payload = serialize_sync_entity("inventory_stock_transfer_receipt", receipt)
    receipt_policy = get_sync_entity_policy("inventory_stock_transfer_receipt")
    assert set(receipt_payload) == receipt_policy.delivery_fields
    assert receipt_payload["lines"][0]["quantity_received"] == "1.250"
    assert receipt_payload["lines"][0]["transfer_line_id"] == str(transfer_line.id)
    assert "notes" not in receipt_payload
    assert "notes" not in receipt_payload["lines"][0]
    assert "posted_by_user_id" not in receipt_payload
    assert receipt_policy.update_fields == frozenset()

    discrepancy = InventoryStockTransferDiscrepancy(
        id=uuid.uuid4(), company_id=company_id, transfer_id=transfer.id,
        discrepancy_code="DSP-SYNC-01", reported_at=now,
        reported_by_employee_id=uuid.uuid4(), reason_code="missing",
        reason_details="private free-text explanation", status="posted",
        notes="private discrepancy note", created_by_user_id=uuid.uuid4(),
        reviewed_at=now, reviewed_by_user_id=uuid.uuid4(),
        posted_at=now, posted_by_user_id=uuid.uuid4(),
        cancelled_at=None, cancelled_by_user_id=None, cancellation_reason=None,
        created_at=now, updated_at=now,
    )
    discrepancy_line = InventoryStockTransferDiscrepancyLine(
        id=uuid.uuid4(), company_id=company_id, discrepancy_id=discrepancy.id,
        line_number=1, transfer_line_id=transfer_line.id, item_id=item_id,
        quantity_lost=Decimal("0.5"), notes="private loss line note",
    )
    discrepancy.lines = [discrepancy_line]
    discrepancy_payload = serialize_sync_entity(
        "inventory_stock_transfer_discrepancy", discrepancy
    )
    discrepancy_policy = get_sync_entity_policy("inventory_stock_transfer_discrepancy")
    assert set(discrepancy_payload) == discrepancy_policy.delivery_fields
    assert discrepancy_payload["reason_code"] == "missing"
    assert discrepancy_payload["lines"][0]["quantity_lost"] == "0.500"
    assert "reason_details" not in discrepancy_payload
    assert "cancellation_reason" not in discrepancy_payload
    assert "notes" not in discrepancy_payload
    assert "created_by_user_id" not in discrepancy_payload
    assert "reviewed_by_user_id" not in discrepancy_payload
    assert "posted_by_user_id" not in discrepancy_payload

    for policy in (transfer_policy, receipt_policy, discrepancy_policy):
        assert policy.read_permission == "inventory.transfers.read"
        assert policy.android_enabled is False and policy.inbound_enabled is False

    transfer_line_payload = {
        "id": str(transfer_line.id), "line_number": 1, "item_id": str(item_id),
        "quantity_dispatched": "3.500", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
    }
    transfer_create = {
        "transfer_code": "TRF-001", "source_location_id": str(source_id),
        "destination_location_id": str(destination_id), "requested_at": now.isoformat(),
        "lines": [transfer_line_payload],
    }
    assert validate_sync_payload(
        "inventory_stock_transfer", "create", transfer_create, purpose="outbox"
    ) == transfer_create
    transfer_update = {
        "status": "in_transit", "dispatched_at": now.isoformat(),
        "dispatched_by_employee_id": str(uuid.uuid4()),
        "dispatch_transaction_id": str(uuid.uuid4()), "updated_at": now.isoformat(),
    }
    assert validate_sync_payload(
        "inventory_stock_transfer", "update", transfer_update, purpose="outbox"
    ) == transfer_update

    receipt_line_payload = {
        "id": str(receipt_line.id), "transfer_line_id": str(transfer_line.id),
        "item_id": str(item_id), "quantity_received": "1.250",
        "stock_condition": "damaged", "container_state": None,
    }
    receipt_create = {
        "transfer_id": str(transfer.id), "receipt_code": "TRR-001",
        "received_at": now.isoformat(), "received_by_employee_id": str(uuid.uuid4()),
        "stock_transaction_id": str(uuid.uuid4()), "status": "posted",
        "posted_at": now.isoformat(), "lines": [receipt_line_payload],
    }
    assert validate_sync_payload(
        "inventory_stock_transfer_receipt", "create", receipt_create, purpose="outbox"
    ) == receipt_create
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_stock_transfer_receipt", "create",
            {**receipt_create, "lines": [{**receipt_line_payload, "notes": "private"}]},
            purpose="outbox",
        )

    discrepancy_line_payload = {
        "id": str(discrepancy_line.id), "line_number": 1,
        "transfer_line_id": str(transfer_line.id), "item_id": str(item_id),
        "quantity_lost": "0.500",
    }
    discrepancy_create = {
        "transfer_id": str(transfer.id), "discrepancy_code": "DSP-001",
        "reported_at": now.isoformat(), "reported_by_employee_id": str(uuid.uuid4()),
        "reason_code": "missing", "status": "draft",
        "lines": [discrepancy_line_payload],
    }
    assert validate_sync_payload(
        "inventory_stock_transfer_discrepancy", "create",
        discrepancy_create, purpose="outbox",
    ) == discrepancy_create
    discrepancy_update = {
        "status": "posted", "reviewed_at": now.isoformat(),
        "posted_at": now.isoformat(), "updated_at": now.isoformat(),
    }
    assert validate_sync_payload(
        "inventory_stock_transfer_discrepancy", "update",
        discrepancy_update, purpose="outbox",
    ) == discrepancy_update
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_stock_transfer", "create", {})

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company, permission: calls.append((company, permission)),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    transfer_statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_transfer"
    )
    receipt_statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_transfer_receipt"
    )
    discrepancy_statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_transfer_discrepancy"
    )
    assert transfer_statement.column_descriptions[0]["entity"] is InventoryStockTransfer
    assert receipt_statement.column_descriptions[0]["entity"] is InventoryStockTransferReceipt
    assert discrepancy_statement.column_descriptions[0]["entity"] is InventoryStockTransferDiscrepancy
    transfer_sql = str(transfer_statement)
    assert "inventory_stock_transfers.source_location_id" in transfer_sql
    assert "inventory_stock_transfers.destination_location_id" in transfer_sql
    assert "inventory_stock_transfers_1.source_location_id" in str(receipt_statement)
    assert "inventory_stock_transfers_1.destination_location_id" in str(receipt_statement)
    assert "inventory_stock_transfers_1.source_location_id" in str(discrepancy_statement)
    assert "inventory_stock_transfers_1.destination_location_id" in str(discrepancy_statement)
    assert calls == [
        (company_id, "sync.delivery.inventory_stock_transfer"),
        (company_id, "sync.delivery.inventory_stock_transfer_receipt"),
        (company_id, "sync.delivery.inventory_stock_transfer_discrepancy"),
    ]


def test_inventory_receipt_count_adjustment_and_container_documents_are_scoped_and_private(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import (
        InventoryGoodsReceipt, InventoryGoodsReceiptLine, InventoryStockCount, InventoryStockCountLine,
        InventoryStockAdjustment, InventoryStockAdjustmentLine,
        InventoryContainerReclassification, InventoryContainerReclassificationLine,
        InventoryReorderThreshold, InventoryReorderAlert, InventoryReorderAlertEvent,
    )

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    location_id = uuid.uuid4()
    employee_id = uuid.uuid4()
    user_id = uuid.uuid4()
    item_id = uuid.uuid4()

    receipt = InventoryGoodsReceipt(
        id=uuid.uuid4(), company_id=company_id, receipt_code="GR-SYNC-01",
        location_id=location_id, received_at=now, received_by_employee_id=employee_id,
        supplier_name="Local Supplier", supplier_delivery_reference="DEL-01",
        purchase_order_reference="PO-01", status="posted", stock_transaction_id=uuid.uuid4(),
        posted_at=now, notes="private note", rejection_reason="private rejection",
        created_by_user_id=user_id, posted_by_user_id=user_id, created_at=now, updated_at=now,
    )
    receipt_line = InventoryGoodsReceiptLine(
        id=uuid.uuid4(), company_id=company_id, goods_receipt_id=receipt.id,
        line_number=1, item_id=item_id, quantity_expected=Decimal("5"),
        quantity_received=Decimal("4"), quantity_accepted=Decimal("3"),
        quantity_rejected=Decimal("1"), unit="pcs", stock_condition="available",
        container_state=None, discrepancy_notes="private line detail",
    )
    receipt.lines = [receipt_line]

    count = InventoryStockCount(
        id=uuid.uuid4(), company_id=company_id, count_code="CNT-SYNC-01",
        location_id=location_id, counted_at=now, counted_by_employee_id=employee_id,
        status="reviewed", notes="private count note", created_by_user_id=user_id,
        reviewed_at=now, reviewed_by_user_id=user_id, created_at=now, updated_at=now,
    )
    count_line = InventoryStockCountLine(
        id=uuid.uuid4(), company_id=company_id, count_id=count.id, line_number=1,
        item_id=item_id, system_quantity=Decimal("10"), counted_quantity=Decimal("8"),
        unit="pcs", stock_condition="available", container_state=None,
    )
    count.lines = [count_line]

    adjustment = InventoryStockAdjustment(
        id=uuid.uuid4(), company_id=company_id, adjustment_code="ADJ-SYNC-01",
        location_id=location_id, adjusted_at=now, requested_by_employee_id=employee_id,
        reason_code="loss", reason_details="private explanation with more than ten chars",
        status="reviewed", notes="private adjustment note", created_by_user_id=user_id,
        reviewed_at=now, reviewed_by_user_id=user_id, created_at=now, updated_at=now,
    )
    adjustment_line = InventoryStockAdjustmentLine(
        id=uuid.uuid4(), company_id=company_id, adjustment_id=adjustment.id,
        line_number=1, item_id=item_id, direction="decrease", quantity=Decimal("2"),
        unit="pcs", stock_condition="available", container_state=None, notes="private line note",
    )
    adjustment.lines = [adjustment_line]

    reclassification = InventoryContainerReclassification(
        id=uuid.uuid4(), company_id=company_id, reclassification_code="DRUM-SYNC-01",
        location_id=location_id, reclassified_at=now, reason_details="private drum handling detail",
        status="cancelled", notes="private note", created_by_user_id=user_id,
        reviewed_at=now, reviewed_by_user_id=user_id, cancelled_at=now,
        cancelled_by_user_id=user_id, cancellation_reason="private cancellation",
        created_at=now, updated_at=now,
    )
    reclassification_line = InventoryContainerReclassificationLine(
        id=uuid.uuid4(), company_id=company_id, reclassification_id=reclassification.id,
        line_number=1, item_id=item_id, quantity=Decimal("2"), unit="drum",
        from_container_state="full", to_container_state="empty", notes="private line note",
    )
    reclassification.lines = [reclassification_line]

    threshold = InventoryReorderThreshold(
        id=uuid.uuid4(), company_id=company_id, item_id=item_id, location_id=location_id,
        minimum_quantity=Decimal("2"), unit="drum", stock_condition="available",
        container_state="full", is_active=True, created_by_user_id=user_id,
        created_at=now, updated_at=now,
    )
    alert = InventoryReorderAlert(
        id=uuid.uuid4(), company_id=company_id, threshold_id=threshold.id,
        item_id=item_id, location_id=location_id, stock_condition="available",
        container_state="full", unit="drum", minimum_quantity=Decimal("2"),
        quantity_available_at_last_detection=Decimal("0"), status="acknowledged",
        first_detected_at=now, last_detected_at=now, acknowledged_at=now,
        acknowledged_by_user_id=user_id, created_at=now, updated_at=now,
    )
    acknowledgement = InventoryReorderAlertEvent(
        id=uuid.uuid4(), company_id=company_id, alert_id=alert.id,
        event_type="acknowledged", occurred_at=now, quantity_available=Decimal("0"),
        minimum_quantity=Decimal("2"), actor_user_id=user_id, notes="private alert note",
    )
    acknowledgement.alert = alert

    records = [
        ("inventory_reorder_threshold", threshold, InventoryReorderThreshold, "inventory.alerts.read"),
        ("inventory_reorder_alert_acknowledgement", acknowledgement, InventoryReorderAlertEvent, "inventory.alerts.read"),
        ("inventory_goods_receipt", receipt, InventoryGoodsReceipt, "inventory.receipts.read"),
        ("inventory_stock_count", count, InventoryStockCount, "inventory.counts.read"),
        ("inventory_stock_adjustment", adjustment, InventoryStockAdjustment, "inventory.adjustments.read"),
        ("inventory_container_reclassification", reclassification, InventoryContainerReclassification, "inventory.containers.read"),
    ]
    for entity_type, record, model, read_permission in records:
        payload = serialize_sync_entity(entity_type, record)
        policy = get_sync_entity_policy(entity_type)
        assert set(payload) == policy.delivery_fields
        assert policy.read_permission == read_permission
        assert policy.android_enabled is False and policy.inbound_enabled is False
        assert payload["location_id"] == str(location_id)
        if "lines" in payload:
            assert len(payload["lines"]) == 1
        create_payload = {field: payload[field] for field in policy.create_fields}
        assert validate_sync_payload(entity_type, "create", create_payload, purpose="outbox") == create_payload

    threshold_payload = serialize_sync_entity("inventory_reorder_threshold", threshold)
    assert threshold_payload["minimum_quantity"] == "2.000"
    assert "created_by_user_id" not in threshold_payload

    acknowledgement_payload = serialize_sync_entity(
        "inventory_reorder_alert_acknowledgement", acknowledgement
    )
    assert acknowledgement_payload["event_type"] == "acknowledged"
    assert acknowledgement_payload["alert_id"] == str(alert.id)
    assert "actor_user_id" not in acknowledgement_payload
    assert "notes" not in acknowledgement_payload

    receipt_payload = serialize_sync_entity("inventory_goods_receipt", receipt)
    assert receipt_payload["lines"][0]["quantity_accepted"] == "3.000"
    assert "notes" not in receipt_payload and "rejection_reason" not in receipt_payload
    assert "created_by_user_id" not in receipt_payload
    assert "discrepancy_notes" not in receipt_payload["lines"][0]

    count_payload = serialize_sync_entity("inventory_stock_count", count)
    assert count_payload["lines"][0]["system_quantity"] == "10.000"
    assert count_payload["lines"][0]["counted_quantity"] == "8.000"
    assert "notes" not in count_payload and "reviewed_by_user_id" not in count_payload

    adjustment_payload = serialize_sync_entity("inventory_stock_adjustment", adjustment)
    assert adjustment_payload["reason_code"] == "loss"
    assert "reason_details" not in adjustment_payload and "notes" not in adjustment_payload
    assert "notes" not in adjustment_payload["lines"][0]

    reclassification_payload = serialize_sync_entity("inventory_container_reclassification", reclassification)
    assert reclassification_payload["lines"][0]["from_container_state"] == "full"
    assert reclassification_payload["lines"][0]["to_container_state"] == "empty"
    assert "reason_details" not in reclassification_payload
    assert "cancellation_reason" not in reclassification_payload
    assert "cancelled_by_user_id" not in reclassification_payload

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company, permission: calls.append((company, permission)),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))
    for entity_type, _record, model, _permission in records:
        statement = sync_delivery.build_sync_entity_scope_statement(None, auth, company_id, entity_type)
        assert statement.column_descriptions[0]["entity"] is model
        assert "location_id" in str(statement)
    assert calls == [(company_id, get_sync_entity_policy(entity_type).delivery_permission) for entity_type, *_ in records]


def test_inventory_stock_transaction_delivery_serializer_contains_complete_safe_aggregate():
    from app.models import InventoryStockTransaction, InventoryStockTransactionLine

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    item_id = uuid.uuid4()
    location_id = uuid.uuid4()
    transaction = InventoryStockTransaction(
        id=uuid.uuid4(), company_id=company_id,
        transaction_code="RCV-SYNC-001", transaction_type="receipt",
        status="posted", occurred_at=now, created_by_user_id=uuid.uuid4(),
        posted_at=now, posted_by_user_id=uuid.uuid4(),
        created_at=now, updated_at=now,
    )
    line = InventoryStockTransactionLine(
        id=uuid.uuid4(), company_id=company_id, transaction_id=transaction.id,
        line_number=1, item_id=item_id, movement_type="receipt",
        to_location_id=location_id, quantity=Decimal("4.25"), unit="pcs",
        stock_condition="available",
        goods_receipt_line_id=uuid.uuid4(),
        stock_count_line_id=uuid.uuid4(),
        stock_adjustment_line_id=uuid.uuid4(),
        container_reclassification_line_id=uuid.uuid4(),
        reservation_id=uuid.uuid4(),
        return_line_id=uuid.uuid4(),
        stock_request_line_id=uuid.uuid4(),
        transfer_line_id=uuid.uuid4(),
        transfer_receipt_line_id=None,
    )
    transaction.lines = [line]
    payload = serialize_sync_entity("inventory_stock_transaction", transaction)

    assert set(payload) == SYNC_ENTITY_POLICIES["inventory_stock_transaction"].delivery_fields
    assert payload["status"] == "posted"
    assert payload["transaction_type"] == "receipt"
    assert len(payload["lines"]) == 1
    assert payload["lines"][0]["quantity"] == "4.250"
    assert payload["lines"][0]["item_id"] == str(item_id)
    assert payload["lines"][0]["to_location_id"] == str(location_id)
    assert payload["lines"][0]["goods_receipt_line_id"] == str(line.goods_receipt_line_id)
    assert payload["lines"][0]["stock_count_line_id"] == str(line.stock_count_line_id)
    assert payload["lines"][0]["stock_adjustment_line_id"] == str(line.stock_adjustment_line_id)
    assert payload["lines"][0]["container_reclassification_line_id"] == str(line.container_reclassification_line_id)
    assert payload["lines"][0]["reservation_id"] == str(line.reservation_id)
    assert payload["lines"][0]["return_line_id"] == str(line.return_line_id)
    assert payload["lines"][0]["stock_request_line_id"] == str(line.stock_request_line_id)
    assert payload["lines"][0]["transfer_line_id"] == str(line.transfer_line_id)
    assert payload["lines"][0]["transfer_receipt_line_id"] is None
    assert "source_reference" not in payload
    assert "notes" not in payload
    assert "created_by_user_id" not in payload
    assert "posted_by_user_id" not in payload


def test_inventory_stock_transaction_scope_requires_complete_location_visibility(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import InventoryStockTransaction

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company_id, permission: calls.append((company_id, permission)),
    )
    company_id = uuid.uuid4()
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_stock_transaction"
    )
    sql = str(statement)
    assert statement.column_descriptions[0]["entity"] is InventoryStockTransaction
    assert calls == [
        (company_id, "sync.delivery.inventory_stock_transaction"),
        (company_id, "inventory.items.read"),
    ]
    assert "inventory_stock_transactions.company_id" in sql
    assert "from_location_id" in sql
    assert "to_location_id" in sql
    assert "inventory.stock.read" in statement.compile().params.values()


def test_inventory_stock_transaction_policy_is_posted_aggregate_only():
    policy = get_sync_entity_policy("inventory_stock_transaction")
    assert policy.delivery_permission == "sync.delivery.inventory_stock_transaction"
    assert policy.read_permission == "inventory.stock.read"
    assert policy.scope_kind == "inventory_stock_transaction"
    assert policy.create_permission is None
    assert policy.update_permission is None
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    assert "lines" in policy.create_fields
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload(
            "inventory_stock_transaction", "create",
            {"transaction_type": "receipt", "lines": []},
        )
    line = {
        "id": str(uuid.uuid4()), "line_number": 1, "item_id": str(uuid.uuid4()),
        "movement_type": "receipt", "from_location_id": None,
        "to_location_id": str(uuid.uuid4()), "quantity": "4.000", "unit": "pcs",
        "stock_condition": "available", "from_container_state": None,
        "to_container_state": None, "tool_asset_id": None,
        "goods_receipt_line_id": None, "stock_count_line_id": None,
        "stock_adjustment_line_id": None, "container_reclassification_line_id": None,
        "reservation_id": None,
        "return_line_id": None,
        "transfer_line_id": None,
        "transfer_receipt_line_id": None,
        "stock_request_line_id": str(uuid.uuid4()),
    }
    payload = {"transaction_type": "receipt", "lines": [line]}
    assert validate_sync_payload(
        "inventory_stock_transaction", "create", payload, purpose="outbox"
    ) == payload
    invalid_line = {**line, "notes": "unexpected"}
    with pytest.raises(ValueError, match="exact allowlist"):
        validate_sync_payload(
            "inventory_stock_transaction", "create",
            {"transaction_type": "receipt", "lines": [invalid_line]},
            purpose="outbox",
        )
    with pytest.raises(ValueError, match="Operation 'delete' is not supported"):
        validate_sync_payload(
            "inventory_stock_transaction", "delete", {}, purpose="outbox"
        )


def test_inventory_location_delivery_serializer_is_explicit_and_json_compatible():
    from app.models import InventoryLocation

    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    site_id = uuid.uuid4()
    parent_id = uuid.uuid4()
    location = InventoryLocation(
        id=uuid.uuid4(), company_id=company_id, location_code="C1-WH",
        name="Camp 1 Warehouse", location_type="warehouse",
        parent_location_id=parent_id, site_id=site_id, project_id=None,
        description="Main store", is_active=True, created_by_user_id=uuid.uuid4(),
        created_at=now, updated_at=now,
    )
    payload = serialize_sync_entity("inventory_location", location)
    assert set(payload) == SYNC_ENTITY_POLICIES["inventory_location"].delivery_fields
    assert payload["location_code"] == "C1-WH"
    assert payload["site_id"] == str(site_id)
    assert payload["parent_location_id"] == str(parent_id)
    assert "created_by_user_id" not in payload


def test_inventory_location_scope_resolver_preserves_site_and_project_visibility(monkeypatch):
    import app.services.sync_delivery as sync_delivery
    from app.models import InventoryLocation

    calls = []
    monkeypatch.setattr(
        sync_delivery, "require_company_permission",
        lambda db, auth, company_id, permission: calls.append((company_id, permission)),
    )
    company_id = uuid.uuid4()
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.uuid4()))
    statement = sync_delivery.build_sync_entity_scope_statement(
        None, auth, company_id, "inventory_location"
    )
    sql = str(statement)
    assert statement.column_descriptions[0]["entity"] is InventoryLocation
    assert calls == [(company_id, "sync.delivery.inventory_location")]
    assert "inventory_locations.company_id" in sql
    assert "inventory_locations.site_id" in sql
    assert "inventory_locations.project_id" in sql
    assert "inventory.locations.read" in statement.compile().params.values()


def test_inventory_location_policy_is_scoped_and_inbound_disabled():
    policy = get_sync_entity_policy("inventory_location")
    assert policy.delivery_permission == "sync.delivery.inventory_location"
    assert policy.read_permission == "inventory.locations.read"
    assert policy.scope_kind == "inventory_location"
    assert policy.create_permission == "inventory.locations.manage"
    assert policy.update_permission is None
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_location", "create", {"location_code": "C1"})


def test_inventory_item_delivery_serializer_is_explicit_and_json_compatible():
    from app.models import InventoryItem

    now = datetime.now(timezone.utc)
    item = InventoryItem(
        id=uuid.uuid4(), company_id=uuid.uuid4(), item_code="DIESEL-200L",
        name="Diesel 200 L Drum", description="Bulk fuel container",
        category="fuel", manufacturer="Example", manufacturer_part_number="D200",
        barcode="123456", stock_method="full_empty_containers", base_unit="drum",
        package_description="200 litre drum", container_capacity_litres=Decimal("200"),
        minimum_stock_threshold=Decimal("2"), is_active=True,
        created_by_user_id=uuid.uuid4(), created_at=now, updated_at=now,
    )
    payload = serialize_sync_entity("inventory_item", item)
    assert set(payload) == SYNC_ENTITY_POLICIES["inventory_item"].delivery_fields
    assert payload["item_code"] == "DIESEL-200L"
    assert payload["container_capacity_litres"] == "200.000"
    assert payload["minimum_stock_threshold"] == "2.000"
    assert "created_by_user_id" not in payload


def test_inventory_item_scope_resolver_is_company_bound_and_permission_gated(monkeypatch):
    from app.models import InventoryItem
    import app.services.sync_delivery as sync_delivery

    calls = []
    monkeypatch.setattr(
        sync_delivery,
        "require_company_permission",
        lambda db, auth, company_id, permission: calls.append(
            (company_id, permission)
        ),
    )
    company_id = uuid.uuid4()
    statement = sync_delivery.build_sync_entity_scope_statement(
        None, None, company_id, "inventory_item"
    )
    assert statement.column_descriptions[0]["entity"] is InventoryItem
    assert calls == [
        (company_id, "sync.delivery.inventory_item"),
        (company_id, "inventory.items.read"),
    ]
    assert "inventory_items.company_id" in str(statement)


def test_inventory_item_policy_is_catalogue_only_and_inbound_disabled():
    policy = get_sync_entity_policy("inventory_item")
    assert policy.delivery_permission == "sync.delivery.inventory_item"
    assert policy.read_permission == "inventory.items.read"
    assert policy.scope_kind == "inventory_item"
    assert policy.create_permission == "inventory.items.manage"
    assert policy.update_permission is None
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("inventory_item", "create", {"item_code": "DIESEL"})
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(None, None, uuid.uuid4(), "inventory_item")


def test_delivery_serializer_rejects_model_entity_mismatch():
    with pytest.raises(ValueError, match="No delivery serializer"):
        serialize_sync_entity("employee", SimpleNamespace(id=uuid.uuid4()))


@pytest.mark.parametrize(
    "entity_type", [
        "site", "department", "position", "reference_category", "inventory_item",
        "reference_item", "reference_item_version", "employment_assignment",
        "employment_period", "employment_status_event",
        "project_site_assignment", "project_department_assignment",
        "project_team_appointment", "employee", "project", "task",
    ]
)
def test_android_delivery_entry_point_fails_closed_while_policy_disabled(
    entity_type,
):
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(
            None, None, uuid.uuid4(), entity_type
        )




def test_delivery_ledger_entry_point_rejects_android_disabled_policy():
    company_id = uuid.uuid4()
    record_id = uuid.uuid4()
    state = SimpleNamespace(snapshot_required=False, company_id=company_id)
    event = SimpleNamespace(
        company_id=company_id,
        is_tombstone=False,
        operation_type="update",
        entity_id=record_id,
        entity_type="employee",
    )
    record = SimpleNamespace(id=record_id, company_id=company_id)

    with pytest.raises(ValueError, match="Android delivery is not enabled"):
        record_device_delivery(
            None,
            state=state,
            event=event,
            record=record,
        )


def test_task_policy_is_read_only_and_android_delivery_remains_disabled():
    policy = get_sync_entity_policy("task")
    assert policy.delivery_permission == "sync.delivery.task"
    assert policy.read_permission == "tasks.read"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    assert "sync.delivery.task" in PERMISSIONS
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("task", "update", {"title": "Changed"})
    with pytest.raises(ValidationError, match="Inbound changes are disabled"):
        SyncChangeSubmission(**_submission(
            entity_type="task", payload={"title": "Changed"}
        ))
    assert validate_sync_payload(
        "task", "update", {"status": "approved"}, purpose="outbox"
    ) == {"status": "approved"}




def test_task_assignment_history_projection_redacts_both_employee_references():
    from app.models import OperationalTaskAssignmentHistory

    now = datetime.now(timezone.utc)
    previous_id = uuid.uuid4()
    new_id = uuid.uuid4()
    history = OperationalTaskAssignmentHistory(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_id=uuid.uuid4(), previous_employee_id=previous_id,
        new_employee_id=new_id, assigned_by_user_id=uuid.uuid4(),
        assigned_at=now, reason="Private assignment reason", created_at=now,
        updated_at=now,
    )
    restricted = serialize_sync_entity(
        "task_assignment_history", history,
        context=SyncSerializationContext(visible_employee_ids=frozenset()),
    )
    assert set(restricted) == SYNC_ENTITY_POLICIES["task_assignment_history"].delivery_fields
    assert restricted["previous_employee_id"] is None
    assert restricted["previous_employee_visibility"] == "restricted"
    assert restricted["new_employee_id"] is None
    assert restricted["new_employee_visibility"] == "restricted"
    assert "reason" not in restricted
    assert "assigned_by_user_id" not in restricted

    partial = serialize_sync_entity(
        "task_assignment_history", history,
        context=SyncSerializationContext(visible_employee_ids=frozenset({new_id})),
    )
    assert partial["previous_employee_id"] is None
    assert partial["previous_employee_visibility"] == "restricted"
    assert partial["new_employee_id"] == str(new_id)
    assert partial["new_employee_visibility"] == "visible"

    initial = OperationalTaskAssignmentHistory(
        id=uuid.uuid4(), company_id=history.company_id, project_id=history.project_id,
        task_id=history.task_id, previous_employee_id=None, new_employee_id=new_id,
        assigned_by_user_id=uuid.uuid4(), assigned_at=now, reason="Private",
        created_at=now, updated_at=now,
    )
    initial_payload = serialize_sync_entity(
        "task_assignment_history", initial,
        context=SyncSerializationContext(visible_employee_ids=frozenset()),
    )
    assert initial_payload["previous_employee_id"] is None
    assert initial_payload["previous_employee_visibility"] == "none"


def test_task_assignment_history_policy_is_read_only_and_android_disabled():
    policy = get_sync_entity_policy("task_assignment_history")
    assert policy.delivery_permission == "sync.delivery.task_assignment_history"
    assert policy.read_permission == "tasks.read"
    assert policy.scope_kind == "task_assignment_history"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload(
            "task_assignment_history", "create", {"task_id": str(uuid.uuid4())}
        )
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(
            None, None, uuid.uuid4(), "task_assignment_history"
        )


def test_task_contributor_projection_redacts_employee_without_employees_read():
    now = datetime.now(timezone.utc)
    employee_id = uuid.uuid4()
    contributor = OperationalTaskContributor(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_id=uuid.uuid4(), employee_id=employee_id,
        contribution_role="Sensitive free text must not sync",
        notes="Private notes must not sync", added_by_user_id=uuid.uuid4(),
        added_at=now, ended_by_user_id=uuid.uuid4(), ended_at=now,
        end_reason="Private reason must not sync", created_at=now, updated_at=now,
    )
    restricted = serialize_sync_entity(
        "task_contributor", contributor,
        context=SyncSerializationContext(visible_employee_ids=frozenset()),
    )
    assert set(restricted) == SYNC_ENTITY_POLICIES["task_contributor"].delivery_fields
    assert restricted["employee_id"] is None
    assert restricted["employee_visibility"] == "restricted"
    assert "notes" not in restricted
    assert "contribution_role" not in restricted
    assert "end_reason" not in restricted
    assert "added_by_user_id" not in restricted
    assert "ended_by_user_id" not in restricted

    visible = serialize_sync_entity(
        "task_contributor", contributor,
        context=SyncSerializationContext(visible_employee_ids=frozenset({employee_id})),
    )
    assert visible["employee_id"] == str(employee_id)
    assert visible["employee_visibility"] == "visible"


def test_task_contributor_policy_is_read_only_and_android_disabled(monkeypatch):
    from dataclasses import replace

    policy = get_sync_entity_policy("task_contributor")
    assert policy.delivery_permission == "sync.delivery.task_contributor"
    assert policy.read_permission == "tasks.read"
    assert policy.scope_kind == "task_contributor"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("task_contributor", "create", {"task_id": str(uuid.uuid4())})
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(None, None, uuid.uuid4(), "task_contributor")


def test_task_dependency_projection_excludes_reason_and_actor_identities():
    from app.models import OperationalTaskDependency

    now = datetime.now(timezone.utc)
    dependency = OperationalTaskDependency(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        prerequisite_task_id=uuid.uuid4(), dependent_task_id=uuid.uuid4(),
        relationship_type="finish_to_start", lag_days=2, reason="Private reason.",
        created_by_user_id=uuid.uuid4(), is_active=False,
        ended_by_user_id=uuid.uuid4(), ended_at=now,
        created_at=now, updated_at=now,
        end_reason="Private end reason.",
    )
    payload = serialize_sync_entity("task_dependency", dependency)
    assert set(payload) == SYNC_ENTITY_POLICIES["task_dependency"].delivery_fields
    assert payload["relationship_type"] == "finish_to_start"
    assert payload["lag_days"] == 2
    assert payload["is_active"] is False
    assert payload["ended_at"] == now.isoformat()
    assert "reason" not in payload
    assert "end_reason" not in payload
    assert "created_by_user_id" not in payload
    assert "ended_by_user_id" not in payload


def test_task_dependency_is_read_only_and_android_delivery_requires_task_root(monkeypatch):
    from dataclasses import replace

    from app.services.sync_delivery import build_android_delivery_statement

    policy = get_sync_entity_policy("task_dependency")
    assert policy.update_fields == frozenset({"is_active", "ended_at"})
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload(
            "task_dependency", "create", {"relationship_type": "finish_to_start"}
        )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task_dependency",
        replace(policy, android_enabled=True),
    )
    with pytest.raises(HTTPException, match="Task root delivery to be enabled"):
        build_android_delivery_statement(None, None, uuid.uuid4(), "task_dependency")


def test_task_status_history_projection_excludes_actor_and_reason():
    from app.models import OperationalTaskStatusHistory

    now = datetime.now(timezone.utc)
    history = OperationalTaskStatusHistory(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_id=uuid.uuid4(), previous_status="approved", new_status="assigned",
        changed_at=now, changed_by_user_id=uuid.uuid4(),
        reason="Private management reason must not be synchronised.",
        created_at=now, updated_at=now,
    )
    payload = serialize_sync_entity("task_status_history", history)
    assert set(payload) == SYNC_ENTITY_POLICIES["task_status_history"].delivery_fields
    assert payload["previous_status"] == "approved"
    assert payload["new_status"] == "assigned"
    assert payload["changed_at"] == now.isoformat()
    assert "changed_by_user_id" not in payload
    assert "reason" not in payload



def test_task_status_history_delta_requires_parent_task_in_device_manifest(api_context, monkeypatch):
    from dataclasses import replace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        CompanyMembership, OperationalTaskStatusHistory, Permission, Project,
        RolePermission,
    )
    from app.services.sync_delivery_ledger import (
        get_or_refresh_device_delivery_state,
        scan_android_device_outbox,
    )
    from app.services.sync_events import record_task_status_history_sync_event

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task_status_history",
        replace(SYNC_ENTITY_POLICIES["task_status_history"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))

    with SessionLocal() as db:
        role_id = uuid.UUID(api_context["role_id"])
        for code, description in (
            ("sync.delivery.task", "Task sync delivery"),
            ("sync.delivery.task_status_history", "Task history sync delivery"),
        ):
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(
                    code=code, name=description, description=description,
                )
                db.add(permission)
                db.flush()
            _ensure_role_permission(db, role_id, permission.id)
        project = Project(
            company_id=company_id,
            code=f"HISTORY-PARENT-{uuid.uuid4().hex[:8]}",
            name="History parent cache test",
        )
        db.add(project)
        db.flush()
        task = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"HISTORY-{uuid.uuid4().hex[:8]}",
            title="Check parent cache", category_code="TEST",
            issuing_authority_user_id=user_id, created_by_user_id=user_id,
        )
        db.add(task)
        db.flush()
        now = datetime.now(timezone.utc)
        history = OperationalTaskStatusHistory(
            company_id=company_id, project_id=project.id, task_id=task.id,
            previous_status=None, new_status="proposed", changed_at=now,
            changed_by_user_id=user_id, reason="Must not be delivered.",
        )
        db.add(history)
        db.flush()
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        state.snapshot_required = False
        state.last_scope_validation_date = db.scalar(select(func.current_date()))
        record_task_status_history_sync_event(
            db, history=history, actor_user_id=user_id
        )
        db.flush()

        result = scan_android_device_outbox(
            db, device=device, auth=auth, limit=100
        )
        assert result["snapshot_required"] is True
        assert state.policy_epoch == 2
        assert state.snapshot_required is True
        db.rollback()



def test_task_dependency_delta_requires_both_parent_tasks_in_device_manifest(api_context, monkeypatch):
    from dataclasses import replace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        OperationalTaskDependency, Permission, Project, RolePermission,
        SyncDeviceDeliveredEntity,
    )
    from app.services.sync_delivery_ledger import (
        get_or_refresh_device_delivery_state,
        scan_android_device_outbox,
    )
    from app.services.sync_events import record_task_dependency_sync_event

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task_dependency",
        replace(SYNC_ENTITY_POLICIES["task_dependency"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))

    with SessionLocal() as db:
        role_id = uuid.UUID(api_context["role_id"])
        for code, description in (
            ("sync.delivery.task", "Task sync delivery"),
            ("sync.delivery.task_dependency", "Task dependency sync delivery"),
        ):
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(
                    code=code, name=description, description=description,
                )
                db.add(permission)
                db.flush()
            _ensure_role_permission(db, role_id, permission.id)
        project = Project(
            company_id=company_id,
            code=f"DEPENDENCY-PARENT-{uuid.uuid4().hex[:8]}",
            name="Dependency parent cache test",
        )
        db.add(project)
        db.flush()
        prerequisite = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"PREREQ-{uuid.uuid4().hex[:8]}",
            title="Prerequisite", category_code="TEST",
            issuing_authority_user_id=user_id, created_by_user_id=user_id,
        )
        dependent = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"DEPENDENT-{uuid.uuid4().hex[:8]}",
            title="Dependent", category_code="TEST",
            issuing_authority_user_id=user_id, created_by_user_id=user_id,
        )
        db.add_all([prerequisite, dependent])
        db.flush()
        dependency = OperationalTaskDependency(
            company_id=company_id, project_id=project.id,
            prerequisite_task_id=prerequisite.id, dependent_task_id=dependent.id,
            relationship_type="finish_to_start", lag_days=0,
            reason="Private reason.", created_by_user_id=user_id,
        )
        db.add(dependency)
        db.flush()
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        state.snapshot_required = False
        state.last_scope_validation_date = db.scalar(select(func.current_date()))
        # Simulate a damaged/incomplete cache containing only one endpoint.
        db.add(SyncDeviceDeliveredEntity(
            device_id=device.id, company_id=company_id, entity_type="task",
            entity_id=prerequisite.id, policy_epoch=state.policy_epoch,
            last_delivered_company_revision=0,
        ))
        record_task_dependency_sync_event(
            db, dependency=dependency, actor_user_id=user_id,
            operation_type="create",
        )
        db.flush()

        result = scan_android_device_outbox(
            db, device=device, auth=auth, limit=100
        )
        assert result["snapshot_required"] is True
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        db.rollback()


def test_task_assignment_history_delta_requires_parent_task_in_device_manifest(api_context, monkeypatch):
    from dataclasses import replace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        Employee, OperationalTaskAssignmentHistory, Permission, Project, RolePermission,
    )
    from app.services.sync_delivery_ledger import (
        get_or_refresh_device_delivery_state, scan_android_device_outbox,
    )
    from app.services.sync_events import record_task_assignment_history_sync_event

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES, "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES, "task_assignment_history",
        replace(SYNC_ENTITY_POLICIES["task_assignment_history"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))

    with SessionLocal() as db:
        role_id = uuid.UUID(api_context["role_id"])
        for code, description in (
            ("sync.delivery.task", "Task sync delivery"),
            ("sync.delivery.task_assignment_history", "Task assignment history sync delivery"),
        ):
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(code=code, name=description, description=description)
                db.add(permission)
                db.flush()
            _ensure_role_permission(db, role_id, permission.id)
        project = Project(
            company_id=company_id, code=f"ASSIGN-PARENT-{uuid.uuid4().hex[:8]}",
            name="Assignment history parent cache test",
        )
        db.add(project)
        db.flush()
        task = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"ASSIGN-{uuid.uuid4().hex[:8]}", title="Assignment parent",
            category_code="TEST", issuing_authority_user_id=user_id,
            created_by_user_id=user_id,
        )
        employee = Employee(
            company_id=company_id, employee_number=f"ASGN-{uuid.uuid4().hex[:8]}",
            first_name="New", last_name="Owner", is_active=True,
        )
        db.add_all([task, employee])
        db.flush()
        history = OperationalTaskAssignmentHistory(
            company_id=company_id, project_id=project.id, task_id=task.id,
            previous_employee_id=None, new_employee_id=employee.id,
            assigned_by_user_id=user_id, assigned_at=datetime.now(timezone.utc),
            reason="Private assignment reason",
        )
        db.add(history)
        db.flush()
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        state.snapshot_required = False
        state.last_scope_validation_date = db.scalar(select(func.current_date()))
        record_task_assignment_history_sync_event(
            db, history=history, actor_user_id=user_id
        )
        db.flush()

        result = scan_android_device_outbox(db, device=device, auth=auth, limit=100)
        assert result["snapshot_required"] is True
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        db.rollback()


def test_task_contributor_delta_requires_parent_task_in_device_manifest(api_context, monkeypatch):
    from dataclasses import replace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        Employee, OperationalTaskContributor, Permission, Project, RolePermission,
    )
    from app.services.sync_delivery_ledger import (
        get_or_refresh_device_delivery_state, scan_android_device_outbox,
    )
    from app.services.sync_events import record_task_contributor_sync_event

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES, "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES, "task_contributor",
        replace(SYNC_ENTITY_POLICIES["task_contributor"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))

    with SessionLocal() as db:
        role_id = uuid.UUID(api_context["role_id"])
        for code, description in (
            ("sync.delivery.task", "Task sync delivery"),
            ("sync.delivery.task_contributor", "Task contributor sync delivery"),
        ):
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(code=code, name=description, description=description)
                db.add(permission)
                db.flush()
            _ensure_role_permission(db, role_id, permission.id)
        project = Project(
            company_id=company_id, code=f"CONTRIB-PARENT-{uuid.uuid4().hex[:8]}",
            name="Contributor parent cache test",
        )
        db.add(project)
        db.flush()
        task = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"CONTRIB-{uuid.uuid4().hex[:8]}", title="Contributor parent",
            category_code="TEST", issuing_authority_user_id=user_id,
            created_by_user_id=user_id,
        )
        employee = Employee(
            company_id=company_id, employee_number=f"SYNC-{uuid.uuid4().hex[:8]}",
            first_name="Support", last_name="Worker", is_active=True,
        )
        db.add_all([task, employee])
        db.flush()
        contributor = OperationalTaskContributor(
            company_id=company_id, project_id=project.id, task_id=task.id,
            employee_id=employee.id, added_by_user_id=user_id,
            added_at=datetime.now(timezone.utc),
        )
        db.add(contributor)
        db.flush()
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        state.snapshot_required = False
        state.last_scope_validation_date = db.scalar(select(func.current_date()))
        record_task_contributor_sync_event(
            db, contributor=contributor, actor_user_id=user_id,
            operation_type="create",
        )
        db.flush()

        result = scan_android_device_outbox(db, device=device, auth=auth, limit=100)
        assert result["snapshot_required"] is True
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        db.rollback()


def test_task_status_history_is_read_only_and_android_disabled(monkeypatch):
    from dataclasses import replace

    from app.services.sync_delivery import build_android_delivery_statement

    policy = get_sync_entity_policy("task_status_history")
    assert policy.create_fields == frozenset({
        "project_id", "task_id", "previous_status", "new_status", "changed_at",
    })
    assert policy.update_fields == frozenset()
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload(
            "task_status_history", "create", {"new_status": "approved"}
        )
    with pytest.raises(ValueError, match="Operation 'update' is not supported"):
        validate_sync_payload(
            "task_status_history", "update", {"new_status": "verified"},
            purpose="outbox",
        )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task_status_history",
        replace(policy, android_enabled=True),
    )
    with pytest.raises(HTTPException, match="requires Task root delivery"):
        build_android_delivery_statement(None, None, uuid.uuid4(), "task_status_history")


def test_task_serializer_is_root_only_and_redacts_independently_scoped_references():
    now = datetime.now(timezone.utc)
    employee_id = uuid.uuid4()
    revision_id = uuid.uuid4()
    stage_id = uuid.uuid4()
    activity_id = uuid.uuid4()
    location_id = uuid.uuid4()
    task = OperationalTask(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_code="ROAD-001", title="Clear access road", description="Remove vegetation",
        expected_outcome="Safe vehicle access", category_code="CIVIL", priority="high",
        completion_criteria="Road passable", planned_start_date=date(2026, 12, 3),
        target_completion_date=date(2026, 12, 5), expected_duration_hours=Decimal("12.50"),
        approval_required=True, acknowledgement_required=True, verification_required=True,
        status="assigned", responsible_employee_id=employee_id,
        plan_revision_id=revision_id, stage_id=stage_id, activity_id=activity_id,
        project_location_id=location_id, issuing_authority_user_id=uuid.uuid4(),
        created_by_user_id=uuid.uuid4(), created_at=now, updated_at=now,
    )
    context = SyncSerializationContext(
        visible_employee_ids=frozenset(),
        plan_project_ids=frozenset(),
        location_project_ids=frozenset(),
    )
    payload = serialize_sync_entity("task", task, context=context)

    assert set(payload) == SYNC_ENTITY_POLICIES["task"].delivery_fields
    assert payload["responsible_employee_id"] is None
    assert payload["responsible_employee_visibility"] == "restricted"
    assert payload["plan_revision_id"] is None
    assert payload["plan_revision_visibility"] == "restricted"
    assert payload["stage_id"] is None
    assert payload["stage_visibility"] == "restricted"
    assert payload["activity_id"] is None
    assert payload["activity_visibility"] == "restricted"
    assert payload["project_location_id"] is None
    assert payload["project_location_visibility"] == "restricted"
    assert payload["expected_duration_hours"] == "12.50"
    assert payload["planned_start_date"] == "2026-12-03"
    assert "created_by_user_id" not in payload
    assert "issuing_authority_user_id" not in payload
    assert "blocked_reason" not in payload
    assert "acknowledgement_note" not in payload


def test_task_serializer_marks_absent_and_authorised_references_correctly():
    now = datetime.now(timezone.utc)
    employee_id = uuid.uuid4()
    project_id = uuid.uuid4()
    location_id = uuid.uuid4()
    task = OperationalTask(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=project_id,
        task_code="TEST-001", title="Inspect culvert", category_code="CIVIL",
        priority="normal", approval_required=True, acknowledgement_required=False,
        verification_required=True, status="proposed", responsible_employee_id=employee_id,
        plan_revision_id=None, stage_id=None, activity_id=None, project_location_id=location_id,
        issuing_authority_user_id=uuid.uuid4(), created_by_user_id=uuid.uuid4(),
        created_at=now, updated_at=now,
    )
    context = SyncSerializationContext(
        visible_employee_ids=frozenset({employee_id}),
        plan_project_ids=frozenset({project_id}),
        location_project_ids=frozenset({project_id}),
        visible_location_pairs=frozenset({(project_id, location_id)}),
    )
    payload = serialize_sync_entity("task", task, context=context)
    assert payload["responsible_employee_id"] == str(employee_id)
    assert payload["responsible_employee_visibility"] == "visible"
    assert payload["plan_revision_visibility"] == "none"
    assert payload["stage_visibility"] == "none"
    assert payload["activity_visibility"] == "none"
    assert payload["project_location_id"] == str(location_id)
    assert payload["project_location_visibility"] == "visible"


def test_task_serializer_requires_permission_resolved_reference_context():
    task = OperationalTask(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_code="TEST-002", title="Inspect fence", category_code="CIVIL",
        priority="normal", approval_required=True, acknowledgement_required=False,
        verification_required=True, status="proposed",
        issuing_authority_user_id=uuid.uuid4(), created_by_user_id=uuid.uuid4(),
    )
    with pytest.raises(ValueError, match="permission-resolved reference context"):
        serialize_sync_entity("task", task)


def _android_device_for_context(db, context):
    from app.models import SyncDevice

    device = SyncDevice(
        company_id=uuid.UUID(context["company"]["id"]),
        membership_id=uuid.UUID(context["membership_id"]),
        installation_id=uuid.uuid4(),
        device_name="Android ledger test",
        device_type="android",
        device_token_hash="test-hash",
    )
    db.add(device)
    db.flush()
    return device


def test_android_delivery_ledger_uses_device_sequence_and_contiguous_ack(api_context, monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )

    from fastapi import HTTPException
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Project, SyncDeviceDeliveryEntry
    from app.services.sync_delivery_ledger import (
        acknowledge_device_delivery,
        advance_device_scan_watermark,
        complete_device_snapshot,
        get_or_refresh_device_delivery_state,
        list_pending_device_deliveries,
        record_device_delivery,
    )
    from app.services.sync_outbox import record_sync_outbox_event

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        assert state.snapshot_required is True
        assert state.policy_epoch == 1
        assert complete_device_snapshot(
            db, state=state, auth=auth, snapshot_revision=0, snapshot_entities=[]
        ) is True

        project = Project(
            company_id=company_id,
            code="LEDGER-01",
            name="Ledger test project",
        )
        db.add(project)
        db.flush()
        event = record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=project.id,
            operation_type="create",
            payload={"name": "Raw outbox payload must not be delivered"},
            actor_user_id=auth.user.id,
        )
        first = record_device_delivery(db, state=state, event=event, record=project)
        retry = record_device_delivery(db, state=state, event=event, record=project)
        assert first.id == retry.id
        assert first.delivery_sequence == 1
        advance_device_scan_watermark(state, through_revision=event.company_revision)

        pending = list_pending_device_deliveries(db, state=state)
        assert len(pending) == 1
        assert pending[0].delivery_sequence == 1
        assert pending[0].outbox_event_id == event.id
        assert pending[0].payload["name"] == "Ledger test project"
        assert pending[0].schema_version == SYNC_ENTITY_POLICIES["project"].delivery_schema_version
        assert "Raw outbox payload must not be delivered" not in str(pending[0].payload)

        acknowledge_device_delivery(db, state, through_sequence=1)
        assert state.last_acknowledged_sequence == 1
        with pytest.raises(HTTPException) as exc:
            acknowledge_device_delivery(db, state, through_sequence=2)
        assert exc.value.status_code == 422
        db.commit()


def test_android_delivery_entitlement_change_retires_old_epoch_and_requires_snapshot(api_context, monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        RolePermission,
        SyncDeviceDeliveryEntry,
        SyncDeviceDeliveredEntity,
    )
    from app.services.sync_delivery_ledger import (
        complete_device_snapshot,
        get_or_refresh_device_delivery_state,
        record_device_delivery,
    )
    from app.services.sync_outbox import record_sync_outbox_event

    # This test exercises the enabled delivery path; initial registry policy
    # deliberately keeps every Android entity disabled.
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        assert complete_device_snapshot(
            db, state=state, auth=auth, snapshot_revision=0, snapshot_entities=[]
        ) is True
        project = Project(
            company_id=company_id,
            code="EPOCH-01",
            name="Epoch test project",
        )
        db.add(project)
        db.flush()
        event = record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=project.id,
            operation_type="create",
            payload={"name": "Epoch test project"},
            actor_user_id=auth.user.id,
        )
        record_device_delivery(db, state=state, event=event, record=project)
        db.flush()

        projects_read = db.scalar(
            select(Permission).where(Permission.code == "projects.read")
        )
        assert projects_read is not None
        grant = db.scalar(
            select(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == projects_read.id,
            )
        )
        assert grant is not None
        db.delete(grant)
        db.flush()

        refreshed = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        assert refreshed.policy_epoch == 2
        assert refreshed.snapshot_required is True
        assert refreshed.scanned_through_revision == 0
        assert refreshed.last_acknowledged_sequence == 1
        assert db.scalar(
            select(SyncDeviceDeliveryEntry.id).where(
                SyncDeviceDeliveryEntry.device_id == device.id
            )
        ) is None
        assert db.scalar(
            select(SyncDeviceDeliveredEntity.id).where(
                SyncDeviceDeliveredEntity.device_id == device.id
            )
        ) is None
        db.commit()


def test_android_outbox_scanner_skips_filtered_events_and_forces_snapshot_on_scope_loss(api_context, monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        Project,
        RolePermission,
        SyncDeviceDeliveryEntry,
        SyncDeviceDeliveredEntity,
    )
    from app.services.sync_delivery_ledger import (
        complete_device_snapshot,
        list_pending_device_deliveries,
        scan_android_device_outbox,
    )
    from app.services.sync_outbox import record_sync_outbox_event
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        delivery_permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        assert delivery_permission is not None
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), delivery_permission.id)
        db.flush()

        from app.services.sync_delivery_ledger import get_or_refresh_device_delivery_state
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        snapshot_project = Project(
            company_id=company_id,
            code="SCAN-00",
            name="Present in initial snapshot",
        )
        db.add(snapshot_project)
        db.flush()
        assert complete_device_snapshot(
            db,
            state=state,
            auth=auth,
            snapshot_revision=0,
            snapshot_entities=[("project", snapshot_project)],
        ) is True
        assert db.scalar(
            select(SyncDeviceDeliveredEntity.id).where(
                SyncDeviceDeliveredEntity.device_id == device.id,
                SyncDeviceDeliveredEntity.entity_id == snapshot_project.id,
            )
        ) is not None

        # Employee is registered but disabled, so its event must be scanned and
        # withheld without blocking later eligible project events.
        filtered_employee = Employee(
            company_id=company_id,
            employee_number=f"SCAN-EMP-{uuid.uuid4().hex[:8]}",
            first_name="Filtered",
            last_name="Employee",
        )
        db.add(filtered_employee)
        db.flush()
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="employee",
            entity_id=filtered_employee.id,
            operation_type="create",
            payload={"first_name": filtered_employee.first_name},
            actor_user_id=auth.user.id,
        )
        project = Project(
            company_id=company_id,
            code="SCAN-01",
            name="Scanner project",
        )
        db.add(project)
        db.flush()
        project_event = record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=project.id,
            operation_type="create",
            payload={"name": "Event payload is not the delivery projection"},
            actor_user_id=auth.user.id,
        )

        first = scan_android_device_outbox(
            db, device=device, auth=auth, limit=1
        )
        assert first["scanned_count"] == 1
        assert first["skipped_count"] == 1
        assert first["delivered_count"] == 0
        assert first["has_more"] is True
        assert first["state"].scanned_through_revision == 1

        second = scan_android_device_outbox(
            db, device=device, auth=auth, limit=1
        )
        assert second["delivered_count"] == 1
        assert second["has_more"] is False
        assert second["state"].scanned_through_revision == 2
        pending = list_pending_device_deliveries(db, state=state)
        assert len(pending) == 1
        assert pending[0].outbox_event_id == project_event.id
        assert pending[0].payload["name"] == "Scanner project"

        # This record was delivered in the initial snapshot, not the delta
        # ledger. The delivered-entity register must still detect its scope loss.
        snapshot_project.is_active = False
        db.flush()
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=snapshot_project.id,
            operation_type="update",
            payload={"name": "Now outside delivery scope"},
            actor_user_id=auth.user.id,
        )
        invalidated = scan_android_device_outbox(
            db, device=device, auth=auth, limit=10
        )
        assert invalidated["snapshot_required"] is True
        assert invalidated["state"].policy_epoch == 2
        assert invalidated["state"].last_acknowledged_sequence == 1
        assert db.scalar(
            select(SyncDeviceDeliveryEntry.id).where(
                SyncDeviceDeliveryEntry.device_id == device.id
            )
        ) is None
        assert db.scalar(
            select(SyncDeviceDeliveredEntity.id).where(
                SyncDeviceDeliveredEntity.device_id == device.id
            )
        ) is None
        db.commit()


def test_sync_snapshot_transaction_keeps_revision_and_records_on_one_mvcc_view(api_context):
    """A commit after snapshot start must be absent from both data and cursor."""
    from sqlalchemy import select, text

    from app.database import SessionLocal
    from app.models import Project, SyncCompanySequence, SyncOutboxEvent
    from app.services.sync_delivery_ledger import (
        begin_consistent_sync_snapshot_transaction,
    )
    from app.services.sync_outbox import record_sync_outbox_event

    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])
    project_id = uuid.uuid4()

    with SessionLocal() as snapshot_db, SessionLocal() as writer_db:
        # The helper must reset the preflight transaction and set isolation
        # before the first data query establishes the snapshot.
        snapshot_db.scalar(select(SyncCompanySequence.last_revision).where(
            SyncCompanySequence.company_id == company_id
        ))
        with pytest.raises(RuntimeError, match="preflight transaction must be ended"):
            begin_consistent_sync_snapshot_transaction(snapshot_db)
        snapshot_db.rollback()
        begin_consistent_sync_snapshot_transaction(snapshot_db)
        isolation = snapshot_db.scalar(
            select(text("current_setting('transaction_isolation')"))
        )
        assert isolation == "repeatable read"

        revision_at_snapshot = snapshot_db.scalar(
            select(SyncCompanySequence.last_revision).where(
                SyncCompanySequence.company_id == company_id
            )
        ) or 0

        project = Project(
            id=project_id,
            company_id=company_id,
            code=f"SNAP-{uuid.uuid4().hex[:8].upper()}",
            name="Committed after snapshot began",
        )
        writer_db.add(project)
        writer_db.flush()
        event = record_sync_outbox_event(
            writer_db,
            company_id=company_id,
            entity_type="project",
            entity_id=project_id,
            operation_type="create",
            payload={"name": project.name},
            actor_user_id=actor_id,
        )
        writer_revision = event.company_revision
        writer_db.commit()

        # The repeatable-read view cannot see either half of the later commit.
        assert snapshot_db.get(Project, project_id) is None
        assert (snapshot_db.scalar(
            select(SyncCompanySequence.last_revision).where(
                SyncCompanySequence.company_id == company_id
            )
        ) or 0) == revision_at_snapshot
        assert snapshot_db.scalar(
            select(SyncOutboxEvent.id).where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.entity_id == project_id,
            )
        ) is None
        snapshot_db.commit()

    with SessionLocal() as verify_db:
        assert verify_db.get(Project, project_id) is not None
        committed_revision = verify_db.scalar(
            select(SyncCompanySequence.last_revision).where(
                SyncCompanySequence.company_id == company_id
            )
        )
        assert committed_revision == writer_revision
        assert verify_db.scalar(
            select(SyncOutboxEvent.id).where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.entity_id == project_id,
            )
        ) is not None

    # A transaction that committed before snapshot start must appear in both
    # the entity view and the captured company revision.
    prior_project_id = uuid.uuid4()
    with SessionLocal() as writer_db, SessionLocal() as snapshot_db:
        prior_project = Project(
            id=prior_project_id,
            company_id=company_id,
            code=f"SNAP-{uuid.uuid4().hex[:8].upper()}",
            name="Committed before snapshot began",
        )
        writer_db.add(prior_project)
        writer_db.flush()
        prior_event = record_sync_outbox_event(
            writer_db,
            company_id=company_id,
            entity_type="project",
            entity_id=prior_project_id,
            operation_type="create",
            payload={"name": prior_project.name},
            actor_user_id=actor_id,
        )
        prior_revision = prior_event.company_revision
        writer_db.commit()

        begin_consistent_sync_snapshot_transaction(snapshot_db)
        visible_revision = snapshot_db.scalar(
            select(SyncCompanySequence.last_revision).where(
                SyncCompanySequence.company_id == company_id
            )
        )
        assert visible_revision == prior_revision
        assert snapshot_db.get(Project, prior_project_id) is not None
        snapshot_db.commit()


def test_sync_snapshot_transaction_refuses_pending_orm_writes(api_context):
    from app.database import SessionLocal
    from app.models import Project
    from app.services.sync_delivery_ledger import (
        begin_consistent_sync_snapshot_transaction,
    )

    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        pending = Project(
            company_id=company_id,
            code=f"PENDING-{uuid.uuid4().hex[:8].upper()}",
            name="Must not be silently discarded",
        )
        db.add(pending)
        with pytest.raises(RuntimeError, match="pending ORM writes"):
            begin_consistent_sync_snapshot_transaction(db)
        assert pending in db.new

        db.flush()
        with pytest.raises(RuntimeError, match="preflight transaction must be ended"):
            begin_consistent_sync_snapshot_transaction(db)
        assert db.get(Project, pending.id) is pending
        db.rollback()


def _enable_project_android_snapshot(db, context, monkeypatch):
    from dataclasses import replace

    from sqlalchemy import select

    from app.models import Permission, RolePermission
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    permission = db.scalar(
        select(Permission).where(Permission.code == "sync.delivery.project")
    )
    assert permission is not None
    _ensure_role_permission(db, uuid.UUID(context["role_id"]), permission.id)
    db.flush()


def test_staged_snapshot_is_paged_immutably_and_acknowledgement_activates_cursor(
    api_context, monkeypatch
):
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Project, SyncDeviceDeliveryState, SyncDeviceSnapshot
    from app.services.sync_delivery_ledger import begin_consistent_sync_snapshot_transaction
    from app.services.sync_snapshot import (
        acknowledge_device_snapshot,
        list_device_snapshot_page,
        stage_device_snapshot,
    )

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        _enable_project_android_snapshot(db, api_context, monkeypatch)
        device = _android_device_for_context(db, api_context)
        project = Project(
            company_id=company_id,
            code="SNAPSHOT-01",
            name="Snapshot-staged project",
        )
        db.add(project)
        db.commit()
        device_id = device.id

        begin_consistent_sync_snapshot_transaction(db)
        snapshot = stage_device_snapshot(
            db, device_id=device_id, auth=auth
        )
        snapshot_id = snapshot.id
        assert snapshot.status == "ready"
        assert snapshot.item_count == 1
        assert len(snapshot.manifest_sha256) == 64
        db.commit()

    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        page = list_device_snapshot_page(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            offset=0,
            limit=500,
        )
        assert page["snapshot_id"] == snapshot_id
        assert page["next_offset"] is None
        assert page["items"][0]["payload"]["name"] == "Snapshot-staged project"
        db.commit()

    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        acknowledged = acknowledge_device_snapshot(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            acknowledged_item_count=1,
            acknowledged_manifest_sha256=page["manifest_sha256"],
        )
        assert acknowledged is True
        state = db.scalar(
            select(SyncDeviceDeliveryState).where(
                SyncDeviceDeliveryState.device_id == device_id
            )
        )
        assert state.snapshot_required is False
        assert state.scanned_through_revision == page["snapshot_revision"]
        stored_snapshot = db.get(SyncDeviceSnapshot, snapshot_id)
        assert stored_snapshot.status == "acknowledged"
        db.commit()

    # A repeated acknowledgement after a lost response is idempotent.
    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        assert acknowledge_device_snapshot(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            acknowledged_item_count=1,
            acknowledged_manifest_sha256=page["manifest_sha256"],
        ) is True
        db.commit()


def test_staged_snapshot_manifest_and_items_are_database_immutable(api_context, monkeypatch):
    from types import SimpleNamespace

    import pytest
    from sqlalchemy import select
    from sqlalchemy.exc import DBAPIError

    from app.database import SessionLocal
    from app.models import Project, SyncDeviceSnapshot, SyncDeviceSnapshotItem
    from app.services.sync_delivery_ledger import begin_consistent_sync_snapshot_transaction
    from app.services.sync_snapshot import stage_device_snapshot

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        _enable_project_android_snapshot(db, api_context, monkeypatch)
        device = _android_device_for_context(db, api_context)
        db.add(Project(company_id=company_id, code="SNAPSHOT-IMMUTABLE", name="Immutable"))
        db.commit()
        device_id = device.id
        begin_consistent_sync_snapshot_transaction(db)
        snapshot = stage_device_snapshot(db, device_id=device_id, auth=auth)
        snapshot_id = snapshot.id
        db.commit()

    with SessionLocal() as db:
        item = db.scalar(
            select(SyncDeviceSnapshotItem).where(
                SyncDeviceSnapshotItem.snapshot_id == snapshot_id
            )
        )
        item.payload = {"id": "tampered"}
        with pytest.raises(DBAPIError, match="Staged sync snapshot items are immutable"):
            db.flush()
        db.rollback()

    with SessionLocal() as db:
        snapshot = db.get(SyncDeviceSnapshot, snapshot_id)
        snapshot.snapshot_revision += 1
        with pytest.raises(DBAPIError, match="Staged sync snapshot manifest fields are immutable"):
            db.flush()
        db.rollback()

    # Once the manifest becomes ready, no additional item can be inserted.
    with SessionLocal() as db:
        snapshot = db.get(SyncDeviceSnapshot, snapshot_id)
        late_item = SyncDeviceSnapshotItem(
            snapshot_id=snapshot.id,
            ordinal=snapshot.item_count,
            device_id=snapshot.device_id,
            company_id=snapshot.company_id,
            entity_type="project",
            entity_id=uuid.uuid4(),
            payload={"id": "late-insert"},
        )
        db.add(late_item)
        with pytest.raises(
            DBAPIError,
            match="Snapshot items can only be inserted while the manifest is building",
        ):
            db.flush()
        db.rollback()


def test_staged_snapshot_acknowledgement_invalidates_when_scope_data_changes(
    api_context, monkeypatch
):
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Project, SyncDeviceDeliveryState, SyncDeviceSnapshot
    from app.services.sync_delivery_ledger import begin_consistent_sync_snapshot_transaction
    from app.services.sync_snapshot import (
        acknowledge_device_snapshot,
        list_device_snapshot_page,
        stage_device_snapshot,
    )

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        _enable_project_android_snapshot(db, api_context, monkeypatch)
        device = _android_device_for_context(db, api_context)
        project = Project(
            company_id=company_id,
            code="SNAPSHOT-02",
            name="Will leave delivery scope",
        )
        db.add(project)
        db.commit()
        device_id = device.id
        project_id = project.id

        begin_consistent_sync_snapshot_transaction(db)
        snapshot = stage_device_snapshot(db, device_id=device_id, auth=auth)
        snapshot_id = snapshot.id
        manifest_digest = snapshot.manifest_sha256
        db.commit()

    # Confirm the complete snapshot page was requested before changing scope.
    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        page = list_device_snapshot_page(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            offset=0,
            limit=500,
        )
        assert page["item_count"] == 1
        db.commit()

    # Simulate an underlying visibility change that does not alter role grants.
    with SessionLocal() as db:
        project = db.get(Project, project_id)
        project.is_active = False
        db.commit()

    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        acknowledged = acknowledge_device_snapshot(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            acknowledged_item_count=1,
            acknowledged_manifest_sha256=manifest_digest,
        )
        assert acknowledged is False
        state = db.scalar(
            select(SyncDeviceDeliveryState).where(
                SyncDeviceDeliveryState.device_id == device_id
            )
        )
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        stored_snapshot = db.get(SyncDeviceSnapshot, snapshot_id)
        assert stored_snapshot.status == "invalidated"
        db.commit()


def test_snapshot_acknowledgement_requires_every_fixed_page_to_be_requested(
    api_context, monkeypatch
):
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.database import SessionLocal
    from app.models import Project
    from app.services.sync_delivery_ledger import begin_consistent_sync_snapshot_transaction
    import app.services.sync_snapshot as snapshot_service

    monkeypatch.setattr(snapshot_service, "SNAPSHOT_PAGE_MAX_ITEMS", 1)
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        _enable_project_android_snapshot(db, api_context, monkeypatch)
        device = _android_device_for_context(db, api_context)
        db.add_all([
            Project(company_id=company_id, code="SNAPSHOT-PAGE-01", name="Page one"),
            Project(company_id=company_id, code="SNAPSHOT-PAGE-02", name="Page two"),
        ])
        db.commit()
        device_id = device.id
        begin_consistent_sync_snapshot_transaction(db)
        snapshot = snapshot_service.stage_device_snapshot(
            db, device_id=device_id, auth=auth
        )
        snapshot_id = snapshot.id
        manifest_digest = snapshot.manifest_sha256
        db.commit()

    with SessionLocal() as db:
        begin_consistent_sync_snapshot_transaction(db)
        first_page = snapshot_service.list_device_snapshot_page(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            offset=0,
            limit=1,
        )
        first_name = first_page["items"][0]["payload"]["name"]
        assert first_name in {"Page one", "Page two"}
        with pytest.raises(HTTPException) as exc:
            snapshot_service.acknowledge_device_snapshot(
                db,
                device_id=device_id,
                snapshot_id=snapshot_id,
                auth=auth,
                acknowledged_item_count=2,
                acknowledged_manifest_sha256=manifest_digest,
            )
        assert exc.value.status_code == 409

        second_page = snapshot_service.list_device_snapshot_page(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            offset=1,
            limit=1,
        )
        second_name = second_page["items"][0]["payload"]["name"]
        assert second_name in {"Page one", "Page two"}
        assert second_name != first_name
        assert snapshot_service.acknowledge_device_snapshot(
            db,
            device_id=device_id,
            snapshot_id=snapshot_id,
            auth=auth,
            acknowledged_item_count=2,
            acknowledged_manifest_sha256=manifest_digest,
        ) is True
        db.commit()


def test_entitlement_change_invalidates_pending_staged_snapshot(api_context, monkeypatch):
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        Project,
        RolePermission,
        SyncDevice,
        SyncDeviceSnapshot,
    )
    from app.services.sync_delivery_ledger import (
        begin_consistent_sync_snapshot_transaction,
        get_or_refresh_device_delivery_state,
    )
    from app.services.sync_snapshot import stage_device_snapshot

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        _enable_project_android_snapshot(db, api_context, monkeypatch)
        device = _android_device_for_context(db, api_context)
        db.add(Project(company_id=company_id, code="SNAPSHOT-REVOKE", name="Revoke pending"))
        db.commit()
        device_id = device.id
        begin_consistent_sync_snapshot_transaction(db)
        snapshot = stage_device_snapshot(db, device_id=device_id, auth=auth)
        snapshot_id = snapshot.id
        db.commit()

    with SessionLocal() as db:
        projects_read = db.scalar(
            select(Permission).where(Permission.code == "projects.read")
        )
        grant = db.scalar(
            select(RolePermission).where(
                RolePermission.role_id == uuid.UUID(api_context["role_id"]),
                RolePermission.permission_id == projects_read.id,
            )
        )
        db.delete(grant)
        db.flush()
        device = db.get(SyncDevice, device_id)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        stored_snapshot = db.get(SyncDeviceSnapshot, snapshot_id)
        assert state.policy_epoch == 2
        assert state.snapshot_required is True
        assert stored_snapshot.status == "invalidated"
        db.commit()


def test_android_snapshot_http_workflow_revalidates_and_commits_each_stage(
    api_context, monkeypatch
):
    from dataclasses import replace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Permission, Project, RolePermission, SyncDevice
    from app.security import hash_sync_device_credential
    from app.sync_policy import SYNC_ENTITY_POLICIES
    from tests.test_api import client

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    device_credential = "snapshot-http-test-credential-0123456789"
    with SessionLocal() as db:
        delivery_permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), delivery_permission.id)
        device = SyncDevice(
            company_id=company_id,
            membership_id=uuid.UUID(api_context["membership_id"]),
            installation_id=uuid.uuid4(),
            device_name="Snapshot HTTP test",
            device_type="android",
            device_token_hash=hash_sync_device_credential(device_credential),
        )
        project = Project(
            company_id=company_id,
            code="SNAPSHOT-HTTP-01",
            name="HTTP snapshot project",
        )
        db.add_all([device, project])
        db.commit()
        device_id = device.id

    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": device_credential,
    }
    created = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots",
        headers=headers,
    )
    assert created.status_code == 201, created.text
    snapshot = created.json()
    assert snapshot["item_count"] == 1
    assert snapshot["page_size"] == 500

    page = client.get(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot['snapshot_id']}/pages",
        params={"offset": 0},
        headers=headers,
    )
    assert page.status_code == 200, page.text
    assert page.json()["items"][0]["payload"]["name"] == "HTTP snapshot project"

    acknowledgement_body = {
        "item_count": snapshot["item_count"],
        "manifest_sha256": snapshot["manifest_sha256"],
    }
    acknowledged = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot['snapshot_id']}/acknowledge",
        json=acknowledgement_body,
        headers=headers,
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["acknowledged"] is True
    assert acknowledged.json()["snapshot_required"] is False

    retry = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot['snapshot_id']}/acknowledge",
        json=acknowledgement_body,
        headers=headers,
    )
    assert retry.status_code == 200, retry.text
    assert retry.json()["acknowledged"] is True


def test_snapshot_page_endpoint_invalidates_before_sending_records_that_left_scope(
    api_context, monkeypatch
):
    from dataclasses import replace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        Project,
        RolePermission,
        SyncDevice,
        SyncDeviceDeliveryState,
        SyncDeviceSnapshot,
    )
    from app.security import hash_sync_device_credential
    from app.sync_policy import SYNC_ENTITY_POLICIES
    from tests.test_api import client

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    credential = "snapshot-page-scope-test-credential-12345"
    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), permission.id)
        device = SyncDevice(
            company_id=company_id,
            membership_id=uuid.UUID(api_context["membership_id"]),
            installation_id=uuid.uuid4(),
            device_name="Snapshot scope revocation test",
            device_type="android",
            device_token_hash=hash_sync_device_credential(credential),
        )
        project = Project(
            company_id=company_id,
            code="SNAPSHOT-SCOPE-HTTP",
            name="Must not be sent after scope loss",
        )
        db.add_all([device, project])
        db.commit()
        device_id = device.id
        project_id = project.id

    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }
    created = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots",
        headers=headers,
    )
    assert created.status_code == 201, created.text
    snapshot_id = created.json()["snapshot_id"]

    with SessionLocal() as db:
        project = db.get(Project, project_id)
        project.is_active = False
        db.commit()

    page = client.get(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot_id}/pages",
        params={"offset": 0},
        headers=headers,
    )
    assert page.status_code == 409, page.text
    with SessionLocal() as db:
        state = db.get(SyncDeviceDeliveryState, device_id)
        snapshot = db.get(SyncDeviceSnapshot, uuid.UUID(snapshot_id))
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        assert snapshot.status == "invalidated"


def test_snapshot_cleanup_expires_and_purges_terminal_payloads_in_bounded_batches(api_context):
    from datetime import timedelta

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        SyncDevice,
        SyncDeviceSnapshot,
        SyncDeviceSnapshotItem,
        SyncDeviceSnapshotPageRead,
    )
    from app.services.sync_snapshot import cleanup_device_snapshots

    company_id = uuid.UUID(api_context["company"]["id"])
    now = datetime.now(timezone.utc)
    digest = __import__("hashlib").sha256(b"[]").hexdigest()
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        old_snapshot = SyncDeviceSnapshot(
            device_id=device.id,
            company_id=company_id,
            policy_epoch=1,
            policy_fingerprint="a" * 64,
            snapshot_revision=0,
            status="building",
            item_count=0,
            manifest_sha256=digest,
            created_at=datetime(2000, 1, 1, tzinfo=timezone.utc),
            expires_at=now - timedelta(days=8) + timedelta(minutes=1),
        )
        recent_snapshot = SyncDeviceSnapshot(
            device_id=device.id,
            company_id=company_id,
            policy_epoch=1,
            policy_fingerprint="b" * 64,
            snapshot_revision=0,
            status="building",
            item_count=0,
            manifest_sha256=digest,
            created_at=now - timedelta(days=1),
            expires_at=now - timedelta(days=1) + timedelta(minutes=1),
        )
        db.add_all([old_snapshot, recent_snapshot])
        db.flush()
        old_snapshot.status = "ready"
        recent_snapshot.status = "ready"
        db.flush()
        old_id = old_snapshot.id
        recent_id = recent_snapshot.id
        db.add(
            SyncDeviceSnapshotPageRead(
                snapshot_id=old_id,
                page_number=0,
                device_id=device.id,
                company_id=company_id,
            )
        )
        db.commit()

    with SessionLocal() as db:
        result = cleanup_device_snapshots(
            db, now=now, terminal_retention_days=7, batch_size=1
        )
        assert result["expired_count"] >= 2
        assert result["purged_count"] == 1
        assert db.get(SyncDeviceSnapshot, old_id) is None
        recent = db.get(SyncDeviceSnapshot, recent_id)
        assert recent.status == "expired"
        assert db.scalar(
            select(SyncDeviceSnapshotPageRead.snapshot_id).where(
                SyncDeviceSnapshotPageRead.snapshot_id == old_id
            )
        ) is None
        db.commit()


def test_android_snapshot_creation_stays_closed_while_all_entities_are_disabled(
    api_context,
):
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import SyncDevice, SyncDeviceDeliveryState
    from app.security import hash_sync_device_credential
    from tests.test_api import client

    credential = "snapshot-disabled-policy-test-credential-12345"
    with SessionLocal() as db:
        device = SyncDevice(
            company_id=uuid.UUID(api_context["company"]["id"]),
            membership_id=uuid.UUID(api_context["membership_id"]),
            installation_id=uuid.uuid4(),
            device_name="Snapshot disabled-policy test",
            device_type="android",
            device_token_hash=hash_sync_device_credential(credential),
        )
        db.add(device)
        db.commit()
        device_id = device.id

    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }
    response = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots",
        headers=headers,
    )
    assert response.status_code == 403
    assert "Android snapshot creation is not enabled" in response.text

    snapshot_id = uuid.uuid4()
    page = client.get(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot_id}/pages",
        headers=headers,
    )
    assert page.status_code == 403
    assert "Android snapshot page delivery is not enabled" in page.text

    acknowledgement = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot_id}/acknowledge",
        json={"item_count": 0, "manifest_sha256": "a" * 64},
        headers=headers,
    )
    assert acknowledgement.status_code == 403
    assert "Android snapshot acknowledgement is not enabled" in acknowledgement.text

    # Rejected snapshot routes must not leave behind a half-created delivery state.
    with SessionLocal() as db:
        assert db.scalar(
            select(SyncDeviceDeliveryState.device_id).where(
                SyncDeviceDeliveryState.device_id == device_id
            )
        ) is None


def test_android_delta_http_workflow_is_sequenced_and_invalidates_on_scope_loss(
    api_context, monkeypatch
):
    from dataclasses import replace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        Project,
        RolePermission,
        SyncDevice,
        SyncDeviceDeliveryEntry,
        SyncDeviceDeliveryState,
    )
    from app.security import hash_sync_device_credential
    from app.services.sync_outbox import record_sync_outbox_event
    from app.sync_policy import SYNC_ENTITY_POLICIES
    from tests.test_api import client

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    company_id = uuid.UUID(api_context["company"]["id"])
    credential = "android-delta-http-test-credential-123456"
    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), permission.id)
        device = SyncDevice(
            company_id=company_id,
            membership_id=uuid.UUID(api_context["membership_id"]),
            installation_id=uuid.uuid4(),
            device_name="Android delta HTTP test",
            device_type="android",
            device_token_hash=hash_sync_device_credential(credential),
        )
        snapshot_project = Project(
            company_id=company_id,
            code="DELTA-SNAPSHOT-01",
            name="Initially delivered project",
        )
        db.add_all([device, snapshot_project])
        db.flush()
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=snapshot_project.id,
            operation_type="create",
            payload={"name": "Raw initial event payload"},
            actor_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.commit()
        device_id = device.id
        snapshot_project_id = snapshot_project.id

    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }
    created = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots",
        headers=headers,
    )
    assert created.status_code == 201, created.text
    snapshot = created.json()
    page = client.get(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot['snapshot_id']}/pages",
        params={"offset": 0},
        headers=headers,
    )
    assert page.status_code == 200, page.text
    acknowledged_snapshot = client.post(
        f"/api/v1/sync/devices/{device_id}/snapshots/{snapshot['snapshot_id']}/acknowledge",
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": snapshot["manifest_sha256"],
        },
        headers=headers,
    )
    assert acknowledged_snapshot.status_code == 200, acknowledged_snapshot.text

    with SessionLocal() as db:
        delta_project = Project(
            company_id=company_id,
            code="DELTA-HTTP-02",
            name="Delta projection, not raw event",
        )
        db.add(delta_project)
        db.flush()
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=delta_project.id,
            operation_type="create",
            payload={"name": "Raw event payload must stay server-side"},
            actor_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.commit()

    pulled = client.get(
        f"/api/v1/sync/devices/{device_id}/delta",
        params={"limit": 10},
        headers=headers,
    )
    assert pulled.status_code == 200, pulled.text
    delta = pulled.json()
    assert delta["policy_epoch"] == 1
    assert delta["after_sequence"] == 0
    assert delta["through_sequence"] == 1
    assert delta["scanned_through_revision"] >= 2
    assert len(delta["changes"]) == 1
    assert delta["changes"][0]["delivery_sequence"] == 1
    assert delta["changes"][0]["payload"]["name"] == "Delta projection, not raw event"
    assert "Raw event payload must stay server-side" not in str(delta)

    # Repeated pulls return the same unacknowledged device-local sequence.
    retry_pull = client.get(
        f"/api/v1/sync/devices/{device_id}/delta",
        params={"limit": 10},
        headers=headers,
    )
    assert retry_pull.status_code == 200, retry_pull.text
    assert retry_pull.json()["through_sequence"] == delta["through_sequence"]
    assert retry_pull.json()["changes"] == delta["changes"]

    stale_epoch_ack = client.post(
        f"/api/v1/sync/devices/{device_id}/delta/acknowledge",
        json={"policy_epoch": 2, "through_sequence": 1},
        headers=headers,
    )
    assert stale_epoch_ack.status_code == 409, stale_epoch_ack.text
    unissued_ack = client.post(
        f"/api/v1/sync/devices/{device_id}/delta/acknowledge",
        json={"policy_epoch": 1, "through_sequence": 2},
        headers=headers,
    )
    assert unissued_ack.status_code == 422, unissued_ack.text

    acknowledged_delta = client.post(
        f"/api/v1/sync/devices/{device_id}/delta/acknowledge",
        json={"policy_epoch": delta["policy_epoch"], "through_sequence": 1},
        headers=headers,
    )
    assert acknowledged_delta.status_code == 200, acknowledged_delta.text
    assert acknowledged_delta.json()["last_acknowledged_sequence"] == 1

    # A retry after a lost acknowledgement response is idempotent.
    retry = client.post(
        f"/api/v1/sync/devices/{device_id}/delta/acknowledge",
        json={"policy_epoch": delta["policy_epoch"], "through_sequence": 1},
        headers=headers,
    )
    assert retry.status_code == 200, retry.text
    assert retry.json()["last_acknowledged_sequence"] == 1

    with SessionLocal() as db:
        snapshot_project = db.get(Project, snapshot_project_id)
        snapshot_project.is_active = False
        db.flush()
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=snapshot_project_id,
            operation_type="update",
            payload={"name": "Project no longer visible"},
            actor_user_id=uuid.UUID(api_context["user_id"]),
        )
        db.commit()

    invalidated = client.get(
        f"/api/v1/sync/devices/{device_id}/delta",
        headers=headers,
    )
    assert invalidated.status_code == 409, invalidated.text
    with SessionLocal() as db:
        state = db.get(SyncDeviceDeliveryState, device_id)
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        assert state.last_acknowledged_sequence == 1
        assert db.scalar(
            select(SyncDeviceDeliveryEntry.id).where(
                SyncDeviceDeliveryEntry.device_id == device_id
            )
        ) is None


def test_android_delta_http_endpoints_remain_closed_with_default_disabled_policies(
    api_context,
):
    from app.database import SessionLocal
    from app.models import SyncDevice
    from app.security import hash_sync_device_credential
    from app.sync_policy import SYNC_ENTITY_POLICIES
    from tests.test_api import client

    assert not any(policy.android_enabled for policy in SYNC_ENTITY_POLICIES.values())
    credential = "android-delta-disabled-test-credential-12345"
    with SessionLocal() as db:
        device = SyncDevice(
            company_id=uuid.UUID(api_context["company"]["id"]),
            membership_id=uuid.UUID(api_context["membership_id"]),
            installation_id=uuid.uuid4(),
            device_name="Android delta disabled-policy test",
            device_type="android",
            device_token_hash=hash_sync_device_credential(credential),
        )
        db.add(device)
        db.commit()
        device_id = device.id

    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }
    pulled = client.get(
        f"/api/v1/sync/devices/{device_id}/delta",
        headers=headers,
    )
    assert pulled.status_code == 403, pulled.text

    acknowledged = client.post(
        f"/api/v1/sync/devices/{device_id}/delta/acknowledge",
        json={"policy_epoch": 1, "through_sequence": 0},
        headers=headers,
    )
    assert acknowledged.status_code == 403, acknowledged.text


def test_project_mutations_write_allowlisted_outbox_events_atomically(api_context):
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import SyncOutboxEvent
    from tests.test_api import client

    company_id = api_context["company"]["id"]
    headers = api_context["headers"]

    created = client.post(
        f"/api/v1/companies/{company_id}/projects",
        json={
            "code": "SYNC-PROJECT-01",
            "name": "Sync event project",
            "description": "Initial project description",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/companies/{company_id}/projects/{project_id}",
        json={
            "code": "SYNC-PROJECT-02",
            "name": "Updated sync event project",
            "description": "Updated project description",
        },
        headers=headers,
    )
    assert updated.status_code == 200, updated.text

    priority = client.post(
        f"/api/v1/companies/{company_id}/projects/{project_id}/priority",
        json={"new_priority": "high", "reason": "Operational urgency increased."},
        headers=headers,
    )
    assert priority.status_code == 201, priority.text

    lifecycle = client.post(
        f"/api/v1/companies/{company_id}/projects/{project_id}/status",
        json={"new_status": "abandoned", "reason": "Project cancelled."},
        headers=headers,
    )
    assert lifecycle.status_code == 201, lifecycle.text

    deactivated = client.patch(
        f"/api/v1/companies/{company_id}/projects/{project_id}",
        json={"is_active": False},
        headers=headers,
    )
    assert deactivated.status_code == 200, deactivated.text
    assert deactivated.json()["is_active"] is False

    with SessionLocal() as db:
        events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == uuid.UUID(company_id),
                SyncOutboxEvent.entity_type == "project",
                SyncOutboxEvent.entity_id == uuid.UUID(project_id),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [event.operation_type for event in events] == [
            "create", "update", "update", "update", "update"
        ]
        assert events[0].payload["code"] == "SYNC-PROJECT-01"
        assert events[0].payload["status"] == "planned"
        assert events[0].payload["priority"] == "normal"
        assert events[1].payload == {
            "code": "SYNC-PROJECT-02",
            "description": "Updated project description",
            "name": "Updated sync event project",
        }
        assert events[2].payload == {"priority": "high"}
        assert events[3].payload == {"status": "abandoned"}
        assert events[4].payload == {"is_active": False}
        assert [event.company_revision for event in events] == sorted(
            event.company_revision for event in events
        )


def test_android_delta_scan_revalidates_full_cache_manifest_after_date_change(
    api_context, monkeypatch
):
    from dataclasses import replace
    from datetime import timedelta
    from types import SimpleNamespace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        Permission,
        Project,
        RolePermission,
        SyncDeviceDeliveredEntity,
    )
    from app.services.sync_delivery_ledger import (
        complete_device_snapshot,
        get_or_refresh_device_delivery_state,
        scan_android_device_outbox,
    )
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        delivery_permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), delivery_permission.id)
        device = _android_device_for_context(db, api_context)
        cached_project = Project(
            company_id=company_id,
            code="DATE-CACHE-01",
            name="Already cached project",
        )
        db.add(cached_project)
        db.flush()
        state = get_or_refresh_device_delivery_state(
            db, device=device, auth=auth
        )
        assert complete_device_snapshot(
            db,
            state=state,
            auth=auth,
            snapshot_revision=0,
            snapshot_entities=[("project", cached_project)],
        ) is True

        today = db.scalar(select(func.current_date()))
        state.last_scope_validation_date = today - timedelta(days=1)
        newly_visible_project = Project(
            company_id=company_id,
            code="DATE-CACHE-02",
            name="Became visible at the date boundary",
        )
        db.add(newly_visible_project)
        db.flush()

        result = scan_android_device_outbox(
            db, device=device, auth=auth, limit=100
        )
        assert result["snapshot_required"] is True
        assert result["scanned_count"] == 0
        assert state.policy_epoch == 2
        assert state.last_scope_validation_date is None
        assert db.scalar(
            select(SyncDeviceDeliveredEntity.id).where(
                SyncDeviceDeliveredEntity.device_id == device.id
            )
        ) is None
        db.commit()




def test_task_sync_events_include_only_allowlisted_root_fields(api_context):
    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import OperationalTask, Project, SyncOutboxEvent
    from app.services.sync_events import record_task_sync_event

    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])
    with SessionLocal() as db:
        project = Project(
            company_id=company_id, code=f"TASK-EVENT-{uuid.uuid4().hex[:8]}",
            name="Task event project",
        )
        db.add(project)
        db.flush()
        task = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"TASK-{uuid.uuid4().hex[:8]}", title="Install culvert",
            description="Install the drainage culvert", category_code="CIVIL",
            issuing_authority_user_id=actor_id, created_by_user_id=actor_id,
            status="proposed",
        )
        db.add(task)
        db.flush()
        created = record_task_sync_event(
            db, task=task, actor_user_id=actor_id, operation_type="create"
        )
        task.status = "cancelled"
        task.cancelled_at = datetime.now(timezone.utc)
        task.cancelled_by_user_id = actor_id
        task.cancellation_reason = "Private lifecycle reason must not enter sync."
        with pytest.raises(ValueError, match="outside the registry"):
            record_task_sync_event(
                db, task=task, actor_user_id=actor_id, operation_type="update",
                changed_fields={"status", "cancelled_at", "cancellation_reason", "cancelled_by_user_id"},
            )
        updated = record_task_sync_event(
            db, task=task, actor_user_id=actor_id, operation_type="update",
            changed_fields={"status", "cancelled_at"},
        )
        db.flush()

        assert created.entity_type == "task"
        assert created.operation_type == "create"
        assert created.payload["project_id"] == str(project.id)
        assert created.payload["title"] == "Install culvert"
        assert "created_by_user_id" not in created.payload
        assert "issuing_authority_user_id" not in created.payload
        assert updated.payload.keys() == {"status", "cancelled_at"}
        assert updated.payload["status"] == "cancelled"
        assert "cancellation_reason" not in updated.payload
        assert "cancelled_by_user_id" not in updated.payload
        assert db.scalars(select(SyncOutboxEvent).where(
            SyncOutboxEvent.company_id == company_id,
            SyncOutboxEvent.entity_type == "task",
            SyncOutboxEvent.entity_id == task.id,
        )).all()
        db.rollback()


def test_task_employee_reference_date_boundary_forces_cache_replacement(api_context, monkeypatch):
    from dataclasses import replace
    from datetime import timedelta
    from types import SimpleNamespace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import (
        Employee, OperationalTask, Permission, Project, RolePermission,
        SyncDeviceDeliveredEntity,
    )
    from app.services.sync_delivery_ledger import (
        complete_device_snapshot,
        get_or_refresh_device_delivery_state,
        validate_device_scope_manifest_if_date_changed,
    )
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        delivery_permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.task")
        )
        if delivery_permission is None:
            delivery_permission = Permission(
                code="sync.delivery.task", name="Task sync delivery",
                description="Task sync delivery test permission",
            )
            db.add(delivery_permission)
            db.flush()
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), delivery_permission.id)
        project = Project(
            company_id=company_id, code=f"TASK-DATE-{uuid.uuid4().hex[:8]}",
            name="Task date-boundary project",
        )
        employee = Employee(
            company_id=company_id, employee_number=f"TASK-{uuid.uuid4().hex[:8]}",
            first_name="Assigned", last_name="Employee",
        )
        db.add_all([project, employee])
        db.flush()
        task = OperationalTask(
            company_id=company_id, project_id=project.id,
            task_code=f"TASK-{uuid.uuid4().hex[:8]}", title="Assigned task",
            category_code="CIVIL", responsible_employee_id=employee.id,
            issuing_authority_user_id=auth.user.id, created_by_user_id=auth.user.id,
        )
        db.add(task)
        db.flush()
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        assert complete_device_snapshot(
            db, state=state, auth=auth, snapshot_revision=0,
            snapshot_entities=[("task", task)],
        ) is True
        today = db.scalar(select(func.current_date()))
        state.last_scope_validation_date = today - timedelta(days=1)

        assert validate_device_scope_manifest_if_date_changed(
            db, state=state, auth=auth
        ) is True
        assert state.snapshot_required is True
        assert state.policy_epoch == 2
        assert db.scalar(select(SyncDeviceDeliveredEntity.id).where(
            SyncDeviceDeliveredEntity.device_id == device.id
        )) is None
        db.rollback()



def test_employee_scope_refresh_event_invalidates_cached_task_references(api_context, monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace

    from sqlalchemy import func, select

    from app.database import SessionLocal
    from app.models import SyncDeviceDeliveredEntity
    from app.services.sync_delivery_ledger import (
        get_or_refresh_device_delivery_state,
        scan_android_device_outbox,
    )
    from app.services.sync_outbox import record_sync_outbox_event
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "task",
        replace(SYNC_ENTITY_POLICIES["task"], android_enabled=True),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        state.snapshot_required = False
        state.last_scope_validation_date = db.scalar(select(func.current_date()))
        cached_task_id = uuid.uuid4()
        db.add(SyncDeviceDeliveredEntity(
            device_id=device.id, company_id=company_id, entity_type="task",
            entity_id=cached_task_id, policy_epoch=state.policy_epoch,
            last_delivered_company_revision=0,
        ))
        record_sync_outbox_event(
            db, company_id=company_id, entity_type="employee",
            entity_id=uuid.uuid4(), operation_type="update",
            payload={"is_active": True}, actor_user_id=auth.user.id,
        )
        db.flush()

        result = scan_android_device_outbox(db, device=device, auth=auth, limit=100)
        assert result["snapshot_required"] is True
        assert result["scanned_count"] == 1
        assert state.policy_epoch == 2
        assert db.scalar(select(SyncDeviceDeliveredEntity.id).where(
            SyncDeviceDeliveredEntity.device_id == device.id
        )) is None
        db.rollback()


def test_employee_and_assignment_mutations_emit_safe_scope_refresh_events(api_context):
    from datetime import date, timedelta

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Position, Site, SyncOutboxEvent
    from tests.test_api import client

    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        first_site = Site(
            company_id=company_id,
            code="SYNC-SITE-01",
            name="Sync site one",
        )
        second_site = Site(
            company_id=company_id,
            code="SYNC-SITE-02",
            name="Sync site two",
        )
        position = Position(
            company_id=company_id,
            code="SYNC-POS-01",
            name="Sync position",
        )
        db.add_all([first_site, second_site, position])
        db.commit()
        first_site_id = first_site.id
        second_site_id = second_site.id
        position_id = position.id

    headers = api_context["headers"]
    created = client.post(
        "/api/v1/employees/onboard",
        json={
            "company_id": str(company_id),
            "employee_number": "SYNC-EMP-01",
            "first_name": "Alex",
            "middle_name": "PrivateMiddleName",
            "last_name": "Worker",
            "preferred_name": "Al",
            "site_id": str(first_site_id),
            "position_id": str(position_id),
            "start_date": (date.today() - timedelta(days=1)).isoformat(),
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    employee_id = created.json()["employee"]["id"]
    initial_assignment_id = created.json()["assignment"]["id"]

    updated = client.patch(
        f"/api/v1/employees/{employee_id}",
        json={"first_name": "Alexander"},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text

    # Middle name is deliberately not part of the sync projection.
    middle_name_update = client.patch(
        f"/api/v1/employees/{employee_id}",
        json={"middle_name": "ChangedPrivateMiddleName"},
        headers=headers,
    )
    assert middle_name_update.status_code == 200, middle_name_update.text

    # End the onboarding assignment before creating the next scoped assignment.
    initial_assignment_ended = client.post(
        f"/api/v1/employees/{employee_id}/assignments/{initial_assignment_id}/end",
        json={"end_date": (date.today() - timedelta(days=1)).isoformat()},
        headers=headers,
    )
    assert initial_assignment_ended.status_code == 200, initial_assignment_ended.text

    assignment = client.post(
        f"/api/v1/employees/{employee_id}/assignments",
        json={
            "site_id": str(second_site_id),
            "position_id": str(position_id),
            "start_date": date.today().isoformat(),
        },
        headers=headers,
    )
    assert assignment.status_code == 201, assignment.text
    assignment_id = assignment.json()["id"]

    reassigned = client.patch(
        f"/api/v1/employees/{employee_id}/assignments/{assignment_id}",
        json={"site_id": str(first_site_id)},
        headers=headers,
    )
    assert reassigned.status_code == 200, reassigned.text

    ended = client.post(
        f"/api/v1/employees/{employee_id}/assignments/{assignment_id}/end",
        json={"end_date": date.today().isoformat()},
        headers=headers,
    )
    assert ended.status_code == 200, ended.text

    closed = client.post(
        f"/api/v1/employees/{employee_id}/employment-periods/close",
        json={
            "status": "resigned",
            "effective_date": date.today().isoformat(),
            "reason": "Test employment period closure",
        },
        headers=headers,
    )
    assert closed.status_code == 200, closed.text
    rehired = client.post(
        f"/api/v1/employees/{employee_id}/rehire",
        json={
            "site_id": str(first_site_id),
            "position_id": str(position_id),
            "start_date": (date.today() + timedelta(days=1)).isoformat(),
        },
        headers=headers,
    )
    assert rehired.status_code == 201, rehired.text

    with SessionLocal() as db:
        events = db.scalars(
            select(SyncOutboxEvent)
            .where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.entity_type == "employee",
                SyncOutboxEvent.entity_id == uuid.UUID(employee_id),
            )
            .order_by(SyncOutboxEvent.company_revision)
        ).all()
        assert [event.operation_type for event in events] == [
            "create", "update", "update", "update", "update", "update", "update", "update"
        ], [event.payload for event in events]
        assert set(events[0].payload) == SYNC_ENTITY_POLICIES["employee"].delivery_fields
        assert events[0].payload["id"] == employee_id
        assert events[0].payload["company_id"] == str(company_id)
        assert events[0].payload["employee_number"] == "SYNC-EMP-01"
        assert events[0].payload["first_name"] == "Alex"
        assert events[0].payload["last_name"] == "Worker"
        assert events[0].payload["preferred_name"] == "Al"
        assert events[0].payload["is_active"] is True
        assert "middle_name" not in events[0].payload
        assert "PrivateMiddleName" not in str(events[0].payload)
        assert events[1].payload == {"first_name": "Alexander"}
        assert all("middle_name" not in event.payload for event in events)
        assert "ChangedPrivateMiddleName" not in str([event.payload for event in events])
        assert events[2].payload == {"is_active": True}
        assert events[3].payload == {"is_active": True}
        assert events[4].payload == {"is_active": True}
        assert events[5].payload == {"is_active": True}
        assert events[6].payload == {"is_active": False}
        assert events[7].payload == {"is_active": True}


def test_sync_update_for_never_cached_record_requires_replacement_snapshot(
    api_context, monkeypatch
):
    from dataclasses import replace
    from types import SimpleNamespace

    from sqlalchemy import select

    from app.database import SessionLocal
    from app.models import Permission, Project, RolePermission
    from app.services.sync_delivery_ledger import (
        complete_device_snapshot,
        scan_android_device_outbox,
    )
    from app.services.sync_outbox import record_sync_outbox_event
    from app.sync_policy import SYNC_ENTITY_POLICIES

    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], android_enabled=True),
    )
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        permission = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.project")
        )
        _ensure_role_permission(db, uuid.UUID(api_context["role_id"]), permission.id)
        db.flush()
        from app.services.sync_delivery_ledger import get_or_refresh_device_delivery_state

        state = get_or_refresh_device_delivery_state(db, device=device, auth=auth)
        cached = Project(company_id=company_id, code="CACHED-01", name="Cached")
        newly_visible = Project(
            company_id=company_id, code="NEW-01", name="Newly visible"
        )
        db.add_all([cached, newly_visible])
        db.flush()
        assert complete_device_snapshot(
            db,
            state=state,
            auth=auth,
            snapshot_revision=0,
            snapshot_entities=[("project", cached)],
        ) is True
        record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=newly_visible.id,
            operation_type="update",
            payload={"name": "Newly visible"},
            actor_user_id=auth.user.id,
        )

        result = scan_android_device_outbox(db, device=device, auth=auth, limit=10)
        assert result["snapshot_required"] is True
        assert result["delivered_count"] == 0
        assert state.policy_epoch == 2
        db.commit()


def test_task_workforce_requirement_projection_redacts_each_catalogue_reference():
    from app.models import OperationalTaskWorkforceRequirement

    now = datetime.now(timezone.utc)
    position_id, competency_id, authorisation_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    requirement = OperationalTaskWorkforceRequirement(
        id=uuid.uuid4(), company_id=uuid.uuid4(), project_id=uuid.uuid4(),
        task_id=uuid.uuid4(), requirement_code="CARPENTER", version_number=2,
        required_headcount=3, required_position_id=position_id,
        competency_definition_id=competency_id, required_competency_level="advanced",
        authorisation_definition_id=authorisation_id, required_authorisation_level="level_2",
        minimum_experience_months=12, supervision_required=True,
        required_start_date=date(2026, 12, 1), required_end_date=None,
        estimated_hours_per_person=Decimal("7.50"), notes="PRIVATE NOTES",
        is_current=False, created_by_user_id=uuid.uuid4(), superseded_at=now,
        superseded_by_user_id=uuid.uuid4(), supersede_reason="PRIVATE REASON",
        created_at=now, updated_at=now,
    )
    restricted = serialize_sync_entity(
        "task_workforce_requirement", requirement,
        context=SyncSerializationContext(),
    )
    assert set(restricted) == SYNC_ENTITY_POLICIES["task_workforce_requirement"].delivery_fields
    for field, visibility in (
        ("required_position_id", "position_visibility"),
        ("competency_definition_id", "competency_visibility"),
        ("authorisation_definition_id", "authorisation_visibility"),
    ):
        assert restricted[field] is None
        assert restricted[visibility] == "restricted"
    assert restricted["required_headcount"] == 3
    assert restricted["estimated_hours_per_person"] == "7.50"
    assert restricted["required_start_date"] == "2026-12-01"
    assert "notes" not in restricted
    assert "supersede_reason" not in restricted
    assert "created_by_user_id" not in restricted
    assert "superseded_by_user_id" not in restricted

    visible = serialize_sync_entity(
        "task_workforce_requirement", requirement,
        context=SyncSerializationContext(
            visible_position_ids=frozenset({position_id}),
            visible_competency_ids=frozenset({competency_id}),
            visible_authorisation_ids=frozenset({authorisation_id}),
        ),
    )
    assert visible["required_position_id"] == str(position_id)
    assert visible["position_visibility"] == "visible"
    assert visible["competency_definition_id"] == str(competency_id)
    assert visible["competency_visibility"] == "visible"
    assert visible["authorisation_definition_id"] == str(authorisation_id)
    assert visible["authorisation_visibility"] == "visible"

    requirement.required_position_id = None
    requirement.competency_definition_id = None
    requirement.authorisation_definition_id = None
    absent = serialize_sync_entity(
        "task_workforce_requirement", requirement,
        context=SyncSerializationContext(),
    )
    assert absent["position_visibility"] == "none"
    assert absent["competency_visibility"] == "none"
    assert absent["authorisation_visibility"] == "none"


def test_task_workforce_requirement_policy_is_read_only_and_android_disabled():
    policy = get_sync_entity_policy("task_workforce_requirement")
    assert policy.delivery_permission == "sync.delivery.task_workforce_requirement"
    assert policy.read_permission == "tasks.read"
    assert policy.scope_kind == "task_workforce_requirement"
    assert policy.android_enabled is False
    assert policy.inbound_enabled is False
    with pytest.raises(ValueError, match="Inbound changes are disabled"):
        validate_sync_payload("task_workforce_requirement", "create", {"task_id": str(uuid.uuid4())})
    with pytest.raises(HTTPException, match="Android delivery is not enabled"):
        build_android_delivery_statement(None, None, uuid.uuid4(), "task_workforce_requirement")


def test_workforce_requirement_catalogue_permissions_are_independent(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    user_id = uuid.UUID(api_context["user_id"])
    role_id = uuid.UUID(api_context["role_id"])
    auth = SimpleNamespace(user=SimpleNamespace(id=user_id))
    permission_models = (
        ("positions.read", Position),
        ("competencies.read", CompetencyDefinition),
        ("authorisations.read", AuthorisationDefinition),
    )

    with SessionLocal() as db:
        position = Position(
            company_id=company_id, code=f"SYNC-POS-{uuid.uuid4().hex[:8]}",
            name="Sync test position",
        )
        competency = CompetencyDefinition(
            company_id=company_id, code=f"SYNC-COMP-{uuid.uuid4().hex[:8]}",
            name="Sync test competency", category_code="TEST",
        )
        authorisation = AuthorisationDefinition(
            company_id=company_id, code=f"SYNC-AUTH-{uuid.uuid4().hex[:8]}",
            name="Sync test authorisation", scope_type="equipment_type",
        )
        db.add_all([position, competency, authorisation])
        db.flush()
        requirement = SimpleNamespace(
            required_position_id=position.id,
            competency_definition_id=competency.id,
            authorisation_definition_id=authorisation.id,
        )

        full = build_task_workforce_requirement_serialization_context(
            db, auth, company_id, [requirement]
        )
        assert full.visible_position_ids == frozenset({position.id})
        assert full.visible_competency_ids == frozenset({competency.id})
        assert full.visible_authorisation_ids == frozenset({authorisation.id})

        for permission_code, _model in permission_models:
            permission = db.scalar(
                select(Permission).where(Permission.code == permission_code)
            )
            assert permission is not None
            grant = db.scalar(
                select(RolePermission).where(
                    RolePermission.role_id == role_id,
                    RolePermission.permission_id == permission.id,
                )
            )
            assert grant is not None, f"Test company admin lacks {permission_code}"
            db.delete(grant)
            db.flush()

            context = build_task_workforce_requirement_serialization_context(
                db, auth, company_id, [requirement]
            )
            if permission_code == "positions.read":
                assert not context.visible_position_ids
                assert context.visible_competency_ids == frozenset({competency.id})
                assert context.visible_authorisation_ids == frozenset({authorisation.id})
            elif permission_code == "competencies.read":
                assert context.visible_position_ids == frozenset({position.id})
                assert not context.visible_competency_ids
                assert context.visible_authorisation_ids == frozenset({authorisation.id})
            else:
                assert context.visible_position_ids == frozenset({position.id})
                assert context.visible_competency_ids == frozenset({competency.id})
                assert not context.visible_authorisation_ids

            _ensure_role_permission(db, role_id, permission.id)
            db.flush()
        db.rollback()



def test_remaining_ten_sync_entities_have_explicit_safe_serializers():
    company_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    project_id = uuid.uuid4()
    employee_id = uuid.uuid4()
    site_id = uuid.uuid4()
    department_id = uuid.uuid4()
    position_id = uuid.uuid4()
    category_id = uuid.uuid4()
    item_id = uuid.uuid4()
    common = {"id": uuid.uuid4(), "company_id": company_id}
    records = {
        "site": Site(**common, code="C1", name="Camp 1", description="Site", is_active=True),
        "department": Department(**common, code="OPS", name="Operations", description="Dept", is_active=True),
        "position": Position(**common, code="CARP", name="Carpenter", description="Trade", rain_day_eligible=True, is_active=True),
        "employment_assignment": EmploymentAssignment(
            **common, employee_id=employee_id, site_id=site_id,
            department_id=department_id, project_id=project_id,
            position_id=position_id, start_date=date(2026, 1, 1), end_date=None,
            notes="PRIVATE ASSIGNMENT NOTE",
        ),
        "reference_category": ReferenceDataCategory(
            **common, code="TRADE", name="Trade", description="Reference category",
            owner_module="workforce", allow_custom_values=True,
            is_hierarchical=False, is_active=True, created_by_user_id=actor_id,
        ),
        "reference_item": ReferenceDataItem(
            **common, category_id=category_id, code="CARP",
            created_by_user_id=actor_id,
        ),
        "reference_item_version": ReferenceDataItemVersion(
            **common, category_id=category_id, item_id=item_id,
            version_number=1, display_name="Carpenter", description="Trade",
            parent_item_id=None, effective_from=date(2026, 1, 1),
            is_active=True, change_reason="Initial version",
            created_by_user_id=actor_id,
        ),
        "project_site_assignment": ProjectSiteAssignment(
            **common, project_id=project_id, site_id=site_id,
            relationship_type="primary", start_date=date(2026, 1, 1),
            end_date=None, assigned_by_user_id=actor_id, notes="PRIVATE NOTE",
        ),
        "project_department_assignment": ProjectDepartmentAssignment(
            **common, project_id=project_id, department_id=department_id,
            relationship_type="responsible", start_date=date(2026, 1, 1),
            end_date=None, assigned_by_user_id=actor_id, notes="PRIVATE NOTE",
        ),
        "project_team_appointment": ProjectTeamAppointment(
            **common, project_id=project_id, employee_id=employee_id,
            responsibility="team_leader", start_date=date(2026, 1, 1),
            end_date=None, assigned_by_user_id=actor_id,
            scope_of_responsibility="Camp operations", notes="PRIVATE NOTE",
        ),
    }
    assert set(records) == {
        "site", "department", "position", "employment_assignment",
        "reference_category", "reference_item", "reference_item_version",
        "project_site_assignment", "project_department_assignment",
        "project_team_appointment",
    }
    for entity_type, record in records.items():
        payload = serialize_sync_entity(entity_type, record)
        assert set(payload) == SYNC_ENTITY_POLICIES[entity_type].delivery_fields
        assert payload["id"] == str(record.id)
        assert payload["company_id"] == str(company_id)
        assert "created_by_user_id" not in payload
        assert "assigned_by_user_id" not in payload
        assert "notes" not in payload
        assert "PRIVATE NOTE" not in str(payload)
        assert "PRIVATE ASSIGNMENT NOTE" not in str(payload)


def test_remaining_twelve_sync_entity_scope_resolvers_execute(api_context):
    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    entity_types = (
        "site", "department", "position", "employment_assignment",
        "employment_period", "employment_status_event",
        "reference_category", "reference_item", "reference_item_version",
        "project_site_assignment", "project_department_assignment",
        "project_team_appointment",
    )
    with SessionLocal() as db:
        role_id = uuid.UUID(api_context["role_id"])
        for entity_type in entity_types:
            policy = SYNC_ENTITY_POLICIES[entity_type]
            for permission_code in (policy.delivery_permission, policy.read_permission):
                permission = db.scalar(
                    select(Permission).where(Permission.code == permission_code)
                )
                assert permission is not None, permission_code
                existing = db.scalar(
                    select(RolePermission).where(
                        RolePermission.role_id == role_id,
                        RolePermission.permission_id == permission.id,
                    )
                )
                if existing is None:
                    _ensure_role_permission(db, role_id, permission.id)
        db.flush()
        for entity_type in entity_types:
            statement = build_sync_entity_scope_statement(
                db, auth, company_id, entity_type
            )
            # Execute the real query, not just compile its SQL. This catches
            # missing joins, invalid correlated aliases, and permission-query errors.
            db.scalars(statement.limit(1)).all()



def test_every_registered_sync_entity_has_a_model_and_serializer():
    assert set(SYNC_ENTITY_MODELS) == set(SYNC_ENTITY_POLICIES)
    assert len(SYNC_ENTITY_MODELS) == 40



def test_employment_history_replica_projections_exclude_private_reason_and_actor():
    now = datetime.now(timezone.utc)
    company_id = uuid.uuid4()
    employee_id = uuid.uuid4()
    period_id = uuid.uuid4()
    period = EmploymentPeriod(
        id=period_id, company_id=company_id, employee_id=employee_id,
        start_date=date(2020, 1, 1), end_date=date(2024, 6, 1),
        status="resigned", status_changed_at=now,
        status_changed_by_user_id=uuid.uuid4(),
        status_reason="Private HR reason", created_at=now, updated_at=now,
    )
    event = EmploymentStatusEvent(
        id=uuid.uuid4(), company_id=company_id, employee_id=employee_id,
        employment_period_id=period_id, event_type="resigned",
        from_status="active", to_status="resigned",
        effective_date=date(2024, 6, 1), actor_user_id=uuid.uuid4(),
        reason="Private HR reason", created_at=now, updated_at=now,
    )

    period_payload = serialize_sync_entity("employment_period", period)
    event_payload = serialize_sync_entity("employment_status_event", event)

    assert set(period_payload) == SYNC_ENTITY_POLICIES["employment_period"].delivery_fields
    assert set(event_payload) == SYNC_ENTITY_POLICIES["employment_status_event"].delivery_fields
    assert period_payload["status"] == "resigned"
    assert event_payload["event_type"] == "resigned"
    for payload in (period_payload, event_payload):
        assert "reason" not in payload
        assert "status_reason" not in payload
        assert "actor_user_id" not in payload
        assert "status_changed_by_user_id" not in payload
    assert SYNC_ENTITY_POLICIES["employment_period"].android_enabled is False
    assert SYNC_ENTITY_POLICIES["employment_period"].inbound_enabled is False
    assert SYNC_ENTITY_POLICIES["employment_status_event"].android_enabled is False
    assert SYNC_ENTITY_POLICIES["employment_status_event"].inbound_enabled is False


def test_sync_delivery_ledger_database_checks_reject_invalid_entries(api_context):
    from sqlalchemy.exc import IntegrityError

    from app.models import SyncDeviceDeliveryEntry
    from app.services.sync_outbox import record_sync_outbox_event

    auth = SimpleNamespace(user=SimpleNamespace(id=uuid.UUID(api_context["user_id"])))
    company_id = uuid.UUID(api_context["company"]["id"])
    with SessionLocal() as db:
        device = _android_device_for_context(db, api_context)
        project = Project(
            company_id=company_id,
            code="LEDGER-CHECKS",
            name="Delivery ledger constraint test",
        )
        db.add(project)
        db.flush()
        event = record_sync_outbox_event(
            db,
            company_id=company_id,
            entity_type="project",
            entity_id=project.id,
            operation_type="create",
            payload={"name": project.name},
            actor_user_id=auth.user.id,
        )
        db.flush()

        valid_values = {
            "device_id": device.id,
            "company_id": company_id,
            "delivery_sequence": 1,
            "outbox_event_id": event.id,
            "company_revision": event.company_revision,
            "entity_type": "project",
            "entity_id": project.id,
            "entity_revision": 1,
            "operation_type": "create",
            "is_tombstone": False,
            "schema_version": 1,
            "payload": {"name": project.name},
            "policy_epoch": 1,
        }
        invalid_overrides = [
            {"delivery_sequence": 0},
            {"company_revision": 0},
            {"entity_revision": 0},
            {"schema_version": 0},
            {"operation_type": "upsert"},
            {"is_tombstone": True},
        ]
        for overrides in invalid_overrides:
            with pytest.raises(IntegrityError):
                with db.begin_nested():
                    db.add(SyncDeviceDeliveryEntry(**(valid_values | overrides)))
                    db.flush()
        db.commit()
