"""Strict validation of backend-delivered replica payloads.

The generated delivery contract is authoritative for field allowlists,
nested field allowlists and schema versions.

Entity-specific nullability and primitive representations are maintained
here from the backend delivery serializers. This module does not import
backend ORM models.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


_CONTRACT_PATH = Path(__file__).with_name("delivery_contracts.json")

try:
    _CONTRACTS: dict[str, dict[str, Any]] = json.loads(
        _CONTRACT_PATH.read_text(encoding="utf-8")
    )
except (OSError, json.JSONDecodeError) as exc:
    raise RuntimeError("Replica delivery contracts are missing or invalid.") from exc


_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
_FIXED_3_RE = re.compile(r"^-?(?:0|[1-9][0-9]*)\.[0-9]{3}$")
_DECIMAL_RE = re.compile(r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?$")

# Mirror the PostgreSQL NUMERIC precision/scale of delivered decimal fields.
# Fixed-three-place inventory quantities all use NUMERIC(16, 3).
_FIXED_3_PRECISION = (16, 3)
_DECIMAL_PRECISION: dict[str, tuple[int, int]] = {
    "container_capacity_litres": (12, 3),
    "minimum_stock_threshold": (16, 3),
    "expected_duration_hours": (10, 2),
    "estimated_hours_per_person": (10, 2),
}
# Mirror the backend CHECK constraints for delivered decimal fields.
_DECIMAL_MINIMUMS = {
    "container_capacity_litres": (Decimal("0"), False),
    "minimum_stock_threshold": (Decimal("0"), True),
    "expected_duration_hours": (Decimal("0"), False),
    "estimated_hours_per_person": (Decimal("0"), False),
}
# Entity-specific CHECK constraints for fixed-three-place inventory quantities.
_FIXED_3_MINIMUMS: dict[str, dict[str, tuple[Decimal, bool]]] = {
    "inventory_reorder_alert_acknowledgement": {
        "quantity_available": (Decimal("0"), True),
        "minimum_quantity": (Decimal("0"), True),
    },
    "inventory_reorder_threshold": {
        "minimum_quantity": (Decimal("0"), True),
    },
    "inventory_stock_transfer_discrepancy": {
        "quantity_lost": (Decimal("0"), False),
    },
    "inventory_stock_reservation": {
        "quantity_reserved": (Decimal("0"), False),
    },
}


class PayloadValidationError(ValueError):
    """A delivered payload does not match its registered delivery contract."""


# Nullability is entity-specific. A field absent from these sets is required
# to have a non-null value in a complete projection.
#
# These rules describe values emitted by the delivery serializers, not
# database write constraints or ORM model declarations.
_NULLABLE_FIELDS: dict[str, set[str]] = {
    "department": {"description"},
    "employee": {"preferred_name"},
    "employment_assignment": {"department_id", "project_id", "end_date"},
    "employment_period": {"end_date", "status_changed_at"},
    "employment_status_event": {"from_status"},
    "position": {"description"},
    "site": {"description"},
    "project": {"description", "start_date", "end_date"},
    "project_department_assignment": {"end_date"},
    "project_site_assignment": {"end_date"},
    "project_team_appointment": {"end_date", "scope_of_responsibility"},
    "reference_category": {"description"},
    "reference_item": set(),
    "reference_item_version": {"description", "parent_item_id"},

    "inventory_item": {
        "description", "manufacturer", "manufacturer_part_number", "barcode",
        "package_description", "container_capacity_litres",
        "minimum_stock_threshold", "created_at", "updated_at",
    },
    "inventory_location": {
        "parent_location_id", "site_id", "project_id", "description",
        "created_at", "updated_at",
    },
    "inventory_reorder_threshold": {"container_state", "created_at", "updated_at"},
    "inventory_reorder_alert_acknowledgement": {"occurred_at"},
    "inventory_goods_receipt": {
        "received_at", "supplier_name", "supplier_delivery_reference",
        "purchase_order_reference", "stock_transaction_id", "posted_at",
        "created_at", "updated_at",
    },
    "inventory_stock_count": {
        "counted_at", "reviewed_at", "posted_transaction_id", "posted_at",
        "created_at", "updated_at",
    },
    "inventory_stock_adjustment": {
        "adjusted_at", "reviewed_at", "posted_transaction_id", "posted_at",
        "created_at", "updated_at",
    },
    "inventory_container_reclassification": {
        "reclassified_at", "reviewed_at", "posted_transaction_id", "posted_at", "cancelled_at",
        "created_at", "updated_at",
    },
    "inventory_stock_request": {
        "project_id", "project_location_id", "requested_at", "needed_by",
        "approved_at", "created_at", "updated_at",
    },
    "inventory_stock_reservation": {
        "container_state", "project_id", "released_at", "created_at", "updated_at",
    },
    "inventory_stock_issue": {
        "acknowledged_at", "created_at", "updated_at",
    },
    "inventory_stock_return": {
        "posted_at", "acknowledged_at", "created_at", "updated_at",
    },
    "inventory_stock_transaction": {
        "created_at", "updated_at",
    },
    "inventory_stock_transfer": {
        "requested_at", "dispatched_at", "dispatched_by_employee_id",
        "dispatch_transaction_id", "created_at", "updated_at",
    },
    "inventory_stock_transfer_receipt": {
        "received_at", "posted_at", "created_at", "updated_at",
    },
    "inventory_stock_transfer_discrepancy": {
        "reported_at", "reviewed_at", "posted_at", "cancelled_at", "created_at", "updated_at",
    },
    "inventory_tool_asset": {
        "serial_number", "current_location_id", "current_custodian_employee_id",
        "current_project_id", "registered_at", "created_at", "updated_at",
    },
    "inventory_tool_event": {
        "occurred_at", "from_location_id", "to_location_id", "from_employee_id",
        "to_employee_id", "project_id", "stock_transaction_line_id",
        "custody_handover_line_id", "missing_investigation_id", "created_at",
    },
    "inventory_tool_custody_handover": {
        "acknowledged_at", "cancelled_at", "created_at", "updated_at",
    },
    "inventory_tool_missing_investigation": {
        "reported_at", "resolved_at", "found_by_employee_id", "created_at", "updated_at",
    },

    "task": {
        "description", "expected_outcome", "category_code",
        "completion_criteria", "planned_start_date", "target_completion_date",
        "expected_duration_hours", "acknowledged_at", "actual_start_at",
        "blocked_at", "suspended_at", "cancelled_at", "completed_at",
        "verified_at", "responsible_employee_id", "plan_revision_id",
        "stage_id", "activity_id", "project_location_id",
        "created_at", "updated_at",
    },
    "task_assignment_history": {
        "previous_employee_id", "new_employee_id",
    },
    "task_contributor": {
        "employee_id", "ended_at",
    },
    "task_dependency": {"ended_at"},
    "task_status_history": set(),
    "task_workforce_requirement": {
        "required_position_id", "competency_definition_id",
        "required_competency_level", "authorisation_definition_id",
        "required_authorisation_level", "required_start_date",
        "required_end_date", "estimated_hours_per_person",
        "minimum_experience_months", "superseded_at",
        "created_at", "updated_at",
    },
}


# Nullability for each nested aggregate line type.
_NULLABLE_NESTED_FIELDS: dict[str, dict[str, set[str]]] = {
    "inventory_goods_receipt": {
        "lines": {"quantity_expected", "container_state"},
    },
    "inventory_stock_request": {
        "lines": {"quantity_approved", "container_state"},
    },
    "inventory_stock_count": {
        "lines": {"container_state"},
    },
    "inventory_stock_adjustment": {
        "lines": {"container_state"},
    },
    "inventory_stock_return": {
        "lines": {"container_state"},
    },
    "inventory_stock_transfer": {
        "lines": {"container_state"},
    },
    "inventory_stock_transfer_receipt": {
        "lines": {"container_state"},
    },
    "inventory_stock_transaction": {
        "lines": {
            "from_location_id", "to_location_id", "from_container_state",
            "to_container_state", "tool_asset_id",
            "goods_receipt_line_id", "stock_count_line_id",
            "stock_adjustment_line_id", "container_reclassification_line_id",
            "reservation_id", "return_line_id", "transfer_line_id",
            "transfer_receipt_line_id", "stock_request_line_id",
        },
    },
}


# A complete posted stock transaction is only delivered when it has at least
# one movement line. The backend producer and scope resolver both enforce this.
_NONEMPTY_NESTED_FIELDS: dict[str, set[str]] = {
    "inventory_stock_transaction": {"lines"},
}


_BOOL_FIELDS = {
    "is_active", "is_current", "approval_required",
    "acknowledgement_required", "verification_required",
    "supervision_required", "rain_day_eligible",
    "allow_custom_values", "is_hierarchical",
}

_INT_FIELDS = {
    "line_number", "version_number", "required_headcount",
    "minimum_experience_months", "lag_days",
}
_POSTGRES_INTEGER_MIN = -(2**31)
_POSTGRES_INTEGER_MAX = (2**31) - 1
# Mirror the backend CHECK constraints for delivered integer fields.
_INT_MINIMUMS = {
    "line_number": 1,
    "version_number": 1,
    "required_headcount": 1,
    "minimum_experience_months": 0,
    "lag_days": 0,
}

_DATE_FIELDS = {
    "start_date", "end_date", "effective_date", "planned_start_date",
    "target_completion_date", "effective_from",
    "required_start_date", "required_end_date", "needed_by",
}

# Mirror backend CHECK constraints that order optional schedule-date pairs.
_DATE_ORDER_CONSTRAINTS: dict[str, tuple[tuple[str, str], ...]] = {
    "task": (("planned_start_date", "target_completion_date"),),
    "task_workforce_requirement": (("required_start_date", "required_end_date"),),
    "project_site_assignment": (("start_date", "end_date"),),
    "project_department_assignment": (("start_date", "end_date"),),
    "project_team_appointment": (("start_date", "end_date"),),
    "employment_assignment": (("start_date", "end_date"),),
    "employment_period": (("start_date", "end_date"),),
}

# Mirror CHECK constraints requiring two delivered identity fields to differ.
_IDENTITY_DIFFERENCE_CONSTRAINTS: dict[str, tuple[tuple[str, str], ...]] = {
    "task_assignment_history": (("previous_employee_id", "new_employee_id"),),
    "task_dependency": (("prerequisite_task_id", "dependent_task_id"),),
}

_TASK_DEPENDENCY_TYPES = {
    "finish_to_start", "start_to_start", "finish_to_finish", "start_to_finish",
}

_TASK_STATUSES = {
    "proposed", "awaiting_approval", "approved", "assigned",
    "acknowledged", "in_progress", "blocked", "suspended",
    "completed", "verified", "cancelled",
}
_TASK_PRIORITIES = {"high", "normal", "low"}
_PROJECT_STATUSES = {"planned", "in_progress", "suspended", "completed", "abandoned"}
_PROJECT_PRIORITIES = {"high", "normal", "low"}
_PROJECT_SITE_ASSIGNMENT_TYPES = {"primary", "supporting"}
_PROJECT_DEPARTMENT_ASSIGNMENT_TYPES = {"responsible", "supporting"}
_PROJECT_TEAM_RESPONSIBILITIES = {"team_leader", "team_clerk"}
_REFERENCE_DATA_CODE_FIELDS = {"reference_category", "reference_item"}

# The backend dependency end-state CHECK also includes private actor/reason
# fields. The GM projection deliberately withholds those fields, so enforce
# the lifecycle invariant available in the delivered contract: is_active and
# ended_at must describe the same state.

_DECIMAL_FIELDS = {
    "container_capacity_litres", "minimum_stock_threshold",
    "expected_duration_hours", "estimated_hours_per_person",
}

_FIXED_3_FIELDS = {
    "quantity", "quantity_expected", "quantity_accepted",
    "quantity_received", "quantity_rejected", "quantity_requested",
    "quantity_approved", "quantity_reserved", "quantity_returned",
    "quantity_dispatched", "quantity_lost", "quantity_available",
    "counted_quantity", "system_quantity", "minimum_quantity",
}


_VISIBILITY_PAIRS: dict[str, tuple[tuple[str, str], ...]] = {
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


def _fail(path: str, message: str) -> None:
    raise PayloadValidationError(f"{path}: {message}")


def _is_uuid_field(name: str) -> bool:
    return name == "id" or name.endswith("_id")


def _is_timestamp_field(name: str) -> bool:
    return name.endswith("_at")


def _validate_uuid(value: Any, path: str) -> None:
    if not isinstance(value, str) or not _UUID_RE.fullmatch(value):
        _fail(path, "expected a canonical lowercase UUID string")
    try:
        uuid.UUID(value)
    except ValueError:
        _fail(path, "invalid UUID")


def _validate_timestamp(value: Any, path: str) -> None:
    if not isinstance(value, str):
        _fail(path, "expected an ISO-8601 timestamp string")

    pattern = (
        r"\d{4}-\d{2}-\d{2}T"
        r"\d{2}:\d{2}:\d{2}"
        r"(?:\.\d{1,6})?"
        r"(?:[+-]\d{2}:\d{2})?"
    )
    if re.fullmatch(pattern, value) is None:
        _fail(path, "invalid ISO-8601 timestamp format")

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        _fail(path, "invalid ISO-8601 timestamp")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        _fail(path, "timestamp must include a timezone")


def _validate_date(value: Any, path: str) -> None:
    if not isinstance(value, str):
        _fail(path, "expected an ISO date string")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
        _fail(path, "date must use YYYY-MM-DD format")
    try:
        date.fromisoformat(value)
    except ValueError:
        _fail(path, "invalid ISO date")


def _validate_numeric_precision(
    value: str, path: str, *, precision: int, scale: int
) -> None:
    unsigned = value[1:] if value.startswith("-") else value
    integer, separator, fractional = unsigned.partition(".")
    if len(integer) > precision - scale or (
        separator and len(fractional) > scale
    ):
        _fail(path, "exceeds the database numeric precision or scale")


def _validate_value(name: str, value: Any, path: str) -> None:
    if name in _BOOL_FIELDS:
        if type(value) is not bool:
            _fail(path, "expected a boolean")
        return

    if name in _INT_FIELDS:
        if type(value) is not int:
            _fail(path, "expected an integer")
        if not _POSTGRES_INTEGER_MIN <= value <= _POSTGRES_INTEGER_MAX:
            _fail(path, "outside the database INTEGER range")
        minimum = _INT_MINIMUMS.get(name)
        if minimum is not None and value < minimum:
            message = "must be greater than zero" if minimum == 1 else "must be non-negative"
            _fail(path, message)
        return

    if name in _DATE_FIELDS:
        _validate_date(value, path)
        return

    if _is_timestamp_field(name):
        _validate_timestamp(value, path)
        return

    if name in _FIXED_3_FIELDS:
        if not isinstance(value, str) or not _FIXED_3_RE.fullmatch(value):
            _fail(path, "expected a decimal string with exactly three fractional digits")
        try:
            Decimal(value)
        except InvalidOperation:
            _fail(path, "invalid decimal quantity")
        _validate_numeric_precision(
            value, path,
            precision=_FIXED_3_PRECISION[0],
            scale=_FIXED_3_PRECISION[1],
        )
        return

    if name in _DECIMAL_FIELDS:
        if not isinstance(value, str) or not _DECIMAL_RE.fullmatch(value):
            _fail(path, "expected a decimal string")
        try:
            Decimal(value)
        except InvalidOperation:
            _fail(path, "invalid decimal value")
        precision, scale = _DECIMAL_PRECISION[name]
        _validate_numeric_precision(value, path, precision=precision, scale=scale)
        minimum_rule = _DECIMAL_MINIMUMS.get(name)
        if minimum_rule is not None:
            minimum, inclusive = minimum_rule
            number = Decimal(value)
            if number < minimum or (not inclusive and number == minimum):
                message = "must be greater than zero" if not inclusive else "must be non-negative"
                _fail(path, message)
        return

    if _is_uuid_field(name):
        _validate_uuid(value, path)
        return

    if not isinstance(value, str):
        _fail(path, "expected a string")


def _validate_visibility(
    entity_type: str | dict[str, Any],
    payload: dict[str, Any] | str,
    path: str = "payload",
    *,
    complete: bool = True,
) -> None:
    # Preserve the original helper call form used by existing tests:
    # _validate_visibility(payload, entity_type).
    if isinstance(entity_type, dict):
        entity_type, payload = payload, entity_type

    if not isinstance(entity_type, str) or not isinstance(payload, dict):
        _fail(path, "invalid visibility-validation arguments")

    for id_key, visibility_key in _VISIBILITY_PAIRS.get(entity_type, ()):
        has_id = id_key in payload
        has_marker = visibility_key in payload

        if not complete and not has_id and not has_marker:
            continue

        if not complete and has_id and not has_marker:
            # Some update allowlists intentionally expose the reference ID
            # without exposing the serializer's visibility marker.
            continue

        if has_id != has_marker:
            _fail(
                path,
                f"{id_key} and {visibility_key} must be supplied together",
            )

        marker = payload[visibility_key]
        identifier = payload[id_key]

        allowed = {"none", "visible", "restricted"}
        if entity_type == "task_contributor":
            allowed = {"visible", "restricted"}

        if not isinstance(marker, str) or marker not in allowed:
            _fail(f"{path}.{visibility_key}", "invalid visibility marker")

        if marker == "visible":
            _validate_uuid(identifier, f"{path}.{id_key}")
        elif identifier is not None:
            _fail(
                f"{path}.{id_key}",
                "must be null when reference is not visible",
            )


def _validate_object(
    payload: Any,
    *,
    entity_type: str,
    allowed_fields: set[str],
    nested_contracts: dict[str, list[str]],
    path: str,
    require_exact: bool,
    complete: bool,
    nullable_fields: set[str],
    nested_nullable_fields: dict[str, set[str]],
) -> None:
    if not isinstance(payload, dict):
        _fail(path, "expected a JSON object")

    if any(not isinstance(key, str) for key in payload):
        _fail(path, "object field names must be strings")

    actual = set(payload)
    missing = allowed_fields - actual if require_exact else set()
    unexpected = actual - allowed_fields

    if missing:
        _fail(path, f"missing fields: {', '.join(sorted(missing))}")
    if unexpected:
        _fail(path, f"unexpected fields: {', '.join(sorted(unexpected))}")

    for name, value in payload.items():
        if name in nested_contracts:
            if not isinstance(value, list):
                _fail(f"{path}.{name}", "expected an array")
            if name in _NONEMPTY_NESTED_FIELDS.get(entity_type, set()) and not value:
                _fail(f"{path}.{name}", "must contain at least one row")

            line_fields = set(nested_contracts[name])
            line_nullable = nested_nullable_fields.get(name, set())

            aggregate_ids: set[str] = set()
            aggregate_line_numbers: set[int] = set()

            for index, line in enumerate(value):
                line_path = f"{path}.{name}[{index}]"
                _validate_object(
                    line,
                    entity_type=entity_type,
                    allowed_fields=line_fields,
                    nested_contracts={},
                    path=line_path,
                    require_exact=True,
                    complete=True,
                    nullable_fields=line_nullable,
                    nested_nullable_fields={},
                )

                # Nested rows are members of one delivered aggregate. Their
                # identities and (where present) line positions must be unique.
                line_id = line.get("id")
                if line_id is not None:
                    if line_id in aggregate_ids:
                        _fail(line_path, "duplicate nested aggregate row id")
                    aggregate_ids.add(line_id)

                line_number = line.get("line_number")
                if line_number is not None:
                    if line_number in aggregate_line_numbers:
                        _fail(line_path, "duplicate nested aggregate line_number")
                    aggregate_line_numbers.add(line_number)
            continue

        if value is None:
            if name not in nullable_fields:
                _fail(f"{path}.{name}", "null is not allowed for this entity field")
            continue

        _validate_value(name, value, f"{path}.{name}")
        fixed_minimum = _FIXED_3_MINIMUMS.get(entity_type, {}).get(name)
        if fixed_minimum is not None:
            minimum, inclusive = fixed_minimum
            number = Decimal(value)
            if number < minimum or (not inclusive and number == minimum):
                message = (
                    "must be greater than zero"
                    if not inclusive else "must be non-negative"
                )
                _fail(f"{path}.{name}", message)

    for start_field, end_field in _DATE_ORDER_CONSTRAINTS.get(entity_type, ()):
        start_value = payload.get(start_field)
        end_value = payload.get(end_field)
        if (
            start_value is not None
            and end_value is not None
            and end_value < start_value
        ):
            _fail(
                f"{path}.{end_field}",
                f"must be on or after {start_field}",
            )

    identity_constraints = _IDENTITY_DIFFERENCE_CONSTRAINTS.get(entity_type, ())
    for first_field, second_field in identity_constraints:
        first_value = payload.get(first_field)
        second_value = payload.get(second_field)
        if (
            first_value is not None
            and second_value is not None
            and first_value == second_value
        ):
            _fail(f"{path}.{second_field}", f"must differ from {first_field}")

    _validate_visibility(entity_type, payload, path, complete=complete)


def _validate_project_projection(
    payload: dict[str, Any], *, complete: bool = True
) -> None:
    """Validate Project CHECK constraints using delivered fields only."""
    if complete or "status" in payload:
        if payload["status"] not in _PROJECT_STATUSES:
            _fail("project.status", "unsupported project status")
    if complete or "priority" in payload:
        if payload["priority"] not in _PROJECT_PRIORITIES:
            _fail("project.priority", "unsupported project priority")


def _validate_project_assignment_projection(
    entity_type: str, payload: dict[str, Any]
) -> None:
    """Validate delivered project-assignment relationship domains."""
    field, allowed = {
        "project_site_assignment": (
            "relationship_type", _PROJECT_SITE_ASSIGNMENT_TYPES
        ),
        "project_department_assignment": (
            "relationship_type", _PROJECT_DEPARTMENT_ASSIGNMENT_TYPES
        ),
        "project_team_appointment": (
            "responsibility", _PROJECT_TEAM_RESPONSIBILITIES
        ),
    }[entity_type]
    if payload[field] not in allowed:
        _fail(f"{entity_type}.{field}", "unsupported project assignment value")



def _validate_reference_data_projection(
    entity_type: str, payload: dict[str, Any]
) -> None:
    """Mirror delivered reference-data casing and identity CHECK constraints."""
    if entity_type in _REFERENCE_DATA_CODE_FIELDS:
        if payload["code"] != payload["code"].upper():
            _fail(f"{entity_type}.code", "must contain uppercase characters only")
    if entity_type == "reference_category":
        if payload["owner_module"] != payload["owner_module"].lower():
            _fail("reference_category.owner_module", "must contain lowercase characters only")
    elif entity_type == "reference_item_version":
        parent_item_id = payload["parent_item_id"]
        if parent_item_id is not None and parent_item_id == payload["item_id"]:
            _fail("reference_item_version.parent_item_id", "must differ from item_id")


def _validate_task_projection(payload: dict[str, Any]) -> None:
    """Validate Task CHECK constraints using only fields in the GM projection."""
    status = payload["status"]
    if status not in _TASK_STATUSES:
        _fail("task.status", "unsupported task status")
    if payload["priority"] not in _TASK_PRIORITIES:
        _fail("task.priority", "unsupported task priority")

    owner_required_statuses = {
        "assigned", "acknowledged", "in_progress", "blocked",
        "suspended", "completed", "verified",
    }
    if (
        status in owner_required_statuses
        and payload["responsible_employee_visibility"] == "none"
    ):
        _fail(
            "task.responsible_employee_id",
            f"is required while task status is {status}",
        )

    required_timestamps = {
        "acknowledged": "acknowledged_at",
        "in_progress": "actual_start_at",
        "blocked": "blocked_at",
        "suspended": "suspended_at",
        "cancelled": "cancelled_at",
        "completed": "completed_at",
        "verified": "completed_at",
    }
    timestamp_field = required_timestamps.get(status)
    if timestamp_field is not None and payload[timestamp_field] is None:
        _fail(f"task.{timestamp_field}", f"is required while task status is {status}")

    if status == "acknowledged" and payload["acknowledgement_required"] is not True:
        _fail("task.acknowledgement_required", "must be true while task status is acknowledged")
    if status == "verified":
        if payload["verification_required"] is not True:
            _fail("task.verification_required", "must be true while task status is verified")
        if payload["verified_at"] is None:
            _fail("task.verified_at", "is required while task status is verified")


def _validate_task_workforce_requirement(
    payload: dict[str, Any], *, complete: bool = True
) -> None:
    """Validate delivered workforce-requirement CHECK invariants."""
    if complete:
        if payload["is_current"] and payload["superseded_at"] is not None:
            _fail("task_workforce_requirement.superseded_at", "must be null while the requirement is current")
        if not payload["is_current"] and payload["superseded_at"] is None:
            _fail("task_workforce_requirement.superseded_at", "is required when the requirement is not current")

        if (
            payload["competency_visibility"] == "none"
            and payload["required_competency_level"] is not None
        ):
            _fail(
                "task_workforce_requirement.required_competency_level",
                "requires a competency definition reference",
            )
        if (
            payload["authorisation_visibility"] == "none"
            and payload["required_authorisation_level"] is not None
        ):
            _fail(
                "task_workforce_requirement.required_authorisation_level",
                "requires an authorisation definition reference",
            )
    elif "is_current" in payload and "superseded_at" in payload:
        if payload["is_current"] and payload["superseded_at"] is not None:
            _fail("task_workforce_requirement.superseded_at", "must be null while the requirement is current")
        if not payload["is_current"] and payload["superseded_at"] is None:
            _fail("task_workforce_requirement.superseded_at", "is required when the requirement is not current")

def _validate_task_status_history(payload: dict[str, Any]) -> None:
    if payload["new_status"] not in _TASK_STATUSES:
        _fail("task_status_history.new_status", "unsupported task status")


def _validate_task_dependency_state(
    payload: dict[str, Any], *, path: str = "task_dependency"
) -> None:
    """Validate the delivered active/ended timestamp portion of the backend CHECK."""
    if "is_active" not in payload or "ended_at" not in payload:
        return

    if payload["is_active"] and payload["ended_at"] is not None:
        _fail(f"{path}.ended_at", "must be null while the dependency is active")
    if not payload["is_active"] and payload["ended_at"] is None:
        _fail(f"{path}.ended_at", "is required when the dependency is inactive")


_INVENTORY_ITEM_STOCK_METHODS = {
    "quantity", "volume", "full_empty_containers", "individual_asset",
    "periodic_count",
}
_INVENTORY_LOCATION_TYPES = {
    "warehouse", "storage_area", "shelf", "workshop", "project_site",
    "vehicle", "other",
}


def _validate_inventory_item(payload: dict[str, Any]) -> None:
    """Mirror the delivered inventory-item identity and setup CHECK constraints."""
    if payload["item_code"] != payload["item_code"].upper():
        _fail("inventory_item.item_code", "must contain uppercase characters only")
    for field in ("name", "category", "base_unit"):
        if not payload[field].strip():
            _fail(f"inventory_item.{field}", "must not be empty")
    stock_method = payload["stock_method"]
    if stock_method not in _INVENTORY_ITEM_STOCK_METHODS:
        _fail("inventory_item.stock_method", "unsupported inventory stock method")
    if stock_method == "full_empty_containers" and (
        payload["base_unit"] != "drum"
        or payload["container_capacity_litres"] is None
    ):
        _fail(
            "inventory_item",
            "full/empty container stock requires base unit 'drum' and a container capacity",
        )


def _validate_inventory_location(payload: dict[str, Any]) -> None:
    """Mirror the delivered inventory-location identity and relationship CHECKs."""
    if payload["location_code"] != payload["location_code"].upper():
        _fail(
            "inventory_location.location_code",
            "must contain uppercase characters only",
        )
    if not payload["name"].strip():
        _fail("inventory_location.name", "must not be empty")
    if payload["location_type"] not in _INVENTORY_LOCATION_TYPES:
        _fail("inventory_location.location_type", "unsupported inventory location type")
    if payload["parent_location_id"] == payload["id"]:
        _fail(
            "inventory_location.parent_location_id",
            "cannot reference the location itself",
        )
    if (
        payload["location_type"] == "project_site"
        and payload["project_id"] is None
    ):
        _fail(
            "inventory_location.project_id",
            "is required for project-site locations",
        )


_INVENTORY_TOOL_ASSET_STATUSES = {
    "in_stock", "issued", "missing", "under_repair", "retired",
}
_INVENTORY_TOOL_ASSET_CONDITIONS = {
    "available", "quarantined", "damaged",
}
_INVENTORY_TOOL_ASSET_CUSTODY_FIELDS = {
    "status", "stock_condition", "current_location_id",
    "current_custodian_employee_id", "current_project_id",
}


def _validate_inventory_tool_asset_custody_shape(
    payload: dict[str, Any],
) -> None:
    """Validate the backend custody shape when every required field is known."""
    if not _INVENTORY_TOOL_ASSET_CUSTODY_FIELDS.issubset(payload):
        return

    status = payload["status"]
    condition = payload["stock_condition"]
    location_id = payload["current_location_id"]
    custodian_id = payload["current_custodian_employee_id"]
    project_id = payload["current_project_id"]

    valid = (
        (
            status == "in_stock"
            and condition == "available"
            and location_id is not None
            and custodian_id is None
            and project_id is None
        )
        or (
            status == "issued"
            and condition == "available"
            and location_id is None
            and custodian_id is not None
        )
        or (
            status == "missing"
            and ((location_id is not None and custodian_id is None)
                 or (location_id is None and custodian_id is not None))
        )
        or (
            status == "under_repair"
            and condition in {"quarantined", "damaged"}
            and location_id is not None
            and custodian_id is None
            and project_id is None
        )
        or (
            status == "retired"
            and location_id is None
            and custodian_id is None
            and project_id is None
        )
    )
    if not valid:
        _fail(
            "inventory_tool_asset",
            "status, condition and current custody references have an invalid combination",
        )


def _validate_inventory_tool_asset(payload: dict[str, Any]) -> None:
    """Mirror delivered asset-tag, status, condition and custody CHECKs."""
    asset_tag = payload["asset_tag"]
    if not asset_tag.strip():
        _fail("inventory_tool_asset.asset_tag", "must not be empty")
    if asset_tag != asset_tag.upper():
        _fail("inventory_tool_asset.asset_tag", "must contain uppercase characters only")
    if payload["status"] not in _INVENTORY_TOOL_ASSET_STATUSES:
        _fail("inventory_tool_asset.status", "unsupported tool asset status")
    if payload["stock_condition"] not in _INVENTORY_TOOL_ASSET_CONDITIONS:
        _fail("inventory_tool_asset.stock_condition", "unsupported stock condition")
    _validate_inventory_tool_asset_custody_shape(payload)


def _validate_inventory_tool_asset_update(payload: dict[str, Any]) -> None:
    """Validate supplied asset domains without inferring omitted custody fields."""
    if (
        "status" in payload
        and payload["status"] not in _INVENTORY_TOOL_ASSET_STATUSES
    ):
        _fail("inventory_tool_asset.status", "unsupported tool asset status")
    if (
        "stock_condition" in payload
        and payload["stock_condition"] not in _INVENTORY_TOOL_ASSET_CONDITIONS
    ):
        _fail("inventory_tool_asset.stock_condition", "unsupported stock condition")
    _validate_inventory_tool_asset_custody_shape(payload)


_INVENTORY_TOOL_EVENT_TYPES = {
    "registered", "issued", "returned", "handed_over", "missing_reported",
    "recovered", "missing_confirmed_lost", "repair_started",
    "repair_completed", "retired",
}
_INVENTORY_TOOL_EVENT_STOCK_SOURCE_TYPES = {"issued", "returned"}
_INVENTORY_TOOL_EVENT_HANDOVER_SOURCE_TYPES = {"handed_over"}
_INVENTORY_TOOL_EVENT_INVESTIGATION_SOURCE_TYPES = {
    "missing_reported", "recovered", "missing_confirmed_lost",
}


def _validate_inventory_tool_event(payload: dict[str, Any]) -> None:
    """Mirror the delivered tool-event type and exclusive source-link CHECKs."""
    event_type = payload["event_type"]
    if event_type not in _INVENTORY_TOOL_EVENT_TYPES:
        _fail("inventory_tool_event.event_type", "unsupported tool event type")

    stock_line = payload["stock_transaction_line_id"]
    handover_line = payload["custody_handover_line_id"]
    investigation = payload["missing_investigation_id"]
    if event_type in _INVENTORY_TOOL_EVENT_STOCK_SOURCE_TYPES:
        valid = stock_line is not None and handover_line is None and investigation is None
    elif event_type in _INVENTORY_TOOL_EVENT_HANDOVER_SOURCE_TYPES:
        valid = stock_line is None and handover_line is not None and investigation is None
    elif event_type in _INVENTORY_TOOL_EVENT_INVESTIGATION_SOURCE_TYPES:
        valid = stock_line is None and handover_line is None and investigation is not None
    else:
        valid = stock_line is None and handover_line is None and investigation is None
    if not valid:
        _fail("inventory_tool_event", "source references do not match the event type")


_INVENTORY_TOOL_HANDOVER_STATUSES = {"pending", "acknowledged", "cancelled"}


def _validate_inventory_tool_handover(
    payload: dict[str, Any], *, complete: bool = True
) -> None:
    """Validate visible handover identity, status and lifecycle timestamp facts."""
    if complete or "handover_code" in payload:
        code = payload["handover_code"]
        if not code.strip():
            _fail("inventory_tool_custody_handover.handover_code", "must not be empty")
        if code != code.upper():
            _fail("inventory_tool_custody_handover.handover_code", "must contain uppercase characters only")
    if complete or {"outgoing_employee_id", "incoming_employee_id"}.issubset(payload):
        if payload["outgoing_employee_id"] == payload["incoming_employee_id"]:
            _fail("inventory_tool_custody_handover", "outgoing and incoming employees must be different")
    if "lines" in payload:
        seen_tool_assets: set[str] = set()
        for index, line in enumerate(payload["lines"]):
            if line["from_employee_id"] == line["to_employee_id"]:
                _fail(
                    f"inventory_tool_custody_handover.lines[{index}]",
                    "from and to employees must be different",
                )
            tool_asset_id = line["tool_asset_id"]
            if tool_asset_id in seen_tool_assets:
                _fail(
                    f"inventory_tool_custody_handover.lines[{index}].tool_asset_id",
                    "must be unique within the handover",
                )
            seen_tool_assets.add(tool_asset_id)
    if "status" not in payload:
        return
    status = payload["status"]
    if status not in _INVENTORY_TOOL_HANDOVER_STATUSES:
        _fail("inventory_tool_custody_handover.status", "unsupported custody handover status")
    acknowledged = payload.get("acknowledged_at")
    cancelled = payload.get("cancelled_at")
    if status == "pending" and (acknowledged is not None or cancelled is not None):
        _fail("inventory_tool_custody_handover", "pending handover cannot contain acknowledgement or cancellation timestamps")
    if status == "acknowledged" and (
        ("acknowledged_at" in payload and acknowledged is None) or cancelled is not None
    ):
        _fail("inventory_tool_custody_handover", "acknowledged handover requires its timestamp and cannot be cancelled")
    if status == "cancelled" and (
        acknowledged is not None or ("cancelled_at" in payload and cancelled is None)
    ):
        _fail("inventory_tool_custody_handover", "cancelled handover requires its cancellation timestamp and no acknowledgement")


_INVENTORY_TOOL_MISSING_STATUSES = {"open", "recovered", "confirmed_lost"}


def _validate_inventory_tool_missing_investigation(
    payload: dict[str, Any], *, complete: bool = True
) -> None:
    """Validate visible missing-investigation identity and lifecycle facts."""
    if complete or "investigation_code" in payload:
        code = payload["investigation_code"]
        if not code.strip():
            _fail("inventory_tool_missing_investigation.investigation_code", "must not be empty")
        if code != code.upper():
            _fail("inventory_tool_missing_investigation.investigation_code", "must contain uppercase characters only")
    if "status" not in payload:
        return
    status = payload["status"]
    if status not in _INVENTORY_TOOL_MISSING_STATUSES:
        _fail("inventory_tool_missing_investigation.status", "unsupported missing-investigation status")
    resolved_at = payload.get("resolved_at")
    found_by = payload.get("found_by_employee_id")
    if status == "open" and (resolved_at is not None or found_by is not None):
        _fail("inventory_tool_missing_investigation", "open investigation cannot contain resolution or finder details")
    if status == "recovered" and (
        ("resolved_at" in payload and resolved_at is None)
        or ("found_by_employee_id" in payload and found_by is None)
    ):
        _fail("inventory_tool_missing_investigation", "recovered investigation requires delivered resolution and finder details")
    if status == "confirmed_lost" and (
        ("resolved_at" in payload and resolved_at is None) or found_by is not None
    ):
        _fail(
            "inventory_tool_missing_investigation",
            "confirmed-lost investigation requires resolution and cannot contain a finder",
        )


_INVENTORY_STOCK_RESERVATION_STATUSES = {
    "active", "fulfilled", "released", "cancelled",
}


def _validate_inventory_stock_reservation(payload: dict[str, Any]) -> None:
    """Validate reservation domains and delivered release evidence."""
    if payload["reservation_code"] != payload["reservation_code"].upper():
        _fail(
            "inventory_stock_reservation.reservation_code",
            "must contain uppercase characters only",
        )
    if not payload["unit"].strip():
        _fail("inventory_stock_reservation.unit", "must not be empty")
    if payload["stock_condition"] != "available":
        _fail(
            "inventory_stock_reservation.stock_condition",
            "must be available",
        )
    container_state = payload["container_state"]
    if container_state is not None and container_state not in {"full", "empty"}:
        _fail(
            "inventory_stock_reservation.container_state",
            "must be full, empty or null",
        )
    status = payload["status"]
    if status not in _INVENTORY_STOCK_RESERVATION_STATUSES:
        _fail("inventory_stock_reservation.status", "unsupported reservation status")
    if status in {"released", "cancelled"} and payload["released_at"] is None:
        _fail(
            "inventory_stock_reservation.released_at",
            "is required when the reservation is released or cancelled",
        )


def _validate_inventory_stock_reservation_update(
    payload: dict[str, Any],
) -> None:
    """Validate only reservation update facts present in the partial payload."""
    status = payload.get("status")
    if status is not None and status not in _INVENTORY_STOCK_RESERVATION_STATUSES:
        _fail("inventory_stock_reservation.status", "unsupported reservation status")
    if (
        status in {"released", "cancelled"}
        and "released_at" in payload
        and payload["released_at"] is None
    ):
        _fail(
            "inventory_stock_reservation.released_at",
            "cannot be null when the reservation is released or cancelled",
        )


def _validate_inventory_stock_transaction(payload: dict[str, Any]) -> None:
    """Mirror the backend's posted stock transaction and line CHECK constraints."""
    path = "inventory_stock_transaction"
    if payload["status"] != "posted":
        _fail(f"{path}.status", "only posted stock transactions may be delivered")

    transaction_types = {
        "receipt", "issue", "transfer", "adjustment",
        "return", "consumption", "container_reclassification",
    }
    if payload["transaction_type"] not in transaction_types:
        _fail(f"{path}.transaction_type", "unsupported stock transaction type")

    lines = payload["lines"]
    if not lines:
        _fail(f"{path}.lines", "must contain at least one row")

    movement_types = {
        "receipt", "issue", "transfer", "adjustment_in",
        "adjustment_out", "return", "consumption", "container_reclassify",
    }
    conditions = {"available", "quarantined", "damaged"}
    container_states = {"full", "empty"}
    unique_line_references = {
        "tool_asset_id": set(),
        "stock_count_line_id": set(),
        "stock_adjustment_line_id": set(),
        "container_reclassification_line_id": set(),
    }

    for index, line in enumerate(lines):
        line_path = f"{path}.lines[{index}]"
        movement = line["movement_type"]
        if movement not in movement_types:
            _fail(f"{line_path}.movement_type", "unsupported stock movement type")
        if line["stock_condition"] not in conditions:
            _fail(f"{line_path}.stock_condition", "unsupported stock condition")
        if line["line_number"] <= 0:
            _fail(f"{line_path}.line_number", "must be greater than zero")
        quantity = Decimal(line["quantity"])
        if quantity <= 0:
            _fail(f"{line_path}.quantity", "must be greater than zero")
        if line["tool_asset_id"] is not None and quantity != Decimal("1.000"):
            _fail(f"{line_path}.quantity", "individually tracked tool movements must have quantity one")
        if not line["unit"].strip():
            _fail(f"{line_path}.unit", "must not be empty")

        for field in ("from_container_state", "to_container_state"):
            state = line[field]
            if state is not None and state not in container_states:
                _fail(f"{line_path}.{field}", "must be full, empty or null")

        source = line["from_location_id"]
        destination = line["to_location_id"]
        if movement in {"receipt", "return", "adjustment_in"}:
            valid_shape = source is None and destination is not None
        elif movement in {"issue", "consumption", "adjustment_out"}:
            valid_shape = source is not None and destination is None
        elif movement == "transfer":
            valid_shape = source is not None and destination is not None and source != destination
        else:  # container_reclassify
            valid_shape = source is not None and destination is not None and source == destination
        if not valid_shape:
            _fail(f"{line_path}", "location references do not match the movement type")

        if (
            source is not None
            and destination is not None
            and source == destination
            and movement != "container_reclassify"
        ):
            _fail(f"{line_path}", "source and destination locations must differ")

        from_state = line["from_container_state"]
        to_state = line["to_container_state"]
        if movement == "container_reclassify" and (
            from_state is None or to_state is None or from_state == to_state
        ):
            _fail(f"{line_path}", "container reclassification requires different non-null container states")

        if (movement == "return") != (line["return_line_id"] is not None):
            _fail(f"{line_path}.return_line_id", "must be present only for return movements")

        transfer_line = line["transfer_line_id"]
        transfer_receipt_line = line["transfer_receipt_line_id"]
        if transfer_line is not None and (
            movement != "issue" or transfer_receipt_line is not None
        ):
            _fail(f"{line_path}.transfer_line_id", "is only valid for transfer issue movements")
        if transfer_receipt_line is not None and (
            movement != "receipt" or transfer_line is not None
        ):
            _fail(f"{line_path}.transfer_receipt_line_id", "is only valid for transfer receipt movements")

        if line["stock_count_line_id"] is not None and movement not in {"adjustment_in", "adjustment_out"}:
            _fail(f"{line_path}.stock_count_line_id", "is only valid for adjustment movements")
        if line["stock_adjustment_line_id"] is not None and movement not in {"adjustment_in", "adjustment_out"}:
            _fail(f"{line_path}.stock_adjustment_line_id", "is only valid for adjustment movements")
        if line["container_reclassification_line_id"] is not None and movement != "container_reclassify":
            _fail(f"{line_path}.container_reclassification_line_id", "is only valid for container reclassification")
        if (
            line["stock_count_line_id"] is not None
            and line["stock_adjustment_line_id"] is not None
        ):
            _fail(f"{line_path}", "cannot reference both a stock count line and a stock adjustment line")

        for field, seen in unique_line_references.items():
            identifier = line[field]
            if identifier is None:
                continue
            if identifier in seen:
                _fail(f"{line_path}.{field}", "duplicate source reference within stock transaction")
            seen.add(identifier)


