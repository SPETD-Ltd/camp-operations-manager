"""Privacy-filtered projections for receipts, counts and stock corrections."""


def _iso(value):
    return value.isoformat() if value is not None else None


def inventory_goods_receipt_line_projection(line) -> dict:
    return {
        "id": str(line.id), "line_number": line.line_number,
        "item_id": str(line.item_id),
        "quantity_expected": format(line.quantity_expected, ".3f") if line.quantity_expected is not None else None,
        "quantity_received": format(line.quantity_received, ".3f"),
        "quantity_accepted": format(line.quantity_accepted, ".3f"),
        "quantity_rejected": format(line.quantity_rejected, ".3f"),
        "unit": line.unit, "stock_condition": line.stock_condition,
        "container_state": line.container_state,
    }


def inventory_goods_receipt_projection(receipt, lines) -> dict:
    """Project supplier/physical receipt facts without notes or user actors."""
    return {
        "id": str(receipt.id), "company_id": str(receipt.company_id),
        "receipt_code": receipt.receipt_code, "location_id": str(receipt.location_id),
        "received_at": _iso(receipt.received_at),
        "received_by_employee_id": str(receipt.received_by_employee_id),
        "supplier_name": receipt.supplier_name,
        "supplier_delivery_reference": receipt.supplier_delivery_reference,
        "purchase_order_reference": receipt.purchase_order_reference,
        "status": receipt.status,
        "stock_transaction_id": str(receipt.stock_transaction_id) if receipt.stock_transaction_id else None,
        "posted_at": _iso(receipt.posted_at),
        "created_at": _iso(receipt.created_at), "updated_at": _iso(receipt.updated_at),
        "lines": [inventory_goods_receipt_line_projection(line) for line in sorted(lines, key=lambda row: row.line_number)],
    }


def inventory_stock_count_line_projection(line) -> dict:
    return {
        "id": str(line.id), "line_number": line.line_number,
        "item_id": str(line.item_id),
        "system_quantity": format(line.system_quantity, ".3f"),
        "counted_quantity": format(line.counted_quantity, ".3f"),
        "unit": line.unit, "stock_condition": line.stock_condition,
        "container_state": line.container_state,
    }


def inventory_stock_count_projection(count, lines) -> dict:
    """Project the captured system snapshot and physical count observations."""
    return {
        "id": str(count.id), "company_id": str(count.company_id),
        "count_code": count.count_code, "location_id": str(count.location_id),
        "counted_at": _iso(count.counted_at),
        "counted_by_employee_id": str(count.counted_by_employee_id),
        "status": count.status, "reviewed_at": _iso(count.reviewed_at),
        "posted_transaction_id": str(count.posted_transaction_id) if count.posted_transaction_id else None,
        "posted_at": _iso(count.posted_at),
        "created_at": _iso(count.created_at), "updated_at": _iso(count.updated_at),
        "lines": [inventory_stock_count_line_projection(line) for line in sorted(lines, key=lambda row: row.line_number)],
    }


def inventory_stock_adjustment_line_projection(line) -> dict:
    return {
        "id": str(line.id), "line_number": line.line_number,
        "item_id": str(line.item_id), "direction": line.direction,
        "quantity": format(line.quantity, ".3f"), "unit": line.unit,
        "stock_condition": line.stock_condition, "container_state": line.container_state,
    }


def inventory_stock_adjustment_projection(adjustment, lines) -> dict:
    """Project coded correction intent and quantities, excluding reason details."""
    return {
        "id": str(adjustment.id), "company_id": str(adjustment.company_id),
        "adjustment_code": adjustment.adjustment_code, "location_id": str(adjustment.location_id),
        "adjusted_at": _iso(adjustment.adjusted_at),
        "requested_by_employee_id": str(adjustment.requested_by_employee_id),
        "reason_code": adjustment.reason_code, "status": adjustment.status,
        "reviewed_at": _iso(adjustment.reviewed_at),
        "posted_transaction_id": str(adjustment.posted_transaction_id) if adjustment.posted_transaction_id else None,
        "posted_at": _iso(adjustment.posted_at),
        "created_at": _iso(adjustment.created_at), "updated_at": _iso(adjustment.updated_at),
        "lines": [inventory_stock_adjustment_line_projection(line) for line in sorted(lines, key=lambda row: row.line_number)],
    }


def inventory_container_reclassification_line_projection(line) -> dict:
    return {
        "id": str(line.id), "line_number": line.line_number,
        "item_id": str(line.item_id), "quantity": format(line.quantity, ".3f"),
        "unit": line.unit, "from_container_state": line.from_container_state,
        "to_container_state": line.to_container_state,
    }


def inventory_container_reclassification_projection(record, lines) -> dict:
    """Project drum full-to-empty classification without free-text reasons."""
    return {
        "id": str(record.id), "company_id": str(record.company_id),
        "reclassification_code": record.reclassification_code,
        "location_id": str(record.location_id), "reclassified_at": _iso(record.reclassified_at),
        "status": record.status, "reviewed_at": _iso(record.reviewed_at),
        "posted_transaction_id": str(record.posted_transaction_id) if record.posted_transaction_id else None,
        "posted_at": _iso(record.posted_at), "cancelled_at": _iso(record.cancelled_at),
        "created_at": _iso(record.created_at), "updated_at": _iso(record.updated_at),
        "lines": [inventory_container_reclassification_line_projection(line) for line in sorted(lines, key=lambda row: row.line_number)],
    }


def inventory_reorder_threshold_projection(threshold) -> dict:
    """Project the location/item threshold used to calculate local low-stock alerts."""
    return {
        "id": str(threshold.id), "company_id": str(threshold.company_id),
        "item_id": str(threshold.item_id), "location_id": str(threshold.location_id),
        "minimum_quantity": format(threshold.minimum_quantity, ".3f"),
        "unit": threshold.unit, "stock_condition": threshold.stock_condition,
        "container_state": threshold.container_state, "is_active": threshold.is_active,
        "created_at": _iso(threshold.created_at), "updated_at": _iso(threshold.updated_at),
    }


def inventory_reorder_alert_acknowledgement_projection(event, alert) -> dict:
    """Project only the human acknowledgement; automatic alert detection is derived locally."""
    return {
        "id": str(event.id), "company_id": str(event.company_id),
        "alert_id": str(alert.id), "threshold_id": str(alert.threshold_id),
        "item_id": str(alert.item_id), "location_id": str(alert.location_id),
        "event_type": event.event_type, "occurred_at": _iso(event.occurred_at),
        "quantity_available": format(event.quantity_available, ".3f"),
        "minimum_quantity": format(event.minimum_quantity, ".3f"),
    }
