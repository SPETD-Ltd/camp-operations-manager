"""Declarative reference map consumed by GM replica validation.

This module records backend relationships and their delivery semantics.
The durable reference index applies these declarations at snapshot/delta
transaction boundaries; this file contains no database operations.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReferenceSpec:
    source_entity: str
    source_path: str
    target_entity: str
    target_path: str
    scope_key: str
    nullable: bool
    target_visibility: str = "may_be_withheld"
    notes: str = ""


# Paths use [] to denote a nested aggregate child. scope_key describes the
# strongest identity constraint confirmed by the backend model/trigger:
#   company       target belongs to the same company
#   company_item  target belongs to the same company and same inventory item
# target_visibility describes whether the full GM projection guarantees the
# target, whether independent policy may withhold it, or whether it is external.
#
# Missing-target handling is determined by target_visibility and the store's
# snapshot/delta lifecycle. A non-null field alone never implies target visibility.
EMPLOYMENT_REFERENCE_SPECS: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "employment_period", "employee_id",
        "employee", "id", "company", nullable=False,
        target_visibility="may_be_withheld",
        notes="Employee delivery may be independently restricted by employee-read scope.",
    ),
    ReferenceSpec(
        "employment_status_event", "employee_id",
        "employee", "id", "company", nullable=False,
        target_visibility="may_be_withheld",
        notes="Employee delivery may be independently restricted by employee-read scope.",
    ),
    ReferenceSpec(
        "employment_status_event", "employment_period_id",
        "employment_period", "id", "company", nullable=False,
        target_visibility="may_be_withheld",
        notes="The employment-period entity has its own independent delivery permission.",
    ),
)


INVENTORY_STOCK_TRANSACTION_REFERENCES: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].item_id",
        "inventory_item", "id", "company", nullable=False,
        target_visibility="required"),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].from_location_id",
        "inventory_location", "id", "company", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].to_location_id",
        "inventory_location", "id", "company", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].tool_asset_id",
        "inventory_tool_asset", "id", "company_item", nullable=True,
        notes=(
            "The FK proves company identity; the database trigger additionally "
            "requires the asset item to match the movement item for exact-tool "
            "issue/return movements."
        ),
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].goods_receipt_line_id",
        "inventory_goods_receipt", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_request_line_id",
        "inventory_stock_request", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].reservation_id",
        "inventory_stock_reservation", "id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].return_line_id",
        "inventory_stock_return", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].transfer_line_id",
        "inventory_stock_transfer", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].transfer_receipt_line_id",
        "inventory_stock_transfer_receipt", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_count_line_id",
        "inventory_stock_count", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_adjustment_line_id",
        "inventory_stock_adjustment", "lines[].id", "company_item", nullable=True,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].container_reclassification_line_id",
        "inventory_container_reclassification", "lines[].id", "company_item", nullable=True,
    ),
)

# Reverse links from warehouse source-document roots to their posted movement
# aggregate. These are lifecycle-dependent: nullable links are expected before
# posting/dispatch, while the non-nullable delivery fields are emitted only
# once their posting workflow has created the movement transaction.
INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "inventory_goods_receipt", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by goods-receipt posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_count", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by count posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_adjustment", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by adjustment posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_container_reclassification", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by reclassification posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_issue", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered issue aggregate.",
    ),
    ReferenceSpec(
        "inventory_stock_return", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered return aggregate.",
    ),
    ReferenceSpec(
        "inventory_stock_transfer", "dispatch_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Required after dispatch; nullable for draft/cancelled transfers.",
    ),
    ReferenceSpec(
        "inventory_stock_transfer_receipt", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered posted receipt aggregate.",
    ),
)

# Additional inventory aggregate references. These declarations map the
# warehouse roots and nested children to the corresponding delivered entity
# or explicitly external target. Nullability is reconciled against the
# delivery serializer contract and checked by regression tests.
INVENTORY_AGGREGATE_REFERENCES: tuple[ReferenceSpec, ...] = (
    ReferenceSpec("inventory_location", "parent_location_id", "inventory_location", "id", "company", nullable=True),
    ReferenceSpec("inventory_location", "site_id", "site", "id", "company", nullable=True, target_visibility="required"),
    ReferenceSpec("inventory_location", "project_id", "project", "id", "company", nullable=True, target_visibility="required"),

    ReferenceSpec("inventory_reorder_threshold", "item_id", "inventory_item", "id", "company", nullable=False, target_visibility="required"),
    ReferenceSpec("inventory_reorder_threshold", "location_id", "inventory_location", "id", "company", nullable=False),

    ReferenceSpec("inventory_goods_receipt", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_goods_receipt", "received_by_employee_id", "employee", "id", "company", nullable=False, target_visibility="required"),
    ReferenceSpec("inventory_goods_receipt", "lines[].item_id", "inventory_item", "id", "company", nullable=False, target_visibility="required"),

    ReferenceSpec("inventory_stock_count", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_count", "counted_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_count", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_adjustment", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_adjustment", "requested_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_adjustment", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_container_reclassification", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_container_reclassification", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_request", "requested_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_request", "project_id", "project", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec(
        "inventory_stock_request", "project_location_id", "project_location", "id",
        "company", nullable=True,
        notes="ProjectLocation is outside the current 38-entity replica registry.",
        target_visibility="external"),
    ReferenceSpec("inventory_stock_request", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_reservation", "request_line_id", "inventory_stock_request", "lines[].id", "company_item", nullable=False),
    ReferenceSpec("inventory_stock_reservation", "item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_reservation", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_reservation", "project_id", "project", "id", "company", nullable=True , target_visibility="required"),

    ReferenceSpec("inventory_stock_issue", "request_id", "inventory_stock_request", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_issue", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_issue", "issued_to_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_return", "original_issue_id", "inventory_stock_issue", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_return", "location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_return", "returned_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_return", "received_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_return", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec(
        "inventory_stock_return", "lines[].original_issue_transaction_line_id",
        "inventory_stock_transaction", "lines[].id", "company_item",
        notes=(
            "Database trigger requires a matching posted issue movement, same "
            "company/item, original issue aggregate and unit, with returnable "
            "quantity still outstanding."
        ),
        nullable=False),

    ReferenceSpec("inventory_stock_transfer", "source_location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_transfer", "destination_location_id", "inventory_location", "id", "company", nullable=False),
    ReferenceSpec("inventory_stock_transfer", "dispatched_by_employee_id", "employee", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_transfer_receipt", "transfer_id", "inventory_stock_transfer", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_receipt", "received_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_receipt", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_receipt", "lines[].transfer_line_id", "inventory_stock_transfer", "lines[].id", "company_item", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_stock_transfer_discrepancy", "transfer_id", "inventory_stock_transfer", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_discrepancy", "reported_by_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_discrepancy", "lines[].item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_stock_transfer_discrepancy", "lines[].transfer_line_id", "inventory_stock_transfer", "lines[].id", "company_item", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_tool_asset", "item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_asset", "current_location_id", "inventory_location", "id", "company", nullable=True),
    ReferenceSpec("inventory_tool_asset", "current_custodian_employee_id", "employee", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec("inventory_tool_asset", "current_project_id", "project", "id", "company", nullable=True , target_visibility="required"),

    ReferenceSpec("inventory_tool_event", "tool_asset_id", "inventory_tool_asset", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_event", "from_location_id", "inventory_location", "id", "company", nullable=True),
    ReferenceSpec("inventory_tool_event", "to_location_id", "inventory_location", "id", "company", nullable=True),
    ReferenceSpec("inventory_tool_event", "from_employee_id", "employee", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec("inventory_tool_event", "to_employee_id", "employee", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec("inventory_tool_event", "project_id", "project", "id", "company", nullable=True , target_visibility="required"),
    ReferenceSpec(
        "inventory_tool_event", "stock_transaction_line_id",
        "inventory_stock_transaction", "lines[].id", "company", nullable=True,
        notes="Event trigger requires the movement line to identify this same tool asset and match the issued/returned lifecycle.",
    ),
    ReferenceSpec(
        "inventory_tool_event", "custody_handover_line_id",
        "inventory_tool_custody_handover", "lines[].id", "company", nullable=True,
        notes="Event trigger requires the handover line to identify this same tool asset and acknowledged handover.",
     target_visibility="required"),
    ReferenceSpec(
        "inventory_tool_event", "missing_investigation_id",
        "inventory_tool_missing_investigation", "id", "company", nullable=True,
        notes="Event trigger requires the investigation to identify this same tool asset and matching case lifecycle.",
     target_visibility="required"),

    ReferenceSpec("inventory_tool_custody_handover", "project_id", "project", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_custody_handover", "outgoing_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_custody_handover", "incoming_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec(
        "inventory_tool_custody_handover", "lines[].tool_asset_id",
        "inventory_tool_asset", "id", "company", nullable=False,
        notes="Handover-line trigger checks the asset tag, issued state, project and outgoing custodian against the header.",
     target_visibility="required"),
    ReferenceSpec("inventory_tool_custody_handover", "lines[].from_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_custody_handover", "lines[].to_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),

    ReferenceSpec("inventory_tool_missing_investigation", "tool_asset_id", "inventory_tool_asset", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_missing_investigation", "project_id", "project", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec(
        "inventory_tool_missing_investigation", "last_issue_transaction_line_id",
        "inventory_stock_transaction", "lines[].id", "company",
        notes="Investigation trigger requires this to be the latest verified issued-event line for the same tool asset.",
     nullable=False),
    ReferenceSpec("inventory_tool_missing_investigation", "last_known_custodian_employee_id", "employee", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_tool_missing_investigation", "found_by_employee_id", "employee", "id", "company", nullable=True , target_visibility="required"),

    ReferenceSpec(
        "inventory_reorder_alert_acknowledgement", "alert_id", "inventory_reorder_alert",
        "id", "company", notes="Alert root is intentionally outside the 38-entity replica registry.",
        nullable=False, target_visibility="external"),
    ReferenceSpec("inventory_reorder_alert_acknowledgement", "threshold_id", "inventory_reorder_threshold", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_reorder_alert_acknowledgement", "item_id", "inventory_item", "id", "company", nullable=False , target_visibility="required"),
    ReferenceSpec("inventory_reorder_alert_acknowledgement", "location_id", "inventory_location", "id", "company", nullable=False),
)


TASK_REFERENCE_SPECS: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "task", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task", "responsible_employee_id", "employee", "id", "company",
        nullable=True, target_visibility="may_be_withheld",
    ),
    ReferenceSpec(
        "task", "plan_revision_id", "operational_plan_revision", "id", "company",
        nullable=True, notes="Operational plan revisions are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
    ReferenceSpec(
        "task", "stage_id", "operational_work_stage", "id", "company",
        nullable=True, notes="Operational work stages are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
    ReferenceSpec(
        "task", "activity_id", "operational_activity", "id", "company",
        nullable=True, notes="Operational activities are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
    ReferenceSpec(
        "task", "project_location_id", "project_location", "id", "company",
        nullable=True, notes="Project locations are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
    ReferenceSpec(
        "task_status_history", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_status_history", "task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_assignment_history", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_assignment_history", "task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_assignment_history", "previous_employee_id", "employee", "id", "company",
        nullable=True, target_visibility="may_be_withheld",
    ),
    ReferenceSpec(
        "task_assignment_history", "new_employee_id", "employee", "id", "company",
        nullable=True, target_visibility="may_be_withheld",
    ),
    ReferenceSpec(
        "task_contributor", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_contributor", "task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_contributor", "employee_id", "employee", "id", "company",
        nullable=True, target_visibility="may_be_withheld",
    ),
    ReferenceSpec(
        "task_dependency", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_dependency", "dependent_task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_dependency", "prerequisite_task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_workforce_requirement", "project_id", "project", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_workforce_requirement", "task_id", "task", "id", "company",
        nullable=False, target_visibility="required",
    ),
    ReferenceSpec(
        "task_workforce_requirement", "required_position_id", "position", "id", "company",
        nullable=True, target_visibility="may_be_withheld",
    ),
    ReferenceSpec(
        "task_workforce_requirement", "competency_definition_id", "competency_definition", "id", "company",
        nullable=True, notes="Competency definitions are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
    ReferenceSpec(
        "task_workforce_requirement", "authorisation_definition_id", "authorisation_definition", "id", "company",
        nullable=True, notes="Authorisation definitions are outside the 38-entity replica registry.",
        target_visibility="external",
    ),
)

ALL_INVENTORY_REFERENCE_SPECS: tuple[ReferenceSpec, ...] = (
    INVENTORY_STOCK_TRANSACTION_REFERENCES
    + INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES
    + INVENTORY_AGGREGATE_REFERENCES
)





ALL_REPLICA_REFERENCE_SPECS: tuple[ReferenceSpec, ...] = (
    EMPLOYMENT_REFERENCE_SPECS + ALL_INVENTORY_REFERENCE_SPECS + TASK_REFERENCE_SPECS
)

def validate_reference_registry(
    specs: tuple[ReferenceSpec, ...] = ALL_REPLICA_REFERENCE_SPECS,
) -> None:
    """Fail fast on malformed or duplicate declarative reference entries."""
    seen: set[tuple[str, str]] = set()
    for spec in specs:
        if not isinstance(spec, ReferenceSpec):
            raise ValueError("Reference registry entries must be ReferenceSpec values.")
        key = (spec.source_entity, spec.source_path)
        if key in seen:
            raise ValueError(f"Duplicate reference declaration: {key!r}")
        seen.add(key)
        if not spec.source_entity or not spec.target_entity:
            raise ValueError("Reference source and target entities must be non-empty.")
        if not spec.source_path or not spec.target_path:
            raise ValueError("Reference source and target paths must be non-empty.")
        if spec.scope_key not in {"company", "company_item"}:
            raise ValueError(f"Unsupported reference scope key: {spec.scope_key!r}")
        if spec.target_visibility not in {"required", "may_be_withheld", "external"}:
            raise ValueError(f"Unsupported target visibility: {spec.target_visibility!r}")
        if spec.target_visibility == "external" and not spec.notes.strip():
            raise ValueError("External reference targets require an explanatory note.")
        if not isinstance(spec.nullable, bool):
            raise ValueError("Reference nullability must be boolean.")

validate_reference_registry()
