"""Canonical, privacy-filtered projections for stock transfer source documents."""


def _iso(value):
    return value.isoformat() if value is not None else None


def inventory_stock_transfer_line_projection(line) -> dict:
    return {
        "id": str(line.id),
        "line_number": line.line_number,
        "item_id": str(line.item_id),
        "quantity_dispatched": format(line.quantity_dispatched, ".3f"),
        "unit": line.unit,
        "stock_condition": line.stock_condition,
        "container_state": line.container_state,
    }


def inventory_stock_transfer_projection(transfer, lines) -> dict:
    """Project both physical endpoints and the complete ordered dispatch plan."""
    return {
        "id": str(transfer.id),
        "company_id": str(transfer.company_id),
        "transfer_code": transfer.transfer_code,
        "source_location_id": str(transfer.source_location_id),
        "destination_location_id": str(transfer.destination_location_id),
        "status": transfer.status,
        "requested_at": _iso(transfer.requested_at),
        "dispatched_at": _iso(transfer.dispatched_at),
        "dispatched_by_employee_id": (
            str(transfer.dispatched_by_employee_id)
            if transfer.dispatched_by_employee_id else None
        ),
        "dispatch_transaction_id": (
            str(transfer.dispatch_transaction_id)
            if transfer.dispatch_transaction_id else None
        ),
        "created_at": _iso(transfer.created_at),
        "updated_at": _iso(transfer.updated_at),
        "lines": [
            inventory_stock_transfer_line_projection(line)
            for line in sorted(lines, key=lambda row: row.line_number)
        ],
    }


def inventory_stock_transfer_receipt_line_projection(line) -> dict:
    return {
        "id": str(line.id),
        "transfer_line_id": str(line.transfer_line_id),
        "item_id": str(line.item_id),
        "quantity_received": format(line.quantity_received, ".3f"),
        "stock_condition": line.stock_condition,
        "container_state": line.container_state,
    }


def inventory_stock_transfer_receipt_projection(receipt, lines) -> dict:
    """Project one posted arrival event with its complete received quantities."""
    return {
        "id": str(receipt.id),
        "company_id": str(receipt.company_id),
        "transfer_id": str(receipt.transfer_id),
        "receipt_code": receipt.receipt_code,
        "received_at": _iso(receipt.received_at),
        "received_by_employee_id": str(receipt.received_by_employee_id),
        "stock_transaction_id": str(receipt.stock_transaction_id),
        "status": receipt.status,
        "posted_at": _iso(receipt.posted_at),
        "created_at": _iso(receipt.created_at),
        "updated_at": _iso(receipt.updated_at),
        "lines": [
            inventory_stock_transfer_receipt_line_projection(line)
            for line in sorted(lines, key=lambda row: row.transfer_line_id)
        ],
    }


def inventory_stock_transfer_discrepancy_line_projection(line) -> dict:
    return {
        "id": str(line.id),
        "line_number": line.line_number,
        "transfer_line_id": str(line.transfer_line_id),
        "item_id": str(line.item_id),
        "quantity_lost": format(line.quantity_lost, ".3f"),
    }


def inventory_stock_transfer_discrepancy_projection(discrepancy, lines) -> dict:
    """Project reviewed loss evidence without free-text explanations or user actors."""
    return {
        "id": str(discrepancy.id),
        "company_id": str(discrepancy.company_id),
        "transfer_id": str(discrepancy.transfer_id),
        "discrepancy_code": discrepancy.discrepancy_code,
        "reported_at": _iso(discrepancy.reported_at),
        "reported_by_employee_id": str(discrepancy.reported_by_employee_id),
        "reason_code": discrepancy.reason_code,
        "status": discrepancy.status,
        "reviewed_at": _iso(discrepancy.reviewed_at),
        "posted_at": _iso(discrepancy.posted_at),
        "cancelled_at": _iso(discrepancy.cancelled_at),
        "created_at": _iso(discrepancy.created_at),
        "updated_at": _iso(discrepancy.updated_at),
        "lines": [
            inventory_stock_transfer_discrepancy_line_projection(line)
            for line in sorted(lines, key=lambda row: row.line_number)
        ],
    }