def _contract(entity_type: str, schema_version: int) -> dict[str, Any]:
    if not isinstance(entity_type, str) or entity_type.casefold() != entity_type:
        _fail("entity_type", "entity type must be canonical lowercase text")

    contract = _CONTRACTS.get(entity_type)
    if contract is None:
        _fail("entity_type", "unknown entity type")

    if type(schema_version) is not int or schema_version != contract["schema_version"]:
        _fail("schema_version", "unsupported delivery schema version")

    if entity_type not in _NULLABLE_FIELDS:
        _fail("entity_type", "entity has no registered nullability policy")

    return contract


def _validate_employment_projection(entity_type: str, payload: dict[str, Any]) -> None:
    """Enforce the employment lifecycle shapes guaranteed by the backend models."""
    if entity_type == "employment_period":
        status = payload["status"]
        if status not in {"active", "resigned", "dismissed", "deceased"}:
            _fail("employment_period.status", "unsupported employment status")
        if status == "active":
            if payload["end_date"] is not None or payload["status_changed_at"] is not None:
                _fail("employment_period", "active periods cannot contain a separation date or status-change timestamp")
        elif payload["end_date"] is None or payload["status_changed_at"] is None:
            _fail("employment_period", "separated periods require an end date and status-change timestamp")
        return

    if entity_type == "employment_status_event":
        event_type = payload["event_type"]
        if event_type not in {"commenced", "rehired", "resigned", "dismissed", "deceased"}:
            _fail("employment_status_event.event_type", "unsupported employment event type")
        if event_type in {"commenced", "rehired"}:
            if payload["from_status"] is not None or payload["to_status"] != "active":
                _fail("employment_status_event", "commencement and rehire events must transition from null to active")
        elif payload["from_status"] != "active" or payload["to_status"] != event_type:
            _fail("employment_status_event", "separation events must transition from active to their event status")


