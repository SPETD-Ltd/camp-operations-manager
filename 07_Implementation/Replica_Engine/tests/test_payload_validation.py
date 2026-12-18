import copy
import json
import uuid
from pathlib import Path

import pytest

from camp_replica.payload_validation import (
    PayloadValidationError,
    _BOOL_FIELDS,
    _DATE_FIELDS,
    _DECIMAL_FIELDS,
    _FIXED_3_FIELDS,
    _INT_FIELDS,
    _NULLABLE_FIELDS,
    _NULLABLE_NESTED_FIELDS,
    validate_delivery_payload,
    validate_update_payload,
)


CONTRACTS = json.loads(
    Path("camp_replica/delivery_contracts.json").read_text()
)

def uid():
    return str(uuid.uuid4())


def value_for(field, nullable_fields):
    if field in nullable_fields:
        return None

    if field in _BOOL_FIELDS:
        return False
    if field in _INT_FIELDS:
        return 1
    if field in _DATE_FIELDS:
        return "2026-12-08"
    if field.endswith("_at"):
        return "2026-12-08T00:00:00+11:00"
    if field in _FIXED_3_FIELDS:
        return "1.000"
    if field in _DECIMAL_FIELDS:
        return "1.25"
    if field == "id" or field.endswith("_id"):
        return uid()
    if field.endswith("_visibility"):
        return "none"
    return "test-value"


def make_payload(entity):
    contract = CONTRACTS[entity]
    nullable = _NULLABLE_FIELDS[entity]
    payload = {}

    for field in contract["delivery_fields"]:
        if field in contract["nested_fields"]:
            line_nullable = _NULLABLE_NESTED_FIELDS.get(
                entity, {}
            ).get(field, set())

            payload[field] = [{
                name: value_for(name, line_nullable)
                for name in contract["nested_fields"][field]
            }]
        else:
            payload[field] = value_for(field, nullable)

    if entity == "project":
        payload["status"] = "planned"
        payload["priority"] = "normal"

    if entity == "reference_category":
        payload["code"] = "TEST_CATEGORY"
        payload["owner_module"] = "inventory"

    if entity == "reference_item":
        payload["code"] = "TEST_ITEM"

    if entity == "project_site_assignment":
        payload["relationship_type"] = "primary"

    if entity == "project_department_assignment":
        payload["relationship_type"] = "responsible"

    if entity == "project_team_appointment":
        payload["responsibility"] = "team_leader"

    if entity == "task":
        payload["status"] = "proposed"
        payload["priority"] = "normal"
        payload["responsible_employee_id"] = uid()
        payload["responsible_employee_visibility"] = "visible"

    if entity == "task_status_history":
        payload["new_status"] = "proposed"

    if entity == "task_workforce_requirement":
        payload["is_current"] = True
        payload["superseded_at"] = None

    if entity == "task_dependency":
        payload["relationship_type"] = "finish_to_start"
        payload["is_active"] = True
        payload["ended_at"] = None

    if entity == "employment_period":
        payload["status"] = "active"

    if entity == "employment_status_event":
        payload["event_type"] = "commenced"
        payload["from_status"] = None
        payload["to_status"] = "active"

    if entity == "inventory_item":
        payload["item_code"] = "TEST-ITEM"
        payload["name"] = "Test item"
        payload["category"] = "general"
        payload["stock_method"] = "quantity"
        payload["base_unit"] = "pcs"
        payload["container_capacity_litres"] = None
        payload["minimum_stock_threshold"] = None

    if entity == "inventory_location":
        payload["location_code"] = "TEST-LOCATION"
        payload["name"] = "Test location"
        payload["location_type"] = "warehouse"
        payload["parent_location_id"] = None
        payload["project_id"] = None

    if entity == "inventory_tool_asset":
        payload["asset_tag"] = "TEST-ASSET"
        payload["status"] = "in_stock"
        payload["stock_condition"] = "available"
        payload["current_location_id"] = uid()
        payload["current_custodian_employee_id"] = None
        payload["current_project_id"] = None

    if entity == "inventory_tool_event":
        payload["event_type"] = "registered"
        payload["stock_transaction_line_id"] = None
        payload["custody_handover_line_id"] = None
        payload["missing_investigation_id"] = None

    if entity == "inventory_tool_custody_handover":
        payload["handover_code"] = "TEST-HANDOVER"
        payload["outgoing_employee_id"] = uid()
        payload["incoming_employee_id"] = uid()
        payload["status"] = "pending"
        payload["acknowledged_at"] = None
        payload["cancelled_at"] = None

    if entity == "inventory_tool_missing_investigation":
        payload["investigation_code"] = "TEST-MISSING"
        payload["status"] = "open"
        payload["resolved_at"] = None
        payload["found_by_employee_id"] = None

    if entity == "inventory_stock_reservation":
        payload["reservation_code"] = "TEST-RESERVATION"
        payload["unit"] = "pcs"
        payload["stock_condition"] = "available"
        payload["status"] = "active"
        payload["released_at"] = None

    if entity == "inventory_stock_transaction":
        payload["status"] = "posted"
        payload["transaction_type"] = "receipt"
        line = payload["lines"][0]
        line.update({
            "movement_type": "receipt",
            "stock_condition": "available",
            "from_location_id": None,
            "to_location_id": uid(),
            "quantity": "1.000",
            "unit": "pcs",
            "from_container_state": None,
            "to_container_state": None,
            "tool_asset_id": None,
            "goods_receipt_line_id": None,
            "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
            "reservation_id": None,
            "return_line_id": None,
            "transfer_line_id": None,
            "transfer_receipt_line_id": None,
            "stock_request_line_id": None,
        })

    # Visibility markers and their paired references must agree.
    pairs = {
        "task": (
            ("responsible_employee_id", "responsible_employee_visibility"),
            ("plan_revision_id", "plan_revision_visibility"),
            ("stage_id", "stage_visibility"),
            ("activity_id", "activity_visibility"),
            ("project_location_id", "project_location_visibility"),
        ),
        "task_assignment_history": (
            ("previous_employee_id", "previous_employee_visibility"),
            ("new_employee_id", "new_employee_visibility"),
        ),
        "task_contributor": (
            ("employee_id", "employee_visibility"),
        ),
        "task_workforce_requirement": (
            ("required_position_id", "position_visibility"),
            ("competency_definition_id", "competency_visibility"),
            ("authorisation_definition_id", "authorisation_visibility"),
        ),
    }

    for id_field, marker_field in pairs.get(entity, ()):
        if entity == "task_contributor":
            payload[id_field] = uid()
            payload[marker_field] = "visible"
        elif entity == "task" and id_field == "responsible_employee_id":
            # Keep the accountable owner established above for owner-required
            # task statuses; the other optional task references remain absent.
            continue
        else:
            payload[id_field] = None
            payload[marker_field] = "none"

    return payload


@pytest.mark.parametrize("entity", sorted(CONTRACTS))
def test_synthetic_complete_projection_matches_every_delivery_contract(entity):
    contract = CONTRACTS[entity]
    validate_delivery_payload(
        entity,
        contract["schema_version"],
        make_payload(entity),
    )


def test_complete_projection_rejects_missing_field():
    payload = make_payload("employee")
    del payload["first_name"]

    with pytest.raises(PayloadValidationError, match="missing fields"):
        validate_delivery_payload("employee", 1, payload)


def test_complete_projection_rejects_unexpected_field():
    payload = make_payload("employee")
    payload["unexpected_field"] = "not allowed"

    with pytest.raises(PayloadValidationError, match="unexpected fields"):
        validate_delivery_payload("employee", 1, payload)


def test_uuid_fields_reject_malformed_identifiers():
    payload = make_payload("employee")
    payload["id"] = "not-a-uuid"

    with pytest.raises(PayloadValidationError, match="UUID"):
        validate_delivery_payload("employee", 1, payload)


def test_boolean_field_rejects_integer_one():
    payload = make_payload("employee")
    payload["is_active"] = 1

    with pytest.raises(PayloadValidationError, match="boolean"):
        validate_delivery_payload("employee", 1, payload)


def test_integer_field_rejects_boolean():
    payload = make_payload("task_workforce_requirement")
    payload["required_headcount"] = True

    with pytest.raises(PayloadValidationError, match="integer"):
        validate_delivery_payload("task_workforce_requirement", 1, payload)


