"""Canonical privacy-filtered projections for individually tracked tool sync."""


def _iso(value):
    return value.isoformat() if value is not None else None


def inventory_tool_asset_projection(asset) -> dict:
    return {
        "id": str(asset.id),
        "company_id": str(asset.company_id),
        "item_id": str(asset.item_id),
        "asset_tag": asset.asset_tag,
        "serial_number": asset.serial_number,
        "current_location_id": str(asset.current_location_id) if asset.current_location_id else None,
        "stock_condition": asset.stock_condition,
        "status": asset.status,
        "current_custodian_employee_id": str(asset.current_custodian_employee_id) if asset.current_custodian_employee_id else None,
        "current_project_id": str(asset.current_project_id) if asset.current_project_id else None,
        "registered_at": _iso(asset.registered_at),
        "created_at": _iso(asset.created_at),
        "updated_at": _iso(asset.updated_at),
    }


def inventory_tool_event_projection(event) -> dict:
    return {
        "id": str(event.id),
        "company_id": str(event.company_id),
        "tool_asset_id": str(event.tool_asset_id),
        "event_type": event.event_type,
        "occurred_at": _iso(event.occurred_at),
        "from_location_id": str(event.from_location_id) if event.from_location_id else None,
        "to_location_id": str(event.to_location_id) if event.to_location_id else None,
        "from_employee_id": str(event.from_employee_id) if event.from_employee_id else None,
        "to_employee_id": str(event.to_employee_id) if event.to_employee_id else None,
        "project_id": str(event.project_id) if event.project_id else None,
        "stock_transaction_line_id": str(event.stock_transaction_line_id) if event.stock_transaction_line_id else None,
        "custody_handover_line_id": str(event.custody_handover_line_id) if event.custody_handover_line_id else None,
        "missing_investigation_id": str(event.missing_investigation_id) if event.missing_investigation_id else None,
        "created_at": _iso(event.created_at),
    }


def inventory_tool_custody_handover_line_projection(line) -> dict:
    return {
        "id": str(line.id),
        "tool_asset_id": str(line.tool_asset_id),
        "asset_tag": line.asset_tag,
        "from_employee_id": str(line.from_employee_id),
        "to_employee_id": str(line.to_employee_id),
    }


def inventory_tool_custody_handover_projection(handover, lines) -> dict:
    return {
        "id": str(handover.id),
        "company_id": str(handover.company_id),
        "handover_code": handover.handover_code,
        "project_id": str(handover.project_id),
        "outgoing_employee_id": str(handover.outgoing_employee_id),
        "incoming_employee_id": str(handover.incoming_employee_id),
        "status": handover.status,
        "acknowledged_at": _iso(handover.acknowledged_at),
        "cancelled_at": _iso(handover.cancelled_at),
        "created_at": _iso(handover.created_at),
        "updated_at": _iso(handover.updated_at),
        "lines": [
            inventory_tool_custody_handover_line_projection(line)
            for line in sorted(lines, key=lambda row: row.asset_tag)
        ],
    }


def inventory_tool_missing_investigation_projection(investigation) -> dict:
    return {
        "id": str(investigation.id),
        "company_id": str(investigation.company_id),
        "investigation_code": investigation.investigation_code,
        "tool_asset_id": str(investigation.tool_asset_id),
        "project_id": str(investigation.project_id),
        "last_issue_transaction_line_id": str(investigation.last_issue_transaction_line_id),
        "last_known_custodian_employee_id": str(investigation.last_known_custodian_employee_id),
        "reported_at": _iso(investigation.reported_at),
        "status": investigation.status,
        "resolved_at": _iso(investigation.resolved_at),
        "found_by_employee_id": str(investigation.found_by_employee_id) if investigation.found_by_employee_id else None,
        "created_at": _iso(investigation.created_at),
        "updated_at": _iso(investigation.updated_at),
    }
