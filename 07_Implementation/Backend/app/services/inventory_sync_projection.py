"""Canonical, deliberately narrow projections for inventory replica events."""


def inventory_stock_transaction_line_projection(line) -> dict:
    """Project one immutable physical movement line without source-document text."""
    return {
        "id": str(line.id),
        "line_number": line.line_number,
        "item_id": str(line.item_id),
        "movement_type": line.movement_type,
        "from_location_id": str(line.from_location_id) if line.from_location_id else None,
        "to_location_id": str(line.to_location_id) if line.to_location_id else None,
        "quantity": format(line.quantity, ".3f"),
        "unit": line.unit,
        "stock_condition": line.stock_condition,
        "from_container_state": line.from_container_state,
        "to_container_state": line.to_container_state,
        "tool_asset_id": str(line.tool_asset_id) if line.tool_asset_id else None,
        "stock_request_line_id": (
            str(line.stock_request_line_id) if line.stock_request_line_id else None
        ),
    }


def inventory_stock_transaction_projection(transaction, lines) -> dict:
    """Project a posted transaction header and its complete ordered line set."""
    return {
        "id": str(transaction.id),
        "company_id": str(transaction.company_id),
        "transaction_code": transaction.transaction_code,
        "transaction_type": transaction.transaction_type,
        "status": transaction.status,
        "occurred_at": transaction.occurred_at.isoformat(),
        "posted_at": transaction.posted_at.isoformat() if transaction.posted_at else None,
        "created_at": transaction.created_at.isoformat() if transaction.created_at else None,
        "updated_at": transaction.updated_at.isoformat() if transaction.updated_at else None,
        "lines": [
            inventory_stock_transaction_line_projection(line)
            for line in sorted(lines, key=lambda row: row.line_number)
        ],
    }