@pytest.mark.parametrize(
    ("entity", "field", "nested"),
    [
        ("inventory_stock_transaction", "line_number", True),
        ("task_workforce_requirement", "version_number", False),
        ("task_workforce_requirement", "required_headcount", False),
        ("task_workforce_requirement", "minimum_experience_months", False),
        ("task_dependency", "lag_days", False),
    ],
)
def test_integer_fields_accept_postgresql_integer_upper_boundary(entity, field, nested):
    payload = make_payload(entity)
    target = payload["lines"][0] if nested else payload
    target[field] = (2**31) - 1

    validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("entity", "field", "nested"),
    [
        ("inventory_stock_transaction", "line_number", True),
        ("task_workforce_requirement", "version_number", False),
        ("task_workforce_requirement", "required_headcount", False),
        ("task_workforce_requirement", "minimum_experience_months", False),
        ("task_dependency", "lag_days", False),
    ],
)
def test_integer_fields_reject_postgresql_integer_overflow(entity, field, nested):
    payload = make_payload(entity)
    target = payload["lines"][0] if nested else payload
    target[field] = 2**31

    with pytest.raises(PayloadValidationError, match="database INTEGER range"):
        validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("entity", "field", "nested", "minimum"),
    [
        ("inventory_stock_transaction", "line_number", True, 1),
        ("reference_item_version", "version_number", False, 1),
        ("task_workforce_requirement", "version_number", False, 1),
        ("task_workforce_requirement", "required_headcount", False, 1),
        ("task_workforce_requirement", "minimum_experience_months", False, 0),
        ("task_dependency", "lag_days", False, 0),
    ],
)
def test_integer_fields_accept_database_check_minimum(entity, field, nested, minimum):
    payload = make_payload(entity)
    target = payload["lines"][0] if nested else payload
    target[field] = minimum

    validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("entity", "field", "nested", "minimum"),
    [
        ("inventory_stock_transaction", "line_number", True, 1),
        ("reference_item_version", "version_number", False, 1),
        ("task_workforce_requirement", "version_number", False, 1),
        ("task_workforce_requirement", "required_headcount", False, 1),
        ("task_workforce_requirement", "minimum_experience_months", False, 0),
        ("task_dependency", "lag_days", False, 0),
    ],
)
def test_integer_fields_reject_values_below_database_check_minimum(
    entity, field, nested, minimum
):
    payload = make_payload(entity)
    target = payload["lines"][0] if nested else payload
    target[field] = minimum - 1

    with pytest.raises(
        PayloadValidationError,
        match="greater than zero" if minimum == 1 else "non-negative",
    ):
        validate_delivery_payload(entity, 1, payload)


def test_nullable_minimum_experience_months_remains_accepted():
    payload = make_payload("task_workforce_requirement")
    payload["minimum_experience_months"] = None

    validate_delivery_payload("task_workforce_requirement", 1, payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("item_code", "lower-case"),
        ("name", "   "),
        ("category", "   "),
        ("base_unit", "   "),
        ("stock_method", "unsupported"),
    ],
)
def test_inventory_item_rejects_invalid_identity_and_stock_method(field, value):
    payload = make_payload("inventory_item")
    payload[field] = value

    with pytest.raises(PayloadValidationError):
        validate_delivery_payload("inventory_item", 1, payload)


def test_inventory_item_accepts_supported_stock_methods():
    for method in {
        "quantity", "volume", "full_empty_containers",
        "individual_asset", "periodic_count",
    }:
        payload = make_payload("inventory_item")
        payload["stock_method"] = method
        if method == "full_empty_containers":
            payload["base_unit"] = "drum"
            payload["container_capacity_litres"] = "200.000"
        validate_delivery_payload("inventory_item", 1, payload)


@pytest.mark.parametrize(
    ("base_unit", "capacity"),
    [("pcs", "200.000"), ("drum", None), ("DRUM", "200.000")],
)
def test_inventory_item_rejects_invalid_full_empty_container_setup(
    base_unit, capacity
):
    payload = make_payload("inventory_item")
    payload["stock_method"] = "full_empty_containers"
    payload["base_unit"] = base_unit
    payload["container_capacity_litres"] = capacity

    with pytest.raises(PayloadValidationError, match="full/empty container"):
        validate_delivery_payload("inventory_item", 1, payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("location_code", "lower-case"),
        ("name", "   "),
        ("location_type", "unsupported"),
    ],
)
def test_inventory_location_rejects_invalid_identity_and_type(field, value):
    payload = make_payload("inventory_location")
    payload[field] = value

    with pytest.raises(PayloadValidationError):
        validate_delivery_payload("inventory_location", 1, payload)


def test_inventory_location_rejects_self_parent():
    payload = make_payload("inventory_location")
    payload["parent_location_id"] = payload["id"]

    with pytest.raises(PayloadValidationError, match="itself"):
        validate_delivery_payload("inventory_location", 1, payload)


def test_inventory_location_project_site_requires_project():
    payload = make_payload("inventory_location")
    payload["location_type"] = "project_site"
    payload["project_id"] = None

    with pytest.raises(PayloadValidationError, match="required for project-site"):
        validate_delivery_payload("inventory_location", 1, payload)


def test_inventory_location_accepts_project_site_with_project():
    payload = make_payload("inventory_location")
    payload["location_type"] = "project_site"
    payload["project_id"] = uid()

    validate_delivery_payload("inventory_location", 1, payload)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("container_capacity_litres", "0.000", "greater than zero"),
        ("container_capacity_litres", "-0.001", "greater than zero"),
        ("minimum_stock_threshold", "-0.001", "non-negative"),
    ],
)
def test_inventory_item_rejects_decimal_values_below_database_minimum(
    field, value, message
):
    payload = make_payload("inventory_item")
    payload[field] = value

    with pytest.raises(PayloadValidationError, match=message):
        validate_delivery_payload("inventory_item", 1, payload)


def test_inventory_item_accepts_decimal_database_minimum_boundaries():
    payload = make_payload("inventory_item")
    payload["container_capacity_litres"] = "0.001"
    payload["minimum_stock_threshold"] = "0.000"

    validate_delivery_payload("inventory_item", 1, payload)


def test_inventory_item_nullable_decimal_domain_fields_remain_accepted():
    payload = make_payload("inventory_item")
    payload["container_capacity_litres"] = None
    payload["minimum_stock_threshold"] = None

    validate_delivery_payload("inventory_item", 1, payload)


@pytest.mark.parametrize(
    ("entity", "field"),
    [
        ("task", "expected_duration_hours"),
        ("task_workforce_requirement", "estimated_hours_per_person"),
    ],
)
@pytest.mark.parametrize("value", ["0.00", "-0.01"])
def test_task_decimal_estimates_reject_values_below_database_minimum(
    entity, field, value
):
    payload = make_payload(entity)
    payload[field] = value

    with pytest.raises(PayloadValidationError, match="greater than zero"):
        validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("entity", "field"),
    [
        ("task", "expected_duration_hours"),
        ("task_workforce_requirement", "estimated_hours_per_person"),
    ],
)
def test_task_decimal_estimates_accept_positive_and_nullable_boundaries(
    entity, field
):
    payload = make_payload(entity)
    payload[field] = "0.01"
    validate_delivery_payload(entity, 1, payload)

    payload[field] = None
    validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize("field", ["quantity_available", "minimum_quantity"])
@pytest.mark.parametrize("value", ["-0.001", "-1.000"])
def test_reorder_alert_acknowledgement_rejects_negative_quantities(field, value):
    payload = make_payload("inventory_reorder_alert_acknowledgement")
    payload[field] = value

    with pytest.raises(PayloadValidationError, match="non-negative"):
        validate_delivery_payload("inventory_reorder_alert_acknowledgement", 1, payload)


def test_reorder_alert_acknowledgement_accepts_zero_quantity_boundaries():
    payload = make_payload("inventory_reorder_alert_acknowledgement")
    payload["quantity_available"] = "0.000"
    payload["minimum_quantity"] = "0.000"

    validate_delivery_payload("inventory_reorder_alert_acknowledgement", 1, payload)


@pytest.mark.parametrize("value", ["-0.001", "-1.000"])
def test_reorder_threshold_rejects_negative_minimum_quantity(value):
    payload = make_payload("inventory_reorder_threshold")
    payload["minimum_quantity"] = value

    with pytest.raises(PayloadValidationError, match="non-negative"):
        validate_delivery_payload("inventory_reorder_threshold", 1, payload)


