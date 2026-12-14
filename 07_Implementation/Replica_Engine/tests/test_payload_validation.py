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