def validate_delivery_payload(
    entity_type: str,
    schema_version: int,
    payload: Any,
) -> None:
    """Validate a complete backend delivery projection."""
    contract = _contract(entity_type, schema_version)

    _validate_object(
        payload,
        entity_type=entity_type,
        allowed_fields=set(contract["delivery_fields"]),
        nested_contracts=contract["nested_fields"],
        path=entity_type,
        require_exact=True,
        complete=True,
        nullable_fields=_NULLABLE_FIELDS[entity_type],
        nested_nullable_fields=_NULLABLE_NESTED_FIELDS.get(entity_type, {}),
    )
    if entity_type in {"reference_category", "reference_item", "reference_item_version"}:
        _validate_reference_data_projection(entity_type, payload)
    elif entity_type == "inventory_item":
        _validate_inventory_item(payload)
    elif entity_type == "inventory_location":
        _validate_inventory_location(payload)
    elif entity_type == "project":
        _validate_project_projection(payload)
    elif entity_type in {
        "project_site_assignment", "project_department_assignment",
        "project_team_appointment",
    }:
        _validate_project_assignment_projection(entity_type, payload)
    elif entity_type == "inventory_tool_asset":
        _validate_inventory_tool_asset(payload)
    elif entity_type == "inventory_tool_event":
        _validate_inventory_tool_event(payload)
    elif entity_type == "inventory_tool_custody_handover":
        _validate_inventory_tool_handover(payload)
    elif entity_type == "inventory_tool_missing_investigation":
        _validate_inventory_tool_missing_investigation(payload)
    elif entity_type == "inventory_stock_reservation":
        _validate_inventory_stock_reservation(payload)
    elif entity_type == "inventory_stock_transaction":
        _validate_inventory_stock_transaction(payload)
    elif entity_type == "task":
        _validate_task_projection(payload)
    elif entity_type == "task_status_history":
        _validate_task_status_history(payload)
    elif entity_type == "task_workforce_requirement":
        _validate_task_workforce_requirement(payload)
    elif entity_type in {"employment_period", "employment_status_event"}:
        _validate_employment_projection(entity_type, payload)
    elif entity_type == "task_dependency":
        _validate_task_dependency_state(payload)
        if payload["relationship_type"] not in _TASK_DEPENDENCY_TYPES:
            _fail(
                "task_dependency.relationship_type",
                "unsupported dependency relationship type",
            )