def test_reorder_threshold_accepts_zero_minimum_quantity():
    payload = make_payload("inventory_reorder_threshold")
    payload["minimum_quantity"] = "0.000"

    validate_delivery_payload("inventory_reorder_threshold", 1, payload)


@pytest.mark.parametrize("value", ["0.000", "-0.001"])
def test_transfer_discrepancy_rejects_non_positive_lost_quantity(value):
    payload = make_payload("inventory_stock_transfer_discrepancy")
    payload["lines"][0]["quantity_lost"] = value

    with pytest.raises(PayloadValidationError, match="greater than zero"):
        validate_delivery_payload("inventory_stock_transfer_discrepancy", 1, payload)


def test_transfer_discrepancy_accepts_positive_lost_quantity():
    payload = make_payload("inventory_stock_transfer_discrepancy")
    payload["lines"][0]["quantity_lost"] = "0.001"

    validate_delivery_payload("inventory_stock_transfer_discrepancy", 1, payload)


def test_date_field_rejects_invalid_date():
    payload = make_payload("employment_assignment")
    payload["start_date"] = "08/12/2026"

    with pytest.raises(PayloadValidationError, match="YYYY-MM-DD"):
        validate_delivery_payload("employment_assignment", 1, payload)


def test_timestamp_requires_timezone():
    payload = make_payload("task_status_history")
    payload["changed_at"] = "2026-12-08T00:00:00"

    with pytest.raises(PayloadValidationError, match="timezone"):
        validate_delivery_payload("task_status_history", 1, payload)



@pytest.mark.parametrize(
    "invalid_date",
    [
        "08/12/2026",
        "20261208",
        "2026-W50-2",
        "2026-2-08",
    ],
)
def test_date_requires_canonical_iso_format(invalid_date):
    payload = make_payload("employment_assignment")
    payload["start_date"] = invalid_date

    with pytest.raises(PayloadValidationError, match="YYYY-MM-DD"):
        validate_delivery_payload("employment_assignment", 1, payload)


@pytest.mark.parametrize(
    "invalid_timestamp",
    [
        "2026-12-08 00:00:00+11:00",
        "2026-12-08T00:00:00Z",
        "20261208T000000+1100",
        "2026-12-08T00:00:00.1234567+11:00",
    ],
)
def test_timestamp_rejects_noncanonical_iso_format(invalid_timestamp):
    payload = make_payload("task_status_history")
    payload["changed_at"] = invalid_timestamp

    with pytest.raises(PayloadValidationError, match="ISO-8601"):
        validate_delivery_payload("task_status_history", 1, payload)


@pytest.mark.parametrize(
    "valid_timestamp",
    [
        "2026-12-08T00:00:00+11:00",
        "2026-12-08T00:00:00.123456+11:00",
        "2026-12-08T00:00:00+00:00",
    ],
)
def test_timestamp_accepts_backend_iso_format(valid_timestamp):
    payload = make_payload("task_status_history")
    payload["changed_at"] = valid_timestamp

    validate_delivery_payload("task_status_history", 1, payload)


def test_nullable_employee_preferred_name_is_accepted():
    payload = make_payload("employee")
    payload["preferred_name"] = None

    validate_delivery_payload("employee", 1, payload)


def test_required_employee_first_name_rejects_null():
    payload = make_payload("employee")
    payload["first_name"] = None

    with pytest.raises(PayloadValidationError, match="null is not allowed"):
        validate_delivery_payload("employee", 1, payload)


def test_goods_receipt_nested_expected_quantity_is_nullable():
    payload = make_payload("inventory_goods_receipt")
    payload["lines"][0]["quantity_expected"] = None

    validate_delivery_payload("inventory_goods_receipt", 1, payload)


def test_goods_receipt_nested_quantity_requires_three_decimals():
    payload = make_payload("inventory_goods_receipt")
    payload["lines"][0]["quantity_received"] = "1.5"

    with pytest.raises(PayloadValidationError, match="three fractional digits"):
        validate_delivery_payload("inventory_goods_receipt", 1, payload)


def test_fixed_three_place_quantity_rejects_numeric_precision_overflow():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0]["quantity"] = "10000000000000.000"

    with pytest.raises(PayloadValidationError, match="numeric precision or scale"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_fixed_three_place_quantity_accepts_numeric_precision_boundary():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0]["quantity"] = "9999999999999.999"

    validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_numeric_decimal_rejects_scale_beyond_database_column():
    payload = make_payload("task")
    payload["expected_duration_hours"] = "1.234"

    with pytest.raises(PayloadValidationError, match="numeric precision or scale"):
        validate_delivery_payload("task", 1, payload)


def test_numeric_decimal_rejects_integer_precision_overflow():
    payload = make_payload("task")
    payload["expected_duration_hours"] = "100000000.00"

    with pytest.raises(PayloadValidationError, match="numeric precision or scale"):
        validate_delivery_payload("task", 1, payload)


def test_nested_line_rejects_unexpected_field():
    payload = make_payload("inventory_goods_receipt")
    payload["lines"][0]["extra"] = "not allowed"

    with pytest.raises(PayloadValidationError, match="unexpected fields"):
        validate_delivery_payload("inventory_goods_receipt", 1, payload)


def test_partial_update_accepts_allowed_employee_field():
    validate_update_payload(
        "employee", 1, {"preferred_name": "Sol"}
    )


def test_partial_update_rejects_delivery_only_field():
    with pytest.raises(PayloadValidationError, match="forbidden fields"):
        validate_update_payload(
            "employee", 1, {"company_id": uid()}
        )


def test_partial_update_rejects_empty_payload():
    with pytest.raises(PayloadValidationError, match="non-empty"):
        validate_update_payload("employee", 1, {})


def test_partial_update_rejects_update_for_immutable_entity():
    with pytest.raises(PayloadValidationError, match="does not permit"):
        validate_update_payload(
            "inventory_item", 1, {"name": "Changed"}
        )


def test_partial_task_reference_update_is_checked_against_merged_record():
    base = make_payload("task")
    # This case specifically models an existing projection with no visible
    # owner, so adding an ID without its visibility marker must be rejected.
    base["responsible_employee_id"] = None
    base["responsible_employee_visibility"] = "none"

    # The update allowlist permits the reference ID but not its visibility
    # marker. The partial update is valid by itself.
    new_reference = uid()
    validate_update_payload(
        "task", 1, {"responsible_employee_id": new_reference}
    )

    # Once merged, the existing "none" visibility marker conflicts with
    # the newly visible UUID. Complete-payload validation must reject it.
    merged = copy.deepcopy(base)
    merged["responsible_employee_id"] = new_reference

    with pytest.raises(PayloadValidationError, match="must be null"):
        validate_delivery_payload("task", 1, merged)


def test_active_employment_period_accepts_null_separation_fields():
    payload = make_payload("employment_period")
    assert payload["end_date"] is None
    assert payload["status_changed_at"] is None
    validate_delivery_payload("employment_period", 1, payload)


def test_active_employment_period_rejects_separation_date():
    payload = make_payload("employment_period")
    payload["end_date"] = "2026-12-16"

    with pytest.raises(PayloadValidationError, match="active periods"):
        validate_delivery_payload("employment_period", 1, payload)


def test_separated_employment_period_requires_change_timestamp():
    payload = make_payload("employment_period")
    payload["status"] = "resigned"
    payload["end_date"] = "2026-12-16"
    payload["status_changed_at"] = None

    with pytest.raises(PayloadValidationError, match="require an end date"):
        validate_delivery_payload("employment_period", 1, payload)


def test_employment_period_rejects_private_hr_fields():
    payload = make_payload("employment_period")
    payload["status_reason"] = "Confidential HR note"

    with pytest.raises(PayloadValidationError, match="unexpected fields"):
        validate_delivery_payload("employment_period", 1, payload)


def test_employment_period_update_accepts_only_contract_fields():
    validate_update_payload(
        "employment_period",
        1,
        {
            "end_date": "2026-12-16",
            "status": "resigned",
            "status_changed_at": "2026-12-16T08:00:00+11:00",
        },
    )


def test_employment_status_event_effective_date_requires_iso_date():
    payload = make_payload("employment_status_event")
    payload["effective_date"] = "16/12/2026"

    with pytest.raises(PayloadValidationError, match="YYYY-MM-DD"):
        validate_delivery_payload("employment_status_event", 1, payload)


