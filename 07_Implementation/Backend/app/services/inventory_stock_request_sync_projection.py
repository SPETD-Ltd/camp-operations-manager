"""Canonical privacy-filtered projection for internal stock requests."""


def _iso(value):
    return value.isoformat() if value is not None else None


def inventory_stock_request_line_projection(line) -> dict:
    return {
        "id": str(line.id),
        "line_number": line.line_number,
        "item_id": str(line.item_id),
        "quantity_requested": format(line.quantity_requested, ".3f"),
        "quantity_approved": (
            format(line.quantity_approved, ".3f")
            if line.quantity_approved is not None else None
        ),
        "unit": line.unit,
        "container_state": line.container_state,
    }


def inventory_stock_request_projection(stock_request, lines) -> dict:
    """Project the complete ordered request while excluding free text and actors."""
    return {
        "id": str(stock_request.id),
        "company_id": str(stock_request.company_id),
        "request_code": stock_request.request_code,
        "requested_by_employee_id": str(stock_request.requested_by_employee_id),
        "project_id": str(stock_request.project_id) if stock_request.project_id else None,
        "project_location_id": (
            str(stock_request.project_location_id)
            if stock_request.project_location_id else None
        ),
        "requested_at": _iso(stock_request.requested_at),
        "needed_by": _iso(stock_request.needed_by),
        "status": stock_request.status,
        "approved_at": _iso(stock_request.approved_at),
        "created_at": _iso(stock_request.created_at),
        "updated_at": _iso(stock_request.updated_at),
        "lines": [
            inventory_stock_request_line_projection(line)
            for line in sorted(lines, key=lambda row: row.line_number)
        ],
    }
