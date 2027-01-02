"""Fail-closed policy registry for synchronisation entity types.

A registry entry is required before an entity can enter the outbox. Inbound
ledger acceptance is separately controlled by each policy's inbound_enabled
flag. Android delivery remains disabled until snapshot and delta delivery,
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
    inbound_enabled: bool = False


SYNC_ENTITY_POLICIES = {
    "inventory_location": SyncEntityPolicy(
        entity_type="inventory_location",
        delivery_permission="sync.delivery.inventory_location",
        read_permission="inventory.locations.read",
        scope_kind="inventory_location",
        create_permission="inventory.locations.manage",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "location_code", "name", "location_type", "parent_location_id",
            "site_id", "project_id", "description", "is_active",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "location_code", "name", "location_type",
            "parent_location_id", "site_id", "project_id", "description",
            "is_active", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_reorder_threshold": SyncEntityPolicy(
        entity_type="inventory_reorder_threshold",
        delivery_permission="sync.delivery.inventory_reorder_threshold",
        read_permission="inventory.alerts.read", scope_kind="inventory_reorder_threshold",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "item_id", "location_id", "minimum_quantity", "unit",
            "stock_condition", "container_state", "is_active",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "item_id", "location_id", "minimum_quantity",
            "unit", "stock_condition", "container_state", "is_active",
            "created_at", "updated_at",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_reorder_alert_acknowledgement": SyncEntityPolicy(
        entity_type="inventory_reorder_alert_acknowledgement",
        delivery_permission="sync.delivery.inventory_reorder_alert_acknowledgement",
        read_permission="inventory.alerts.read", scope_kind="inventory_reorder_alert_acknowledgement",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "alert_id", "threshold_id", "item_id", "location_id", "event_type",
            "occurred_at", "quantity_available", "minimum_quantity",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "alert_id", "threshold_id", "item_id", "location_id",
            "event_type", "occurred_at", "quantity_available", "minimum_quantity",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_goods_receipt": SyncEntityPolicy(
        entity_type="inventory_goods_receipt",
        delivery_permission="sync.delivery.inventory_goods_receipt",
        read_permission="inventory.receipts.read", scope_kind="inventory_goods_receipt",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "receipt_code", "location_id", "received_at", "received_by_employee_id",
            "supplier_name", "supplier_delivery_reference", "purchase_order_reference",
            "status", "lines",
        }),
        update_fields=frozenset({"status", "stock_transaction_id", "posted_at", "updated_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "receipt_code", "location_id", "received_at",
            "received_by_employee_id", "supplier_name", "supplier_delivery_reference",
            "purchase_order_reference", "status", "stock_transaction_id", "posted_at",
            "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_count": SyncEntityPolicy(
        entity_type="inventory_stock_count",
        delivery_permission="sync.delivery.inventory_stock_count",
        read_permission="inventory.counts.read", scope_kind="inventory_stock_count",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "count_code", "location_id", "counted_at", "counted_by_employee_id",
            "status", "lines",
        }),
        update_fields=frozenset({
            "lines", "status", "reviewed_at", "posted_transaction_id", "posted_at", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "count_code", "location_id", "counted_at",
            "counted_by_employee_id", "status", "reviewed_at", "posted_transaction_id",
            "posted_at", "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_adjustment": SyncEntityPolicy(
        entity_type="inventory_stock_adjustment",
        delivery_permission="sync.delivery.inventory_stock_adjustment",
        read_permission="inventory.adjustments.read", scope_kind="inventory_stock_adjustment",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "adjustment_code", "location_id", "adjusted_at", "requested_by_employee_id",
            "reason_code", "status", "lines",
        }),
        update_fields=frozenset({
            "status", "reviewed_at", "posted_transaction_id", "posted_at", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "adjustment_code", "location_id", "adjusted_at",
            "requested_by_employee_id", "reason_code", "status", "reviewed_at",
            "posted_transaction_id", "posted_at", "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_container_reclassification": SyncEntityPolicy(
        entity_type="inventory_container_reclassification",
        delivery_permission="sync.delivery.inventory_container_reclassification",
        read_permission="inventory.containers.read", scope_kind="inventory_container_reclassification",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({"reclassification_code", "location_id", "reclassified_at", "status", "lines"}),
        update_fields=frozenset({
            "status", "reviewed_at", "posted_transaction_id", "posted_at", "cancelled_at", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "reclassification_code", "location_id", "reclassified_at",
            "status", "reviewed_at", "posted_transaction_id", "posted_at", "cancelled_at",
            "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_request": SyncEntityPolicy(
        entity_type="inventory_stock_request",
        delivery_permission="sync.delivery.inventory_stock_request",
        read_permission="inventory.requests.read",
        scope_kind="inventory_stock_request",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "request_code", "requested_by_employee_id", "project_id",
            "project_location_id", "requested_at", "needed_by", "lines",
        }),
        update_fields=frozenset({"status", "approved_at", "lines"}),
        delivery_fields=frozenset({
            "id", "company_id", "request_code", "requested_by_employee_id",
            "project_id", "project_location_id", "requested_at", "needed_by",
            "status", "approved_at", "created_at", "updated_at", "lines",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_stock_issue": SyncEntityPolicy(
        entity_type="inventory_stock_issue",
        delivery_permission="sync.delivery.inventory_stock_issue",
        read_permission="inventory.issues.read",
        scope_kind="inventory_stock_issue",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "issue_code", "request_id", "location_id", "issued_at",
            "issued_to_employee_id", "stock_transaction_id", "status",
        }),
        update_fields=frozenset({"status", "acknowledged_at", "updated_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "issue_code", "request_id", "location_id",
            "issued_at", "issued_to_employee_id", "stock_transaction_id",
            "status", "acknowledged_at", "created_at", "updated_at",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_return": SyncEntityPolicy(
        entity_type="inventory_stock_return",
        delivery_permission="sync.delivery.inventory_stock_return",
        read_permission="inventory.returns.read",
        scope_kind="inventory_stock_return",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "return_code", "original_issue_id", "location_id",
            "returned_by_employee_id", "received_by_employee_id", "returned_at",
            "stock_transaction_id", "status", "lines",
        }),
        update_fields=frozenset({"status", "posted_at", "acknowledged_at", "updated_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "return_code", "original_issue_id", "location_id",
            "returned_by_employee_id", "received_by_employee_id", "returned_at",
            "stock_transaction_id", "status", "posted_at", "acknowledged_at",
            "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_transfer": SyncEntityPolicy(
        entity_type="inventory_stock_transfer",
        delivery_permission="sync.delivery.inventory_stock_transfer",
        read_permission="inventory.transfers.read",
        scope_kind="inventory_stock_transfer",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "transfer_code", "source_location_id", "destination_location_id",
            "requested_at", "status", "lines",
        }),
        update_fields=frozenset({
            "status", "dispatched_at", "dispatched_by_employee_id",
            "dispatch_transaction_id", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "transfer_code", "source_location_id",
            "destination_location_id", "status", "requested_at", "dispatched_at",
            "dispatched_by_employee_id", "dispatch_transaction_id",
            "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_transfer_receipt": SyncEntityPolicy(
        entity_type="inventory_stock_transfer_receipt",
        delivery_permission="sync.delivery.inventory_stock_transfer_receipt",
        read_permission="inventory.transfers.read",
        scope_kind="inventory_stock_transfer_receipt",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "transfer_id", "receipt_code", "received_at", "received_by_employee_id",
            "stock_transaction_id", "status", "posted_at", "lines",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "transfer_id", "receipt_code", "received_at",
            "received_by_employee_id", "stock_transaction_id", "status",
            "posted_at", "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_transfer_discrepancy": SyncEntityPolicy(
        entity_type="inventory_stock_transfer_discrepancy",
        delivery_permission="sync.delivery.inventory_stock_transfer_discrepancy",
        read_permission="inventory.transfers.read",
        scope_kind="inventory_stock_transfer_discrepancy",
        create_permission=None, update_permission=None, delete_permission=None,
        create_fields=frozenset({
            "transfer_id", "discrepancy_code", "reported_at",
            "reported_by_employee_id", "reason_code", "status", "lines",
        }),
        update_fields=frozenset({
            "status", "reviewed_at", "posted_at", "cancelled_at", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "transfer_id", "discrepancy_code", "reported_at",
            "reported_by_employee_id", "reason_code", "status", "reviewed_at",
            "posted_at", "cancelled_at", "created_at", "updated_at", "lines",
        }),
        android_enabled=False, inbound_enabled=False,
    ),
    "inventory_stock_reservation": SyncEntityPolicy(
        entity_type="inventory_stock_reservation",
        delivery_permission="sync.delivery.inventory_stock_reservation",
        read_permission="inventory.reservations.read",
        scope_kind="inventory_stock_reservation",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "reservation_code", "request_line_id", "item_id", "location_id",
            "project_id", "quantity_reserved", "unit", "stock_condition",
            "container_state", "status", "reserved_at",
        }),
        update_fields=frozenset({"status", "released_at", "updated_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "reservation_code", "request_line_id",
            "item_id", "location_id", "project_id", "quantity_reserved",
            "unit", "stock_condition", "container_state", "status",
            "reserved_at", "released_at", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_stock_transaction": SyncEntityPolicy(
        entity_type="inventory_stock_transaction",
        delivery_permission="sync.delivery.inventory_stock_transaction",
        read_permission="inventory.stock.read",
        scope_kind="inventory_stock_transaction",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "transaction_code", "transaction_type", "status", "occurred_at",
            "posted_at", "lines",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "transaction_code", "transaction_type",
            "status", "occurred_at", "posted_at", "created_at", "updated_at",
            "lines",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_tool_asset": SyncEntityPolicy(
        entity_type="inventory_tool_asset",
        delivery_permission="sync.delivery.inventory_tool_asset",
        read_permission="inventory.tools.read",
        scope_kind="inventory_tool_asset",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "item_id", "asset_tag", "serial_number", "current_location_id",
            "stock_condition", "status", "current_custodian_employee_id",
            "current_project_id", "registered_at",
        }),
        update_fields=frozenset({
            "current_location_id", "stock_condition", "status",
            "current_custodian_employee_id", "current_project_id", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "item_id", "asset_tag", "serial_number",
            "current_location_id", "stock_condition", "status",
            "current_custodian_employee_id", "current_project_id",
            "registered_at", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_tool_event": SyncEntityPolicy(
        entity_type="inventory_tool_event",
        delivery_permission="sync.delivery.inventory_tool_event",
        read_permission="inventory.tools.read",
        scope_kind="inventory_tool_event",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "tool_asset_id", "event_type", "occurred_at", "from_location_id",
            "to_location_id", "from_employee_id", "to_employee_id", "project_id",
            "stock_transaction_line_id", "custody_handover_line_id",
            "missing_investigation_id", "created_at",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "tool_asset_id", "event_type", "occurred_at",
            "from_location_id", "to_location_id", "from_employee_id",
            "to_employee_id", "project_id", "stock_transaction_line_id",
            "custody_handover_line_id", "missing_investigation_id", "created_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_tool_custody_handover": SyncEntityPolicy(
        entity_type="inventory_tool_custody_handover",
        delivery_permission="sync.delivery.inventory_tool_custody_handover",
        read_permission="inventory.tools.read",
        scope_kind="inventory_tool_custody_handover",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "handover_code", "project_id", "outgoing_employee_id",
            "incoming_employee_id", "status", "acknowledged_at",
            "cancelled_at", "lines",
        }),
        update_fields=frozenset({
            "status", "acknowledged_at", "cancelled_at", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "handover_code", "project_id",
            "outgoing_employee_id", "incoming_employee_id", "status",
            "acknowledged_at", "cancelled_at", "created_at", "updated_at",
            "lines",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_tool_missing_investigation": SyncEntityPolicy(
        entity_type="inventory_tool_missing_investigation",
        delivery_permission="sync.delivery.inventory_tool_missing_investigation",
        read_permission="inventory.tools.read",
        scope_kind="inventory_tool_missing_investigation",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "investigation_code", "tool_asset_id", "project_id",
            "last_issue_transaction_line_id", "last_known_custodian_employee_id",
            "reported_at", "status", "resolved_at", "found_by_employee_id",
        }),
        update_fields=frozenset({
            "status", "resolved_at", "found_by_employee_id", "updated_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "investigation_code", "tool_asset_id",
            "project_id", "last_issue_transaction_line_id",
            "last_known_custodian_employee_id", "reported_at", "status",
            "resolved_at", "found_by_employee_id", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "inventory_item": SyncEntityPolicy(
        entity_type="inventory_item",
        delivery_permission="sync.delivery.inventory_item",
        read_permission="inventory.items.read",
        scope_kind="inventory_item",
        create_permission="inventory.items.manage",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "item_code", "name", "description", "category", "manufacturer",
            "manufacturer_part_number", "barcode", "stock_method", "base_unit",
            "package_description", "container_capacity_litres",
            "minimum_stock_threshold", "is_active",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "item_code", "name", "description", "category",
            "manufacturer", "manufacturer_part_number", "barcode", "stock_method",
            "base_unit", "package_description", "container_capacity_litres",
            "minimum_stock_threshold", "is_active", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "site": SyncEntityPolicy(
        entity_type="site",
        delivery_permission="sync.delivery.site",
        read_permission="sites.read",
        scope_kind="site",
        create_permission="sites.manage",
        update_permission="sites.manage",
        delete_permission=None,
        create_fields=frozenset({"code", "name", "description"}),
        update_fields=frozenset({"code", "name", "description", "is_active"}),
        delivery_fields=frozenset({
            "id", "company_id", "code", "name", "description", "is_active",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "department": SyncEntityPolicy(
        entity_type="department",
        delivery_permission="sync.delivery.department",
        read_permission="departments.read",
        scope_kind="department",
        create_permission="departments.manage",
        update_permission="departments.manage",
        delete_permission=None,
        create_fields=frozenset({"code", "name", "description"}),
        update_fields=frozenset({"code", "name", "description", "is_active"}),
        delivery_fields=frozenset({
            "id", "company_id", "code", "name", "description", "is_active",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "position": SyncEntityPolicy(
        entity_type="position",
        delivery_permission="sync.delivery.position",
        read_permission="positions.read",
        scope_kind="position",
        create_permission="positions.manage",
        update_permission="positions.manage",
        delete_permission=None,
        create_fields=frozenset({
            "code", "name", "description", "rain_day_eligible",
        }),
        update_fields=frozenset({
            "code", "name", "description", "rain_day_eligible", "is_active",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "code", "name", "description",
            "rain_day_eligible", "is_active",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "reference_category": SyncEntityPolicy(
        entity_type="reference_category",
        delivery_permission="sync.delivery.reference_category",
        read_permission="reference_data.read",
        scope_kind="reference_category",
        create_permission="reference_data.manage",
        update_permission="reference_data.manage",
        delete_permission=None,
        create_fields=frozenset({
            "code", "name", "description", "owner_module",
            "allow_custom_values", "is_hierarchical",
        }),
        update_fields=frozenset({"is_active"}),
        delivery_fields=frozenset({
            "id", "company_id", "code", "name", "description",
            "owner_module", "allow_custom_values", "is_hierarchical",
            "is_active",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "reference_item": SyncEntityPolicy(
        entity_type="reference_item",
        delivery_permission="sync.delivery.reference_item",
        read_permission="reference_data.read",
        scope_kind="reference_item",
        create_permission="reference_data.manage",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({"category_id", "code"}),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "category_id", "code",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "reference_item_version": SyncEntityPolicy(
        entity_type="reference_item_version",
        delivery_permission="sync.delivery.reference_item_version",
        read_permission="reference_data.read",
        scope_kind="reference_item_version",
        create_permission="reference_data.manage",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "category_id", "item_id", "version_number", "display_name",
            "description", "parent_item_id", "effective_from", "is_active",
            "change_reason",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "category_id", "item_id", "version_number",
            "display_name", "description", "parent_item_id", "effective_from",
            "is_active", "change_reason",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "project_site_assignment": SyncEntityPolicy(
        entity_type="project_site_assignment",
        delivery_permission="sync.delivery.project_site_assignment",
        read_permission="projects.read",
        scope_kind="project_site_assignment",
        create_permission="projects.manage",
        update_permission="projects.manage",
        delete_permission=None,
        create_fields=frozenset({
            "project_id", "site_id", "relationship_type", "start_date", "end_date",
        }),
        update_fields=frozenset({"end_date"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "site_id", "relationship_type",
            "start_date", "end_date",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "project_department_assignment": SyncEntityPolicy(
        entity_type="project_department_assignment",
        delivery_permission="sync.delivery.project_department_assignment",
        read_permission="projects.read",
        scope_kind="project_department_assignment",
        create_permission="projects.manage",
        update_permission="projects.manage",
        delete_permission=None,
        create_fields=frozenset({
            "project_id", "department_id", "relationship_type", "start_date",
            "end_date",
        }),
        update_fields=frozenset({"end_date"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "department_id",
            "relationship_type", "start_date", "end_date",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "project_team_appointment": SyncEntityPolicy(
        entity_type="project_team_appointment",
        delivery_permission="sync.delivery.project_team_appointment",
        read_permission="project_teams.read",
        scope_kind="project_team_appointment",
        create_permission="project_teams.manage",
        update_permission="project_teams.manage",
        delete_permission=None,
        create_fields=frozenset({
            "project_id", "employee_id", "responsibility", "start_date",
            "end_date", "scope_of_responsibility",
        }),
        update_fields=frozenset({"end_date"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "employee_id", "responsibility",
            "start_date", "end_date", "scope_of_responsibility",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "employment_assignment": SyncEntityPolicy(
        entity_type="employment_assignment",
        delivery_permission="sync.delivery.employment_assignment",
        read_permission="assignments.read",
        scope_kind="employment_assignment",
        create_permission="assignments.manage",
        update_permission="assignments.manage",
        delete_permission=None,
        create_fields=frozenset({
            "employee_id", "site_id", "department_id", "project_id",
            "position_id", "start_date", "end_date",
        }),
        update_fields=frozenset({
            "site_id", "department_id", "project_id", "position_id",
            "start_date", "end_date",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "employee_id", "site_id", "department_id",
            "project_id", "position_id", "start_date", "end_date",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "employment_period": SyncEntityPolicy(
        entity_type="employment_period",
        delivery_permission="sync.delivery.employment_period",
        read_permission="employment.history.read",
        scope_kind="employment_history",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({"employee_id", "start_date", "status"}),
        update_fields=frozenset({"end_date", "status", "status_changed_at", "updated_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "employee_id", "start_date", "end_date",
            "status", "status_changed_at", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "employment_status_event": SyncEntityPolicy(
        entity_type="employment_status_event",
        delivery_permission="sync.delivery.employment_status_event",
        read_permission="employment.history.read",
        scope_kind="employment_history",
        create_permission=None,
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "employee_id", "employment_period_id", "event_type",
            "from_status", "to_status", "effective_date",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "employee_id", "employment_period_id",
            "event_type", "from_status", "to_status", "effective_date",
            "created_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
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
        inbound_enabled=True,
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
        inbound_enabled=True,
    ),
    "task": SyncEntityPolicy(
        entity_type="task",
        delivery_permission="sync.delivery.task",
        read_permission="tasks.read",
        scope_kind="task",
        create_permission="tasks.propose",
        update_permission="tasks.propose",
        delete_permission=None,
        create_fields=frozenset({
            "title", "description", "expected_outcome", "category_code",
            "priority", "planned_start_date", "target_completion_date",
            "expected_duration_hours", "completion_criteria",
            "approval_required", "acknowledgement_required",
            "verification_required", "task_code", "project_id", "status",
            "responsible_employee_id", "plan_revision_id", "stage_id",
            "activity_id", "project_location_id",
        }),
        update_fields=frozenset({
            "title", "description", "expected_outcome", "category_code",
            "priority", "planned_start_date", "target_completion_date",
            "expected_duration_hours", "completion_criteria",
            "acknowledgement_required", "verification_required", "status",
            "responsible_employee_id", "plan_revision_id", "stage_id",
            "activity_id", "project_location_id", "acknowledged_at",
            "actual_start_at", "blocked_at", "suspended_at", "cancelled_at",
            "completed_at", "verified_at",
        }),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "task_code", "title",
            "description", "expected_outcome", "category_code", "priority",
            "completion_criteria", "planned_start_date", "target_completion_date",
            "expected_duration_hours", "approval_required",
            "acknowledgement_required", "verification_required", "status",
            "acknowledged_at", "actual_start_at", "blocked_at", "suspended_at",
            "cancelled_at", "completed_at", "verified_at",
            "responsible_employee_id", "responsible_employee_visibility",
            "plan_revision_id", "plan_revision_visibility", "stage_id",
            "stage_visibility", "activity_id", "activity_visibility",
            "project_location_id", "project_location_visibility",
            "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "task_status_history": SyncEntityPolicy(
        entity_type="task_status_history",
        delivery_permission="sync.delivery.task_status_history",
        read_permission="tasks.read",
        scope_kind="task_status_history",
        create_permission="tasks.manage",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({
            "project_id", "task_id", "previous_status", "new_status", "changed_at",
        }),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "task_id", "previous_status",
            "new_status", "changed_at", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "task_workforce_requirement": SyncEntityPolicy(
        entity_type="task_workforce_requirement",
        delivery_permission="sync.delivery.task_workforce_requirement",
        read_permission="tasks.read",
        scope_kind="task_workforce_requirement",
        create_permission="tasks.manage",
        update_permission="tasks.manage",
        delete_permission=None,
        create_fields=frozenset({"project_id", "task_id", "requirement_code", "version_number"}),
        update_fields=frozenset({"is_current", "superseded_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "task_id", "requirement_code",
            "version_number", "required_headcount", "required_position_id",
            "position_visibility", "competency_definition_id",
            "competency_visibility", "required_competency_level",
            "authorisation_definition_id", "authorisation_visibility",
            "required_authorisation_level", "minimum_experience_months",
            "supervision_required", "required_start_date", "required_end_date",
            "estimated_hours_per_person", "is_current", "superseded_at",
            "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "task_assignment_history": SyncEntityPolicy(
        entity_type="task_assignment_history",
        delivery_permission="sync.delivery.task_assignment_history",
        read_permission="tasks.read",
        scope_kind="task_assignment_history",
        create_permission="tasks.assign",
        update_permission=None,
        delete_permission=None,
        create_fields=frozenset({"project_id", "task_id", "assigned_at"}),
        update_fields=frozenset(),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "task_id",
            "previous_employee_id", "previous_employee_visibility",
            "new_employee_id", "new_employee_visibility", "assigned_at",
            "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "task_contributor": SyncEntityPolicy(
        entity_type="task_contributor",
        delivery_permission="sync.delivery.task_contributor",
        read_permission="tasks.read",
        scope_kind="task_contributor",
        create_permission="tasks.assign",
        update_permission="tasks.assign",
        delete_permission=None,
        create_fields=frozenset({"project_id", "task_id", "added_at"}),
        update_fields=frozenset({"ended_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "task_id", "employee_id",
            "employee_visibility", "added_at", "ended_at", "created_at",
            "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
    ),
    "task_dependency": SyncEntityPolicy(
        entity_type="task_dependency",
        delivery_permission="sync.delivery.task_dependency",
        read_permission="tasks.read",
        scope_kind="task_dependency",
        create_permission="tasks.manage",
        update_permission="tasks.manage",
        delete_permission=None,
        create_fields=frozenset({
            "project_id", "prerequisite_task_id", "dependent_task_id",
            "relationship_type", "lag_days", "is_active", "created_at",
        }),
        update_fields=frozenset({"is_active", "ended_at"}),
        delivery_fields=frozenset({
            "id", "company_id", "project_id", "prerequisite_task_id",
            "dependent_task_id", "relationship_type", "lag_days", "is_active",
            "ended_at", "created_at", "updated_at",
        }),
        android_enabled=False,
        inbound_enabled=False,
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


OUTBOX_NESTED_FIELD_ALLOWLISTS = {
    "inventory_goods_receipt": {
        "lines": frozenset({
            "id", "line_number", "item_id", "quantity_expected", "quantity_received",
            "quantity_accepted", "quantity_rejected", "unit", "stock_condition", "container_state",
        }),
    },
    "inventory_stock_count": {
        "lines": frozenset({
            "id", "line_number", "item_id", "system_quantity", "counted_quantity",
            "unit", "stock_condition", "container_state",
        }),
    },
    "inventory_stock_adjustment": {
        "lines": frozenset({
            "id", "line_number", "item_id", "direction", "quantity", "unit",
            "stock_condition", "container_state",
        }),
    },
    "inventory_container_reclassification": {
        "lines": frozenset({
            "id", "line_number", "item_id", "quantity", "unit",
            "from_container_state", "to_container_state",
        }),
    },
    "inventory_stock_request": {
        "lines": frozenset({
            "id", "line_number", "item_id", "quantity_requested",
            "quantity_approved", "unit", "container_state",
        }),
    },
    "inventory_stock_return": {
        "lines": frozenset({
            "id", "original_issue_transaction_line_id", "item_id",
            "quantity_returned", "unit", "return_condition",
            "stock_condition", "container_state",
        }),
    },
    "inventory_stock_transfer": {
        "lines": frozenset({
            "id", "line_number", "item_id", "quantity_dispatched", "unit",
            "stock_condition", "container_state",
        }),
    },
    "inventory_stock_transfer_receipt": {
        "lines": frozenset({
            "id", "transfer_line_id", "item_id", "quantity_received",
            "stock_condition", "container_state",
        }),
    },
    "inventory_stock_transfer_discrepancy": {
        "lines": frozenset({
            "id", "line_number", "transfer_line_id", "item_id", "quantity_lost",
        }),
    },
    "inventory_tool_custody_handover": {
        "lines": frozenset({
            "id", "tool_asset_id", "asset_tag", "from_employee_id", "to_employee_id",
        }),
    },
    "inventory_stock_transaction": {
        "lines": frozenset({
            "id", "line_number", "item_id", "movement_type",
            "from_location_id", "to_location_id", "quantity", "unit",
            "stock_condition", "from_container_state", "to_container_state",
            "tool_asset_id", "goods_receipt_line_id", "stock_count_line_id",
            "stock_adjustment_line_id", "container_reclassification_line_id",
            "reservation_id", "return_line_id", "stock_request_line_id",
            "transfer_line_id", "transfer_receipt_line_id",
        }),
    },
}


def validate_sync_payload(
    entity_type: str,
    operation_type: str,
    payload: dict,
    *,
    purpose: str = "inbound",
) -> dict:
    policy = get_sync_entity_policy(entity_type)
    if purpose not in {"inbound", "outbox"}:
        raise ValueError("Unsupported sync payload validation purpose.")
    if purpose == "inbound" and not policy.inbound_enabled:
        raise ValueError(f"Inbound changes are disabled for sync entity '{policy.entity_type}'.")
    if not isinstance(payload, dict):
        raise ValueError("Synchronisation payload must be a JSON object.")
    if operation_type not in {"create", "update", "delete"}:
        raise ValueError("Unsupported synchronisation operation type.")
    if any(not isinstance(key, str) for key in payload):
        raise ValueError("Synchronisation payload field names must be strings.")
    if _contains_null_character(payload):
        raise ValueError("Synchronisation payload cannot contain null characters.")
    if purpose == "inbound":
        # Inbound writes require an explicit user-delegable domain permission.
        get_sync_write_permission(entity_type, operation_type)
    elif operation_type == "create" and not policy.create_fields:
        raise ValueError(
            f"Operation '{operation_type}' is not supported for sync entity '{policy.entity_type}'."
        )
    elif operation_type == "update" and not policy.update_fields:
        raise ValueError(
            f"Operation '{operation_type}' is not supported for sync entity '{policy.entity_type}'."
        )
    elif operation_type == "delete" and policy.delete_permission is None:
        raise ValueError(
            f"Operation '{operation_type}' is not supported for sync entity '{policy.entity_type}'."
        )
    if operation_type == "create":
        allowed_fields = (
            policy.delivery_fields if purpose == "outbox" else policy.create_fields
        )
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

    nested_allowlists = (
        OUTBOX_NESTED_FIELD_ALLOWLISTS.get(policy.entity_type, {})
        if purpose == "outbox" and operation_type in {"create", "update"} else {}
    )
    for field, allowed_line_fields in nested_allowlists.items():
        if field not in payload:
            if operation_type == "create":
                raise ValueError(
                    f"Outbox aggregate '{policy.entity_type}' must include '{field}'."
                )
            continue
        rows = payload[field]
        if not isinstance(rows, list) or not rows:
            raise ValueError(
                f"Outbox aggregate field '{field}' must be a non-empty list."
            )
        for row in rows:
            if not isinstance(row, dict) or set(row) != allowed_line_fields:
                raise ValueError(
                    f"Outbox aggregate field '{field}' contains a line outside its exact allowlist."
                )
            if any(isinstance(value, (dict, list)) for value in row.values()):
                raise ValueError(
                    f"Outbox aggregate field '{field}' cannot contain nested line values."
                )

    if any(
        isinstance(value, (dict, list))
        for field, value in payload.items()
        if field not in nested_allowlists
    ):
        raise ValueError(
            f"Nested payload fields are not approved for sync entity '{policy.entity_type}'."
        )
    return payload