def test_employment_status_event_accepts_commencement_with_null_from_status():
    payload = make_payload("employment_status_event")
    assert payload["from_status"] is None
    validate_delivery_payload("employment_status_event", 1, payload)


def test_employment_status_event_rejects_mismatched_transition():
    payload = make_payload("employment_status_event")
    payload["event_type"] = "resigned"
    payload["from_status"] = "active"
    payload["to_status"] = "dismissed"

    with pytest.raises(PayloadValidationError, match="transition from active"):
        validate_delivery_payload("employment_status_event", 1, payload)


def test_employment_status_event_rejects_private_reason_and_actor_fields():
    payload = make_payload("employment_status_event")
    payload["reason"] = "Confidential HR note"

    with pytest.raises(PayloadValidationError, match="unexpected fields"):
        validate_delivery_payload("employment_status_event", 1, payload)


def test_employment_status_event_is_immutable():
    with pytest.raises(PayloadValidationError, match="does not permit"):
        validate_update_payload(
            "employment_status_event", 1, {"to_status": "resigned"}
        )


def test_unknown_entity_fails_closed():
    with pytest.raises(PayloadValidationError, match="unknown entity"):
        validate_delivery_payload("not_registered", 1, {})


def test_unknown_schema_version_fails_closed():
    with pytest.raises(PayloadValidationError, match="schema version"):
        validate_delivery_payload("employee", 99, make_payload("employee"))


def test_visibility_marker_rejects_non_string_json_value():
    payload = make_payload("task")
    payload["responsible_employee_visibility"] = []

    with pytest.raises(PayloadValidationError, match="expected a string"):
        validate_delivery_payload("task", 1, payload)


def test_workforce_requirement_nullable_timestamps_are_accepted():
    payload = make_payload("task_workforce_requirement")
    assert payload["created_at"] is None
    assert payload["updated_at"] is None

    validate_delivery_payload("task_workforce_requirement", 1, payload)