def validate_update_payload(
    entity_type: str,
    schema_version: int,
    payload: Any,
) -> None:
    """Validate a non-empty partial update against the backend update allowlist."""
    contract = _contract(entity_type, schema_version)

    if not isinstance(payload, dict) or not payload:
        _fail(entity_type, "update payload must be a non-empty JSON object")

    allowed = set(contract["update_fields"])
    if not allowed:
        _fail(entity_type, "entity does not permit update payloads")

    actual = set(payload)
    unexpected = actual - allowed
    if unexpected:
        _fail(
            entity_type,
            f"update contains forbidden fields: {', '.join(sorted(unexpected))}",
        )

    _validate_object(
        payload,
        entity_type=entity_type,
        allowed_fields=allowed,
        nested_contracts=contract["nested_fields"],
        path=entity_type,
        require_exact=False,
        complete=False,
        nullable_fields=_NULLABLE_FIELDS[entity_type],
        nested_nullable_fields=_NULLABLE_NESTED_FIELDS.get(entity_type, {}),
    )
    if entity_type == "project":
        _validate_project_projection(payload, complete=False)
    elif entity_type == "inventory_tool_asset":
        _validate_inventory_tool_asset_update(payload)
    elif entity_type == "inventory_tool_custody_handover":
        _validate_inventory_tool_handover(payload, complete=False)
    elif entity_type == "inventory_tool_missing_investigation":
        _validate_inventory_tool_missing_investigation(payload, complete=False)
    elif entity_type == "inventory_stock_reservation":
        _validate_inventory_stock_reservation_update(payload)
    elif entity_type == "task_dependency":
        _validate_task_dependency_state(payload)
    elif entity_type == "task" and "status" in payload:
        if payload["status"] not in _TASK_STATUSES:
            _fail("task.status", "unsupported task status")
        if (
            payload["status"] in {
                "assigned", "acknowledged", "in_progress", "blocked",
                "suspended", "completed", "verified",
            }
            and "responsible_employee_id" in payload
            and payload["responsible_employee_id"] is None
        ):
            _fail("task.responsible_employee_id", "is required for this task status")
    elif entity_type == "task_workforce_requirement":
        _validate_task_workforce_requirement(payload, complete=False)
