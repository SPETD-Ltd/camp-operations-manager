"""Fail-closed policy registry for synchronisation entity types.

A registry entry is required before an entity can enter the inbound ledger or
outbox. Android delivery remains disabled until snapshot and delta delivery,
record-level scope invalidation, tombstones and end-to-end recovery are complete.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class SyncEntityPolicy:
    entity_type: str
    delivery_permission: str
    read_permission: str
    scope_kind: str
    create_permission: str | None
    update_permission: str | None
    delete_permission: str | None
    create_fields: frozenset[str]
    update_fields: frozenset[str]
    delivery_fields: frozenset[str]
    delivery_schema_version: int = 1
    android_enabled: bool = False


SYNC_ENTITY_POLICIES = {
    "employee": SyncEntityPolicy(
        entity_type="employee",
        delivery_permission="sync.delivery.employee",
        read_permission="employees.read",
        scope_kind="employee",
        create_permission="employees.create",
        update_permission="employees.update",
        delete_permission=None,
        create_fields=frozenset({
            "employee_number",
            "first_name",
            "last_name",
            "preferred_name",
        }),
        update_fields=frozenset({
            "employee_number",
            "first_name",
            "last_name",
            "preferred_name",
            "is_active",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "employee_number", "first_name",
            "last_name", "preferred_name", "is_active",
        }),
    ),
    "project": SyncEntityPolicy(
        entity_type="project",
        delivery_permission="sync.delivery.project",
        read_permission="projects.read",
        scope_kind="project",
        create_permission="projects.manage",
        update_permission="projects.manage",
        delete_permission="projects.manage",
        create_fields=frozenset({
            "code",
            "name",
            "status",
            "priority",
            "description",
            "start_date",
            "end_date",
        }),
        update_fields=frozenset({
            "code",
            "name",
            "status",
            "priority",
            "description",
            "start_date",
            "end_date",
            "is_active",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "code", "name", "description",
            "start_date", "end_date", "status", "priority", "is_active",
        }),
    ),
}


def normalize_sync_entity_type(value: str) -> str:
    normalized = value.strip().casefold()
    if not normalized or not all(
        char.isalnum() or char in "_."
        for char in normalized
    ):
        raise ValueError("Invalid synchronisation entity type.")
    return normalized


def get_sync_entity_policy(entity_type: str) -> SyncEntityPolicy:
    normalized = normalize_sync_entity_type(entity_type)
    policy = SYNC_ENTITY_POLICIES.get(normalized)
    if policy is None:
        raise ValueError(
            f"Synchronisation entity type '{normalized}' has no registered delivery policy."
        )
    return policy


def get_sync_write_permission(
    entity_type: str,
    operation_type: str,
) -> str:
    policy = get_sync_entity_policy(entity_type)
    permission = {
        "create": policy.create_permission,
        "update": policy.update_permission,
        "delete": policy.delete_permission,
    }.get(operation_type)
    if permission is None:
        raise ValueError(
            f"Operation '{operation_type}' is not supported for sync entity '{policy.entity_type}'."
        )
    return permission


def _contains_null_character(value) -> bool:
    if isinstance(value, str):
        return "\x00" in value
    if isinstance(value, dict):
        return any(
            _contains_null_character(key) or _contains_null_character(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_contains_null_character(item) for item in value)
    return False


def validate_sync_payload(
    entity_type: str,
    operation_type: str,
    payload: dict,
) -> dict:
    policy = get_sync_entity_policy(entity_type)
    if not isinstance(payload, dict):
        raise ValueError("Synchronisation payload must be a JSON object.")
    if operation_type not in {"create", "update", "delete"}:
        raise ValueError("Unsupported synchronisation operation type.")
    if any(not isinstance(key, str) for key in payload):
        raise ValueError("Synchronisation payload field names must be strings.")
    if _contains_null_character(payload):
        raise ValueError("Synchronisation payload cannot contain null characters.")
    get_sync_write_permission(entity_type, operation_type)
    if operation_type == "create":
        allowed_fields = policy.create_fields
    elif operation_type == "update":
        allowed_fields = policy.update_fields
    elif operation_type == "delete":
        if payload not in ({}, {"deleted": True}):
            raise ValueError(
                f"Delete payload for '{policy.entity_type}' may only contain the deleted marker."
            )
        return payload
    else:
        raise ValueError("Unsupported synchronisation operation type.")

    if not payload:
        raise ValueError(
            f"Payload for '{policy.entity_type}' {operation_type} must contain at least one approved field."
        )

    unknown_fields = set(payload) - allowed_fields
    if unknown_fields:
        names = ", ".join(sorted(unknown_fields))
        raise ValueError(
            f"Payload contains fields not approved for sync entity "
            f"'{policy.entity_type}': {names}."
        )

    if any(isinstance(value, (dict, list)) for value in payload.values()):
        raise ValueError(
            f"Nested payload fields are not approved for sync entity '{policy.entity_type}'."
        )
    return payload