def test_stock_transaction_rejects_non_posted_projection():
    payload = make_payload("inventory_stock_transaction")
    payload["status"] = "draft"

    with pytest.raises(PayloadValidationError, match="only posted stock transactions"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


@pytest.mark.parametrize("field,value,match", [
    ("transaction_type", "purchase", "unsupported stock transaction type"),
])
def test_stock_transaction_rejects_invalid_transaction_type(field, value, match):
    payload = make_payload("inventory_stock_transaction")
    payload[field] = value

    with pytest.raises(PayloadValidationError, match=match):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


@pytest.mark.parametrize("field,value,match", [
    ("movement_type", "purchase", "unsupported stock movement type"),
    ("stock_condition", "lost", "unsupported stock condition"),
    ("line_number", 0, "greater than zero"),
    ("quantity", "0.000", "greater than zero"),
    ("unit", "   ", "must not be empty"),
    ("from_container_state", "partial", "must be full, empty or null"),
])
def test_stock_transaction_rejects_invalid_line_values(field, value, match):
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0][field] = value

    with pytest.raises(PayloadValidationError, match=match):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_accepts_each_backend_movement_location_shape():
    cases = [
        ("receipt", None, uid(), None, None),
        ("issue", uid(), None, None, None),
        ("transfer", uid(), uid(), None, None),
        ("adjustment_in", None, uid(), None, None),
        ("adjustment_out", uid(), None, None, None),
        ("return", None, uid(), uid(), None),
        ("consumption", uid(), None, None, None),
        ("container_reclassify", uid(), None, None, ("full", "empty")),
    ]

    for movement, source, destination, return_line, states in cases:
        payload = make_payload("inventory_stock_transaction")
        line = payload["lines"][0]
        line["movement_type"] = movement
        line["from_location_id"] = source
        line["to_location_id"] = destination
        line["return_line_id"] = return_line
        if movement == "container_reclassify":
            line["to_location_id"] = source
            line["from_container_state"], line["to_container_state"] = states

        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_invalid_movement_location_shape():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0]["from_location_id"] = uid()

    with pytest.raises(PayloadValidationError, match="location references do not match"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_return_without_source_return_line():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0]["movement_type"] = "return"

    with pytest.raises(PayloadValidationError, match="return_line_id"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_individually_tracked_tool_quantity_above_one():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"][0]["tool_asset_id"] = uid()
    payload["lines"][0]["quantity"] = "2.000"

    with pytest.raises(PayloadValidationError, match="quantity one"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_invalid_container_reclassification_states():
    payload = make_payload("inventory_stock_transaction")
    line = payload["lines"][0]
    line.update({
        "movement_type": "container_reclassify",
        "from_location_id": uid(),
        "to_location_id": None,
        "from_container_state": "full",
        "to_container_state": "empty",
    })

    with pytest.raises(PayloadValidationError, match="location references do not match"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_both_count_and_adjustment_source_lines():
    payload = make_payload("inventory_stock_transaction")
    line = payload["lines"][0]
    line["movement_type"] = "adjustment_in"
    line["from_location_id"] = None
    line["to_location_id"] = uid()
    line["stock_count_line_id"] = uid()
    line["stock_adjustment_line_id"] = uid()

    with pytest.raises(PayloadValidationError, match="cannot reference both"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_stock_transaction_rejects_duplicate_tool_asset_within_aggregate():
    payload = make_payload("inventory_stock_transaction")
    first = payload["lines"][0]
    first["tool_asset_id"] = uid()
    first["quantity"] = "1.000"
    second = copy.deepcopy(first)
    second["id"] = uid()
    second["line_number"] = 2
    second["to_location_id"] = uid()
    payload["lines"].append(second)

    with pytest.raises(PayloadValidationError, match="duplicate source reference"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_posted_stock_transaction_requires_at_least_one_movement_line():
    payload = make_payload("inventory_stock_transaction")
    payload["lines"] = []

    with pytest.raises(PayloadValidationError, match="must contain at least one row"):
        validate_delivery_payload("inventory_stock_transaction", 1, payload)


def test_nested_aggregate_rejects_duplicate_row_ids():
    payload = make_payload("inventory_goods_receipt")
    duplicate = copy.deepcopy(payload["lines"][0])
    payload["lines"].append(duplicate)

    with pytest.raises(PayloadValidationError, match="duplicate nested aggregate row id"):
        validate_delivery_payload("inventory_goods_receipt", 1, payload)


def test_nested_aggregate_rejects_duplicate_line_numbers():
    payload = make_payload("inventory_goods_receipt")
    second = copy.deepcopy(payload["lines"][0])
    second["id"] = uid()
    payload["lines"].append(second)

    with pytest.raises(PayloadValidationError, match="duplicate nested aggregate line_number"):
        validate_delivery_payload("inventory_goods_receipt", 1, payload)


@pytest.mark.parametrize(
    ("entity", "start_field", "end_field"),
    [
        ("task", "planned_start_date", "target_completion_date"),
        (
            "task_workforce_requirement",
            "required_start_date",
            "required_end_date",
        ),
    ],
)
def test_task_schedule_date_constraints_reject_end_before_start(
    entity, start_field, end_field
):
    payload = make_payload(entity)
    payload[start_field] = "2026-12-10"
    payload[end_field] = "2026-12-09"

    with pytest.raises(PayloadValidationError, match="must be on or after"):
        validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("entity", "start_field", "end_field", "start_value", "end_value"),
    [
        ("task", "planned_start_date", "target_completion_date", "2026-12-10", "2026-12-10"),
        (
            "task_workforce_requirement",
            "required_start_date",
            "required_end_date",
            "2026-12-10",
            "2026-12-10",
        ),
        ("task", "planned_start_date", "target_completion_date", None, "2026-12-10"),
        (
            "task_workforce_requirement",
            "required_start_date",
            "required_end_date",
            "2026-12-10",
            None,
        ),
    ],
)
def test_task_schedule_date_constraints_accept_equal_or_nullable_endpoints(
    entity, start_field, end_field, start_value, end_value
):
    payload = make_payload(entity)
    payload[start_field] = start_value
    payload[end_field] = end_value

    validate_delivery_payload(entity, 1, payload)


@pytest.mark.parametrize(
    ("previous_employee_id", "new_employee_id", "valid"),
    [
        ("11111111-1111-4111-8111-111111111111", "11111111-1111-4111-8111-111111111111", False),
        ("11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222", True),
        (None, "22222222-2222-4222-8222-222222222222", True),
    ],
)
def test_task_assignment_history_requires_employee_to_change(
    previous_employee_id, new_employee_id, valid
):
    payload = make_payload("task_assignment_history")
    payload["previous_employee_id"] = previous_employee_id
    payload["new_employee_id"] = new_employee_id
    payload["previous_employee_visibility"] = (
        "visible" if previous_employee_id is not None else "none"
    )
    payload["new_employee_visibility"] = (
        "visible" if new_employee_id is not None else "none"
    )

    if valid:
        validate_delivery_payload("task_assignment_history", 1, payload)
    else:
        with pytest.raises(PayloadValidationError, match="must differ from previous_employee_id"):
            validate_delivery_payload("task_assignment_history", 1, payload)



@pytest.mark.parametrize(
    ("is_active", "ended_at", "valid"),
    [
        (True, None, True),
        (True, "2026-12-18T08:00:00+11:00", False),
        (False, None, False),
        (False, "2026-12-18T08:00:00+11:00", True),
    ],
)
def test_task_dependency_active_state_matches_end_timestamp(is_active, ended_at, valid):
    payload = make_payload("task_dependency")
    payload["is_active"] = is_active
    payload["ended_at"] = ended_at

    if valid:
        validate_delivery_payload("task_dependency", 1, payload)
    else:
        with pytest.raises(PayloadValidationError, match="task_dependency.ended_at"):
            validate_delivery_payload("task_dependency", 1, payload)


@pytest.mark.parametrize(
    ("is_active", "ended_at", "valid"),
    [
        (True, None, True),
        (True, "2026-12-18T08:00:00+11:00", False),
        (False, None, False),
        (False, "2026-12-18T08:00:00+11:00", True),
    ],
)
def test_task_dependency_update_active_state_matches_end_timestamp(is_active, ended_at, valid):
    payload = {"is_active": is_active, "ended_at": ended_at}

    if valid:
        validate_update_payload("task_dependency", 1, payload)
    else:
        with pytest.raises(PayloadValidationError, match="task_dependency.ended_at"):
            validate_update_payload("task_dependency", 1, payload)


@pytest.mark.parametrize(
    "relationship_type",
    ["finish_to_start", "start_to_start", "finish_to_finish", "start_to_finish"],
)
def test_task_dependency_accepts_supported_relationship_types(relationship_type):
    payload = make_payload("task_dependency")
    payload["relationship_type"] = relationship_type

    validate_delivery_payload("task_dependency", 1, payload)


def test_task_dependency_rejects_unsupported_relationship_type():
    payload = make_payload("task_dependency")
    payload["relationship_type"] = "overlap"

    with pytest.raises(
        PayloadValidationError,
        match="task_dependency.relationship_type",
    ):
        validate_delivery_payload("task_dependency", 1, payload)


def test_task_dependency_rejects_self_reference():
    payload = make_payload("task_dependency")
    payload["prerequisite_task_id"] = uid()
    payload["dependent_task_id"] = payload["prerequisite_task_id"]

    with pytest.raises(
        PayloadValidationError,
        match="dependent_task_id.*must differ from prerequisite_task_id",
    ):
        validate_delivery_payload("task_dependency", 1, payload)


def test_task_dependency_accepts_distinct_task_references():
    payload = make_payload("task_dependency")
    payload["prerequisite_task_id"] = uid()
    payload["dependent_task_id"] = uid()

    validate_delivery_payload("task_dependency", 1, payload)

@pytest.mark.parametrize("status", [
    "proposed", "awaiting_approval", "approved", "assigned",
    "acknowledged", "in_progress", "blocked", "suspended",
    "completed", "verified", "cancelled",
])
def test_task_projection_accepts_backend_status_values(status):
    payload = make_payload("task")
    payload["status"] = status
    if status == "acknowledged":
        payload["acknowledgement_required"] = True
        payload["acknowledged_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "in_progress":
        payload["actual_start_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "blocked":
        payload["blocked_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "suspended":
        payload["suspended_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "cancelled":
        payload["cancelled_at"] = "2026-12-18T08:00:00+11:00"
    elif status in {"completed", "verified"}:
        payload["completed_at"] = "2026-12-18T08:00:00+11:00"
        if status == "verified":
            payload["verification_required"] = True
            payload["verified_at"] = "2026-12-18T08:00:00+11:00"
    validate_delivery_payload("task", 1, payload)

@pytest.mark.parametrize("status", ["unknown", "draft", "closed"])
def test_task_projection_rejects_unsupported_status(status):
    payload = make_payload("task")
    payload["status"] = status
    with pytest.raises(PayloadValidationError, match="task.status"):
        validate_delivery_payload("task", 1, payload)

@pytest.mark.parametrize("priority", ["urgent", "medium", ""])
def test_task_projection_rejects_unsupported_priority(priority):
    payload = make_payload("task")
    payload["priority"] = priority
    with pytest.raises(PayloadValidationError, match="task.priority"):
        validate_delivery_payload("task", 1, payload)

@pytest.mark.parametrize(
    ("status", "field", "extra"),
    [
        ("acknowledged", "acknowledged_at", {"acknowledgement_required": True}),
        ("in_progress", "actual_start_at", {}),
        ("blocked", "blocked_at", {}),
        ("suspended", "suspended_at", {}),
        ("cancelled", "cancelled_at", {}),
        ("completed", "completed_at", {}),
        ("verified", "completed_at", {"verification_required": True, "verified_at": "2026-12-18T08:00:00+11:00"}),
    ],
)
def test_task_projection_requires_status_timestamp(status, field, extra):
    payload = make_payload("task")
    payload["status"] = status
    payload.update(extra)
    with pytest.raises(PayloadValidationError, match=f"task.{field}"):
        validate_delivery_payload("task", 1, payload)

def test_acknowledged_task_requires_acknowledgement_flag():
    payload = make_payload("task")
    payload.update({"status": "acknowledged", "acknowledged_at": "2026-12-18T08:00:00+11:00"})
    with pytest.raises(PayloadValidationError, match="task.acknowledgement_required"):
        validate_delivery_payload("task", 1, payload)

def test_verified_task_requires_verification_flag():
    payload = make_payload("task")
    payload.update({
        "status": "verified",
        "completed_at": "2026-12-18T08:00:00+11:00",
        "verified_at": "2026-12-18T08:00:00+11:00",
    })
    with pytest.raises(PayloadValidationError, match="task.verification_required"):
        validate_delivery_payload("task", 1, payload)

@pytest.mark.parametrize("status", [
    "proposed", "awaiting_approval", "approved", "assigned",
    "acknowledged", "in_progress", "blocked", "suspended",
    "completed", "verified", "cancelled",
])
def test_task_status_history_accepts_backend_new_status_values(status):
    payload = make_payload("task_status_history")
    payload["new_status"] = status
    validate_delivery_payload("task_status_history", 1, payload)

def test_task_status_history_rejects_unsupported_new_status():
    payload = make_payload("task_status_history")
    payload["new_status"] = "draft"
    with pytest.raises(PayloadValidationError, match="task_status_history.new_status"):
        validate_delivery_payload("task_status_history", 1, payload)

@pytest.mark.parametrize("status", ["proposed", "verified", "cancelled"])
def test_task_update_accepts_supported_status(status):
    validate_update_payload("task", 1, {"status": status})

def test_task_update_rejects_unsupported_status():
    with pytest.raises(PayloadValidationError, match="task.status"):
        validate_update_payload("task", 1, {"status": "draft"})

@pytest.mark.parametrize(
    ("is_current", "superseded_at", "valid"),
    [
        (True, None, True),
        (True, "2026-12-18T08:00:00+11:00", False),
        (False, None, False),
        (False, "2026-12-18T08:00:00+11:00", True),
    ],
)
def test_task_workforce_requirement_current_state_matches_superseded_timestamp(
    is_current, superseded_at, valid
):
    payload = make_payload("task_workforce_requirement")
    payload["is_current"] = is_current
    payload["superseded_at"] = superseded_at
    if valid:
        validate_delivery_payload("task_workforce_requirement", 1, payload)
    else:
        with pytest.raises(PayloadValidationError, match="task_workforce_requirement.superseded_at"):
            validate_delivery_payload("task_workforce_requirement", 1, payload)

@pytest.mark.parametrize(
    ("level_field", "visibility_field"),
    [
        ("required_competency_level", "competency_visibility"),
        ("required_authorisation_level", "authorisation_visibility"),
    ],
)
def test_task_workforce_requirement_rejects_level_without_unrestricted_reference(
    level_field, visibility_field
):
    payload = make_payload("task_workforce_requirement")
    payload[level_field] = "advanced"
    payload[visibility_field] = "none"
    with pytest.raises(PayloadValidationError, match=f"task_workforce_requirement.{level_field}"):
        validate_delivery_payload("task_workforce_requirement", 1, payload)

@pytest.mark.parametrize(
    ("id_field", "visibility_field", "level_field"),
    [
        ("competency_definition_id", "competency_visibility", "required_competency_level"),
        ("authorisation_definition_id", "authorisation_visibility", "required_authorisation_level"),
    ],
)
def test_task_workforce_requirement_accepts_restricted_catalogue_reference_with_level(
    id_field, visibility_field, level_field
):
    payload = make_payload("task_workforce_requirement")
    payload[id_field] = None
    payload[visibility_field] = "restricted"
    payload[level_field] = "advanced"
    validate_delivery_payload("task_workforce_requirement", 1, payload)

@pytest.mark.parametrize("update", [{"is_current": True, "superseded_at": None}, {"is_current": False, "superseded_at": "2026-12-18T08:00:00+11:00"}])
def test_task_workforce_requirement_update_accepts_consistent_current_state(update):
    validate_update_payload("task_workforce_requirement", 1, update)

@pytest.mark.parametrize("update", [{"is_current": True, "superseded_at": "2026-12-18T08:00:00+11:00"}, {"is_current": False, "superseded_at": None}])
def test_task_workforce_requirement_update_rejects_inconsistent_current_state(update):
    with pytest.raises(PayloadValidationError, match="task_workforce_requirement.superseded_at"):
        validate_update_payload("task_workforce_requirement", 1, update)

@pytest.mark.parametrize("status", ["assigned", "acknowledged", "in_progress", "blocked", "suspended", "completed", "verified"])
def test_task_status_requiring_owner_rejects_genuinely_absent_employee(status):
    payload = make_payload("task")
    payload["status"] = status
    payload["responsible_employee_id"] = None
    payload["responsible_employee_visibility"] = "none"
    with pytest.raises(PayloadValidationError, match="task.responsible_employee_id"):
        validate_delivery_payload("task", 1, payload)

@pytest.mark.parametrize("status", ["assigned", "acknowledged", "in_progress", "blocked", "suspended", "completed", "verified"])
def test_task_status_requiring_owner_accepts_permission_restricted_employee(status):
    payload = make_payload("task")
    payload["status"] = status
    payload["responsible_employee_id"] = None
    payload["responsible_employee_visibility"] = "restricted"
    if status == "acknowledged":
        payload["acknowledgement_required"] = True
        payload["acknowledged_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "in_progress":
        payload["actual_start_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "blocked":
        payload["blocked_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "suspended":
        payload["suspended_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "completed":
        payload["completed_at"] = "2026-12-18T08:00:00+11:00"
    elif status == "verified":
        payload["completed_at"] = "2026-12-18T08:00:00+11:00"
        payload["verified_at"] = "2026-12-18T08:00:00+11:00"
        payload["verification_required"] = True
    validate_delivery_payload("task", 1, payload)

def test_task_owner_update_rejects_explicit_null_for_assigned_status():
    with pytest.raises(PayloadValidationError, match="task.responsible_employee_id"):
        validate_update_payload("task", 1, {"status": "assigned", "responsible_employee_id": None})

def test_task_status_only_update_does_not_assume_omitted_owner_is_null():
    validate_update_payload("task", 1, {"status": "assigned"})


@pytest.mark.parametrize(
    "status",
    ["planned", "in_progress", "suspended", "completed", "abandoned"],
)
def test_project_projection_accepts_backend_status_values(status):
    payload = make_payload("project")
    payload["status"] = status
    validate_delivery_payload("project", 1, payload)


@pytest.mark.parametrize("status", ["draft", "active", "closed", ""])
def test_project_projection_rejects_unsupported_status(status):
    payload = make_payload("project")
    payload["status"] = status
    with pytest.raises(PayloadValidationError, match="project.status"):
        validate_delivery_payload("project", 1, payload)


@pytest.mark.parametrize("priority", ["high", "normal", "low"])
def test_project_projection_accepts_backend_priority_values(priority):
    payload = make_payload("project")
    payload["priority"] = priority
    validate_delivery_payload("project", 1, payload)


@pytest.mark.parametrize("priority", ["urgent", "medium", ""])
def test_project_projection_rejects_unsupported_priority(priority):
    payload = make_payload("project")
    payload["priority"] = priority
    with pytest.raises(PayloadValidationError, match="project.priority"):
        validate_delivery_payload("project", 1, payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "in_progress"),
        ("priority", "high"),
    ],
)
def test_project_update_accepts_supported_domain_values(field, value):
    validate_update_payload("project", 1, {field: value})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "draft"),
        ("priority", "urgent"),
    ],
)
def test_project_update_rejects_unsupported_domain_values(field, value):
    with pytest.raises(PayloadValidationError, match=f"project.{field}"):
        validate_update_payload("project", 1, {field: value})


@pytest.mark.parametrize(
    ("entity", "field", "value"),
    [
        ("reference_category", "code", "lowercase"),
        ("reference_category", "owner_module", "Inventory"),
        ("reference_item", "code", "lowercase"),
    ],
)
def test_reference_data_projection_rejects_invalid_casing(entity, field, value):
    payload = make_payload(entity)
    payload[field] = value
    with pytest.raises(PayloadValidationError, match=field):
        validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


@pytest.mark.parametrize(
    ("entity", "field", "value"),
    [
        ("reference_category", "code", "CATEGORY_CODE"),
        ("reference_category", "owner_module", "inventory"),
        ("reference_item", "code", "ITEM_CODE"),
    ],
)
def test_reference_data_projection_accepts_backend_casing(entity, field, value):
    payload = make_payload(entity)
    payload[field] = value
    validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


def test_reference_item_version_projection_rejects_self_parent():
    payload = make_payload("reference_item_version")
    payload["parent_item_id"] = payload["item_id"]
    with pytest.raises(PayloadValidationError, match="parent_item_id"):
        validate_delivery_payload(
            "reference_item_version",
            CONTRACTS["reference_item_version"]["schema_version"],
            payload,
        )


def test_reference_item_version_projection_accepts_distinct_parent():
    payload = make_payload("reference_item_version")
    payload["parent_item_id"] = uid()
    validate_delivery_payload(
        "reference_item_version",
        CONTRACTS["reference_item_version"]["schema_version"],
        payload,
    )


@pytest.mark.parametrize(
    ("entity", "field", "accepted"),
    [
        ("project_site_assignment", "relationship_type", ["primary", "supporting"]),
        ("project_department_assignment", "relationship_type", ["responsible", "supporting"]),
        ("project_team_appointment", "responsibility", ["team_leader", "team_clerk"]),
    ],
)
def test_project_assignment_projection_accepts_backend_domain_values(
    entity, field, accepted
):
    for value in accepted:
        payload = make_payload(entity)
        payload[field] = value
        validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


@pytest.mark.parametrize(
    ("entity", "field", "invalid"),
    [
        ("project_site_assignment", "relationship_type", "responsible"),
        ("project_department_assignment", "relationship_type", "primary"),
        ("project_team_appointment", "responsibility", "supervisor"),
    ],
)
def test_project_assignment_projection_rejects_unsupported_domain_values(
    entity, field, invalid
):
    payload = make_payload(entity)
    payload[field] = invalid
    with pytest.raises(PayloadValidationError, match=field):
        validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


@pytest.mark.parametrize(
    "entity",
    [
        "project_site_assignment",
        "project_department_assignment",
        "project_team_appointment",
    ],
)
def test_project_assignment_projection_rejects_end_date_before_start_date(entity):
    payload = make_payload(entity)
    payload["start_date"] = "2026-12-10"
    payload["end_date"] = "2026-12-09"
    with pytest.raises(PayloadValidationError, match="end_date"):
        validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


@pytest.mark.parametrize(
    "entity",
    ["employment_assignment", "employment_period"],
)
def test_employment_projection_rejects_end_date_before_start_date(entity):
    payload = make_payload(entity)
    payload["start_date"] = "2026-12-10"
    payload["end_date"] = "2026-12-09"
    with pytest.raises(PayloadValidationError, match="end_date"):
        validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)


def test_employment_assignment_projection_accepts_equal_start_and_end_dates():
    payload = make_payload("employment_assignment")
    payload["start_date"] = "2026-12-10"
    payload["end_date"] = "2026-12-10"
    validate_delivery_payload(
        "employment_assignment",
        CONTRACTS["employment_assignment"]["schema_version"],
        payload,
    )


def test_employment_period_projection_accepts_equal_dates_when_separated():
    payload = make_payload("employment_period")
    payload["status"] = "resigned"
    payload["start_date"] = "2026-12-10"
    payload["end_date"] = "2026-12-10"
    payload["status_changed_at"] = "2026-12-10T12:00:00+00:00"
    validate_delivery_payload(
        "employment_period",
        CONTRACTS["employment_period"]["schema_version"],
        payload,
    )


def test_employment_assignment_update_rejects_reversed_dates():
    payload = {"start_date": "2026-12-10", "end_date": "2026-12-09"}
    with pytest.raises(PayloadValidationError, match="end_date"):
        validate_update_payload(
            "employment_assignment",
            CONTRACTS["employment_assignment"]["schema_version"],
            payload,
        )


@pytest.mark.parametrize(
    "entity",
    [
        "project_site_assignment",
        "project_department_assignment",
        "project_team_appointment",
    ],
)
def test_project_assignment_projection_accepts_equal_start_and_end_dates(entity):
    payload = make_payload(entity)
    payload["start_date"] = "2026-12-10"
    payload["end_date"] = "2026-12-10"
    validate_delivery_payload(entity, CONTRACTS[entity]["schema_version"], payload)



@pytest.mark.parametrize(
    ("status", "condition", "location", "custodian", "project"),
    [
        ("in_stock", "available", "location", None, None),
        ("issued", "available", None, "employee", "project"),
        ("missing", "available", "location", None, None),
        ("missing", "damaged", None, "employee", "project"),
        ("under_repair", "quarantined", "location", None, None),
        ("under_repair", "damaged", "location", None, None),
        ("retired", "damaged", None, None, None),
    ],
)
def test_tool_asset_projection_accepts_backend_custody_shapes(
    status, condition, location, custodian, project
):
    payload = make_payload("inventory_tool_asset")
    payload["status"] = status
    payload["stock_condition"] = condition
    payload["current_location_id"] = uid() if location else None
    payload["current_custodian_employee_id"] = uid() if custodian else None
    payload["current_project_id"] = uid() if project else None

    validate_delivery_payload(
        "inventory_tool_asset",
        CONTRACTS["inventory_tool_asset"]["schema_version"],
        payload,
    )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("asset_tag", "lowercase-tag", "uppercase"),
        ("asset_tag", "   ", "must not be empty"),
        ("status", "available", "unsupported tool asset status"),
        ("stock_condition", "unknown", "unsupported stock condition"),
    ],
)
def test_tool_asset_projection_rejects_backend_domain_violations(
    field, value, message
):
    payload = make_payload("inventory_tool_asset")
    payload[field] = value

    with pytest.raises(PayloadValidationError, match=message):
        validate_delivery_payload(
            "inventory_tool_asset",
            CONTRACTS["inventory_tool_asset"]["schema_version"],
            payload,
        )


@pytest.mark.parametrize(
    ("status", "condition", "location", "custodian", "project"),
    [
        ("in_stock", "available", None, None, None),
        ("in_stock", "damaged", "location", None, None),
        ("in_stock", "available", "location", "employee", None),
        ("in_stock", "available", "location", None, "project"),
        ("issued", "quarantined", None, "employee", None),
        ("issued", "available", "location", "employee", None),
        ("issued", "available", None, None, None),
        ("missing", "available", None, None, None),
        ("missing", "available", "location", "employee", None),
        ("under_repair", "available", "location", None, None),
        ("under_repair", "damaged", "location", "employee", None),
        ("under_repair", "damaged", "location", None, "project"),
        ("retired", "available", "location", None, None),
        ("retired", "available", None, "employee", None),
        ("retired", "available", None, None, "project"),
    ],
)
def test_tool_asset_projection_rejects_invalid_custody_shapes(
    status, condition, location, custodian, project
):
    payload = make_payload("inventory_tool_asset")
    payload["status"] = status
    payload["stock_condition"] = condition
    payload["current_location_id"] = uid() if location else None
    payload["current_custodian_employee_id"] = uid() if custodian else None
    payload["current_project_id"] = uid() if project else None

    with pytest.raises(PayloadValidationError, match="invalid combination"):
        validate_delivery_payload(
            "inventory_tool_asset",
            CONTRACTS["inventory_tool_asset"]["schema_version"],
            payload,
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("status", "unknown", "unsupported tool asset status"),
        ("stock_condition", "unknown", "unsupported stock condition"),
    ],
)
def test_tool_asset_update_rejects_invalid_supplied_domains(field, value, message):
    with pytest.raises(PayloadValidationError, match=message):
        validate_update_payload("inventory_tool_asset", 1, {field: value})


def test_tool_asset_update_validates_custody_shape_when_all_fields_are_supplied():
    with pytest.raises(PayloadValidationError, match="invalid combination"):
        validate_update_payload(
            "inventory_tool_asset",
            1,
            {
                "status": "in_stock",
                "stock_condition": "available",
                "current_location_id": None,
                "current_custodian_employee_id": None,
                "current_project_id": None,
            },
        )


def test_tool_asset_partial_update_does_not_infer_omitted_custody_fields():
    validate_update_payload("inventory_tool_asset", 1, {"status": "issued"})
    validate_update_payload(
        "inventory_tool_asset",
        1,
        {"status": "under_repair", "stock_condition": "quarantined"},
    )


@pytest.mark.parametrize(
    "status",
    ["active", "fulfilled", "released", "cancelled"],
)
def test_stock_reservation_projection_accepts_supported_statuses(status):
    payload = make_payload("inventory_stock_reservation")
    payload["status"] = status
    if status in {"released", "cancelled"}:
        payload["released_at"] = "2026-12-18T12:00:00+11:00"
    validate_delivery_payload(
        "inventory_stock_reservation",
        CONTRACTS["inventory_stock_reservation"]["schema_version"],
        payload,
    )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("reservation_code", "lowercase", "uppercase"),
        ("unit", "   ", "must not be empty"),
        ("stock_condition", "damaged", "must be available"),
        ("container_state", "partial", "full, empty or null"),
        ("status", "pending", "unsupported reservation status"),
        ("quantity_reserved", "0.000", "greater than zero"),
        ("quantity_reserved", "-1.000", "greater than zero"),
    ],
)
def test_stock_reservation_projection_rejects_backend_check_violations(
    field, value, message
):
    payload = make_payload("inventory_stock_reservation")
    payload[field] = value
    with pytest.raises(PayloadValidationError, match=message):
        validate_delivery_payload(
            "inventory_stock_reservation",
            CONTRACTS["inventory_stock_reservation"]["schema_version"],
            payload,
        )


@pytest.mark.parametrize("status", ["released", "cancelled"])
def test_stock_reservation_projection_requires_release_timestamp(status):
    payload = make_payload("inventory_stock_reservation")
    payload["status"] = status
    payload["released_at"] = None
    with pytest.raises(PayloadValidationError, match="released_at"):
        validate_delivery_payload(
            "inventory_stock_reservation",
            CONTRACTS["inventory_stock_reservation"]["schema_version"],
            payload,
        )


def test_stock_reservation_projection_accepts_release_timestamp_without_private_evidence():
    payload = make_payload("inventory_stock_reservation")
    payload["status"] = "released"
    payload["released_at"] = "2026-12-18T12:00:00+11:00"
    # Release actor and reason are deliberately absent from the GM projection.
    validate_delivery_payload(
        "inventory_stock_reservation",
        CONTRACTS["inventory_stock_reservation"]["schema_version"],
        payload,
    )


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"status": "pending"}, "unsupported reservation status"),
        ({"status": "released", "released_at": None}, "cannot be null"),
        ({"status": "cancelled", "released_at": None}, "cannot be null"),
    ],
)
def test_stock_reservation_update_rejects_invalid_status_or_release_timestamp(
    payload, message
):
    with pytest.raises(PayloadValidationError, match=message):
        validate_update_payload(
            "inventory_stock_reservation",
            CONTRACTS["inventory_stock_reservation"]["schema_version"],
            payload,
        )


