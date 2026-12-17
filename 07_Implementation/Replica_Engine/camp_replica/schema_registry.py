"""Versioned GM replica projection schemas mirrored from backend sync policies.

Mirrors Backend ``SYNC_ENTITY_POLICIES`` at 40 entities as of 2026-12-17.
Any backend delivery entity or schema version change requires an explicit client update.
"""
from __future__ import annotations

SUPPORTED_ENTITY_SCHEMAS: dict[str, frozenset[int]] = {
    "department": frozenset({1}),
    "employee": frozenset({1}),
    "employment_assignment": frozenset({1}),
    "employment_period": frozenset({1}),
    "employment_status_event": frozenset({1}),
    "inventory_container_reclassification": frozenset({1}),
    "inventory_goods_receipt": frozenset({1}),
    "inventory_item": frozenset({1}),
    "inventory_location": frozenset({1}),
    "inventory_reorder_alert_acknowledgement": frozenset({1}),
    "inventory_reorder_threshold": frozenset({1}),
    "inventory_stock_adjustment": frozenset({1}),
    "inventory_stock_count": frozenset({1}),
    "inventory_stock_issue": frozenset({1}),
    "inventory_stock_request": frozenset({1}),
    "inventory_stock_reservation": frozenset({1}),
    "inventory_stock_return": frozenset({1}),
    "inventory_stock_transaction": frozenset({1}),
    "inventory_stock_transfer": frozenset({1}),
    "inventory_stock_transfer_discrepancy": frozenset({1}),
    "inventory_stock_transfer_receipt": frozenset({1}),
    "inventory_tool_asset": frozenset({1}),
    "inventory_tool_custody_handover": frozenset({1}),
    "inventory_tool_event": frozenset({1}),
    "inventory_tool_missing_investigation": frozenset({1}),
    "position": frozenset({1}),
    "project": frozenset({1}),
    "project_department_assignment": frozenset({1}),
    "project_site_assignment": frozenset({1}),
    "project_team_appointment": frozenset({1}),
    "reference_category": frozenset({1}),
    "reference_item": frozenset({1}),
    "reference_item_version": frozenset({1}),
    "site": frozenset({1}),
    "task": frozenset({1}),
    "task_assignment_history": frozenset({1}),
    "task_contributor": frozenset({1}),
    "task_dependency": frozenset({1}),
    "task_status_history": frozenset({1}),
    "task_workforce_requirement": frozenset({1}),
}


def default_supported_schemas() -> dict[str, frozenset[int]]:
    """Return the explicit supported registry for ReplicaStore construction."""
    return dict(SUPPORTED_ENTITY_SCHEMAS)
