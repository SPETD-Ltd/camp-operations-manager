"""Privacy-filtered projections for inventory source documents."""


def inventory_stock_issue_projection(issue) -> dict:
    """Project issue identity and receipt state, excluding notes and user actors."""
    return {
        "id": str(issue.id),
        "company_id": str(issue.company_id),
        "issue_code": issue.issue_code,
        "request_id": str(issue.request_id),
        "location_id": str(issue.location_id),
        "issued_at": issue.issued_at.isoformat(),
        "issued_to_employee_id": str(issue.issued_to_employee_id),
        "stock_transaction_id": str(issue.stock_transaction_id),
        "status": issue.status,
        "acknowledged_at": issue.acknowledged_at.isoformat() if issue.acknowledged_at else None,
        "created_at": issue.created_at.isoformat() if issue.created_at else None,
        "updated_at": issue.updated_at.isoformat() if issue.updated_at else None,
    }


def inventory_stock_return_line_projection(line) -> dict:
    """Project one returned line without free-text condition notes."""
    return {
        "id": str(line.id),
        "original_issue_transaction_line_id": str(line.original_issue_transaction_line_id),
        "item_id": str(line.item_id),
        "quantity_returned": format(line.quantity_returned, ".3f"),
        "unit": line.unit,
        "return_condition": line.return_condition,
        "stock_condition": line.stock_condition,
        "container_state": line.container_state,
    }


def inventory_stock_return_projection(stock_return, lines) -> dict:
    """Project a return header and its complete ordered disposition lines."""
    return {
        "id": str(stock_return.id),
        "company_id": str(stock_return.company_id),
        "return_code": stock_return.return_code,
        "original_issue_id": str(stock_return.original_issue_id),
        "location_id": str(stock_return.location_id),
        "returned_by_employee_id": str(stock_return.returned_by_employee_id),
        "received_by_employee_id": str(stock_return.received_by_employee_id),
        "returned_at": stock_return.returned_at.isoformat(),
        "stock_transaction_id": str(stock_return.stock_transaction_id),
        "status": stock_return.status,
        "posted_at": stock_return.posted_at.isoformat() if stock_return.posted_at else None,
        "acknowledged_at": stock_return.acknowledged_at.isoformat() if stock_return.acknowledged_at else None,
        "created_at": stock_return.created_at.isoformat() if stock_return.created_at else None,
        "updated_at": stock_return.updated_at.isoformat() if stock_return.updated_at else None,
        "lines": [
            inventory_stock_return_line_projection(line)
            for line in sorted(lines, key=lambda row: (row.original_issue_transaction_line_id, row.id))
        ],
    }