def test_stock_reservation_update_does_not_infer_omitted_release_timestamp():
    validate_update_payload(
        "inventory_stock_reservation",
        CONTRACTS["inventory_stock_reservation"]["schema_version"],
        {"status": "released"},
    )


@pytest.mark.parametrize("event_type", [
    "registered", "issued", "returned", "handed_over", "missing_reported",
    "recovered", "missing_confirmed_lost", "repair_started", "repair_completed", "retired",
])
def test_tool_event_projection_accepts_supported_event_types(event_type):
    payload = make_payload("inventory_tool_event")
    payload["event_type"] = event_type
    source_field = {
        "issued": "stock_transaction_line_id", "returned": "stock_transaction_line_id",
        "handed_over": "custody_handover_line_id",
        "missing_reported": "missing_investigation_id", "recovered": "missing_investigation_id",
        "missing_confirmed_lost": "missing_investigation_id",
    }.get(event_type)
    if source_field:
        payload[source_field] = uid()
    validate_delivery_payload("inventory_tool_event", 1, payload)


@pytest.mark.parametrize(("event_type", "field"), [
    ("issued", "custody_handover_line_id"), ("returned", "missing_investigation_id"),
    ("handed_over", "stock_transaction_line_id"), ("missing_reported", "custody_handover_line_id"),
    ("recovered", "stock_transaction_line_id"), ("missing_confirmed_lost", "custody_handover_line_id"),
    ("registered", "stock_transaction_line_id"), ("repair_started", "missing_investigation_id"),
    ("repair_completed", "custody_handover_line_id"), ("retired", "stock_transaction_line_id"),
])
def test_tool_event_projection_rejects_invalid_source_shape(event_type, field):
    payload = make_payload("inventory_tool_event")
    payload["event_type"] = event_type
    payload[field] = uid()
    with pytest.raises(PayloadValidationError, match="source references"):
        validate_delivery_payload("inventory_tool_event", 1, payload)


def test_tool_event_projection_rejects_unsupported_event_type():
    payload = make_payload("inventory_tool_event")
    payload["event_type"] = "unknown"
    with pytest.raises(PayloadValidationError, match="unsupported tool event type"):
        validate_delivery_payload("inventory_tool_event", 1, payload)


@pytest.mark.parametrize(("status", "acknowledged_at", "cancelled_at"), [
    ("pending", None, None),
    ("acknowledged", "2026-12-18T12:00:00+11:00", None),
    ("cancelled", None, "2026-12-18T12:00:00+11:00"),
])
def test_tool_handover_projection_accepts_visible_lifecycle_shapes(status, acknowledged_at, cancelled_at):
    payload = make_payload("inventory_tool_custody_handover")
    payload["status"] = status
    payload["acknowledged_at"] = acknowledged_at
    payload["cancelled_at"] = cancelled_at
    validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


@pytest.mark.parametrize(("field", "value", "message"), [
    ("handover_code", "lowercase", "uppercase"),
    ("handover_code", "   ", "must not be empty"),
    ("status", "unknown", "unsupported custody handover status"),
])
def test_tool_handover_projection_rejects_invalid_domains(field, value, message):
    payload = make_payload("inventory_tool_custody_handover")
    payload[field] = value
    with pytest.raises(PayloadValidationError, match=message):
        validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


def test_tool_handover_projection_rejects_same_outgoing_and_incoming_employee():
    payload = make_payload("inventory_tool_custody_handover")
    payload["incoming_employee_id"] = payload["outgoing_employee_id"]
    with pytest.raises(PayloadValidationError, match="must be different"):
        validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


def test_tool_handover_projection_rejects_same_employee_on_handover_line():
    payload = make_payload("inventory_tool_custody_handover")
    payload["lines"][0]["to_employee_id"] = payload["lines"][0]["from_employee_id"]
    with pytest.raises(PayloadValidationError, match="from and to employees must be different"):
        validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


def test_tool_handover_projection_rejects_duplicate_tool_asset_lines():
    payload = make_payload("inventory_tool_custody_handover")
    duplicate = dict(payload["lines"][0])
    duplicate["id"] = str(uuid.uuid4())
    payload["lines"].append(duplicate)
    with pytest.raises(PayloadValidationError, match="must be unique within the handover"):
        validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


@pytest.mark.parametrize(("status", "acknowledged_at", "cancelled_at"), [
    ("pending", "2026-12-18T12:00:00+11:00", None),
    ("pending", None, "2026-12-18T12:00:00+11:00"),
    ("acknowledged", None, None),
    ("acknowledged", "2026-12-18T12:00:00+11:00", "2026-12-18T12:00:00+11:00"),
    ("cancelled", "2026-12-18T12:00:00+11:00", "2026-12-18T12:00:00+11:00"),
])
def test_tool_handover_projection_rejects_invalid_lifecycle_shapes(status, acknowledged_at, cancelled_at):
    payload = make_payload("inventory_tool_custody_handover")
    payload["status"] = status
    payload["acknowledged_at"] = acknowledged_at
    payload["cancelled_at"] = cancelled_at
    with pytest.raises(PayloadValidationError, match="handover"):
        validate_delivery_payload("inventory_tool_custody_handover", 1, payload)


def test_tool_handover_partial_update_checks_only_supplied_lifecycle_facts():
    validate_update_payload("inventory_tool_custody_handover", 1, {"status": "acknowledged"})
    with pytest.raises(PayloadValidationError, match="acknowledged handover"):
        validate_update_payload("inventory_tool_custody_handover", 1, {"status": "acknowledged", "acknowledged_at": None})
    with pytest.raises(PayloadValidationError, match="pending handover"):
        validate_update_payload("inventory_tool_custody_handover", 1, {"status": "pending", "cancelled_at": "2026-12-18T12:00:00+11:00"})


@pytest.mark.parametrize(("status", "resolved_at", "found_by"), [
    ("open", None, None),
    ("recovered", "2026-12-18T12:00:00+11:00", "employee"),
    ("confirmed_lost", "2026-12-18T12:00:00+11:00", None),
])
def test_tool_missing_investigation_projection_accepts_visible_lifecycle_shapes(status, resolved_at, found_by):
    payload = make_payload("inventory_tool_missing_investigation")
    payload["status"] = status
    payload["resolved_at"] = resolved_at
    payload["found_by_employee_id"] = uid() if found_by else None
    validate_delivery_payload("inventory_tool_missing_investigation", 1, payload)


@pytest.mark.parametrize(("field", "value", "message"), [
    ("investigation_code", "lowercase", "uppercase"),
    ("investigation_code", "   ", "must not be empty"),
    ("status", "unknown", "unsupported missing-investigation status"),
])
def test_tool_missing_investigation_projection_rejects_invalid_domains(field, value, message):
    payload = make_payload("inventory_tool_missing_investigation")
    payload[field] = value
    with pytest.raises(PayloadValidationError, match=message):
        validate_delivery_payload("inventory_tool_missing_investigation", 1, payload)


@pytest.mark.parametrize(("status", "resolved_at", "found_by"), [
    ("open", "2026-12-18T12:00:00+11:00", None),
    ("open", None, "employee"),
    ("recovered", None, "employee"),
    ("recovered", "2026-12-18T12:00:00+11:00", None),
    ("confirmed_lost", "2026-12-18T12:00:00+11:00", "employee"),
    ("confirmed_lost", None, None),
])
def test_tool_missing_investigation_projection_rejects_invalid_lifecycle_shapes(status, resolved_at, found_by):
    payload = make_payload("inventory_tool_missing_investigation")
    payload["status"] = status
    payload["resolved_at"] = resolved_at
    payload["found_by_employee_id"] = uid() if found_by else None
    with pytest.raises(PayloadValidationError, match="investigation"):
        validate_delivery_payload("inventory_tool_missing_investigation", 1, payload)


def test_tool_missing_investigation_partial_update_checks_only_supplied_facts():
    validate_update_payload("inventory_tool_missing_investigation", 1, {"status": "recovered"})
    with pytest.raises(PayloadValidationError, match="recovered investigation"):
        validate_update_payload("inventory_tool_missing_investigation", 1, {"status": "recovered", "resolved_at": None})
    with pytest.raises(PayloadValidationError, match="cannot contain a finder"):
        validate_update_payload("inventory_tool_missing_investigation", 1, {"status": "confirmed_lost", "found_by_employee_id": uid()})
