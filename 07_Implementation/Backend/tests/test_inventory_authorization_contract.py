"""Guard the permission contract of every inventory mutation route."""

import ast
from pathlib import Path


EXPECTED_MUTATION_PERMISSIONS = {
    "create_inventory_item": {"inventory.items.manage"},
    "register_inventory_tool_asset": {"inventory.tools.register"},
    "create_inventory_tool_custody_handover": {"inventory.tools.handover"},
    "acknowledge_inventory_tool_custody_handover": {
        "inventory.tools.handover.acknowledge"
    },
    "cancel_inventory_tool_custody_handover": {"inventory.tools.handover"},
    "report_inventory_tool_missing": {"inventory.tools.missing.report"},
    "add_inventory_tool_missing_investigation_note": {
        "inventory.tools.missing.investigate"
    },
    "resolve_inventory_tool_missing_investigation": {
        "inventory.tools.missing.resolve"
    },
    "create_inventory_location": {"inventory.locations.manage"},
    "create_inventory_reorder_threshold": {"inventory.thresholds.manage"},
    "acknowledge_inventory_reorder_alert": {"inventory.alerts.acknowledge"},
    "create_inventory_goods_receipt": {"inventory.receipts.receive"},
    "post_inventory_goods_receipt": {"inventory.receipts.receive"},
    "create_inventory_stock_request": {"inventory.requests.create"},
    "submit_inventory_stock_request": {"inventory.requests.submit"},
    "decide_inventory_stock_request": {"inventory.requests.approve"},
    "create_inventory_stock_issue": {"inventory.stock.issue"},
    "acknowledge_inventory_stock_issue": {"inventory.issues.acknowledge"},
    "create_inventory_stock_reservation": {"inventory.reservations.create"},
    "release_inventory_stock_reservation": {"inventory.reservations.release"},
    "create_inventory_stock_return": {"inventory.returns.receive"},
    "post_inventory_stock_return": {"inventory.returns.receive"},
    "acknowledge_inventory_stock_return": {"inventory.returns.acknowledge"},
    "create_inventory_stock_transfer": {"inventory.transfers.create"},
    "dispatch_inventory_stock_transfer": {"inventory.transfers.dispatch"},
    "receive_inventory_stock_transfer": {"inventory.transfers.receive"},
    "create_inventory_stock_count": {"inventory.counts.create"},
    "update_inventory_stock_count_line": {"inventory.counts.create"},
    "review_inventory_stock_count": {"inventory.counts.review"},
    "post_inventory_stock_count": {"inventory.counts.post"},
    "cancel_inventory_stock_count": {
        "inventory.counts.create",
        "inventory.counts.review",
    },
    "create_inventory_stock_adjustment": {"inventory.adjustments.create"},
    "review_inventory_stock_adjustment": {"inventory.adjustments.review"},
    "post_inventory_stock_adjustment": {"inventory.adjustments.post"},
    "cancel_inventory_stock_adjustment": {
        "inventory.adjustments.create",
        "inventory.adjustments.review",
    },
    "create_inventory_container_reclassification": {
        "inventory.containers.reclassify"
    },
    "review_inventory_container_reclassification": {
        "inventory.containers.review"
    },
    "post_inventory_container_reclassification": {"inventory.containers.post"},
    "cancel_inventory_container_reclassification": {
        "inventory.containers.reclassify",
        "inventory.containers.review",
    },
    "create_inventory_stock_transfer_discrepancy": {
        "inventory.transfers.discrepancy.report"
    },
    "review_inventory_stock_transfer_discrepancy": {
        "inventory.transfers.discrepancy.review"
    },
    "close_inventory_stock_transfer_discrepancy": {
        "inventory.transfers.discrepancy.close"
    },
    "cancel_inventory_stock_transfer_discrepancy": {
        "inventory.transfers.discrepancy.report",
        "inventory.transfers.discrepancy.review",
    },
}

AUTHORIZATION_HELPERS = {
    "require_company_permission",
    "require_project_permission",
    "_require_inventory_location_permission",
    "_require_inventory_location_permission_or_404",
    "_require_inventory_request_permission",
}


def _router_mutation_functions(tree):
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if (
                isinstance(decorator, ast.Call)
                and isinstance(decorator.func, ast.Attribute)
                and isinstance(decorator.func.value, ast.Name)
                and decorator.func.value.id == "router"
                and decorator.func.attr in {"post", "put", "patch", "delete"}
            ):
                yield node
                break


def _permission_values(node, variable_name=None):
    if variable_name is None:
        return {
            child.value
            for child in ast.walk(node)
            if isinstance(child, ast.Constant)
            and isinstance(child.value, str)
            and child.value.startswith("inventory.")
        }

    values = set()
    for child in ast.walk(node):
        if isinstance(child, (ast.Assign, ast.AnnAssign)):
            targets = (
                child.targets
                if isinstance(child, ast.Assign)
                else [child.target]
            )
            if any(
                isinstance(target, ast.Name)
                and target.id == variable_name
                for target in targets
            ):
                values.update(_permission_values(child.value))
    return values


def _declared_route_permissions(node):
    permissions = set()
    for child in ast.walk(node):
        if not isinstance(child, ast.Call):
            continue
        if not isinstance(child.func, ast.Name):
            continue
        if child.func.id not in AUTHORIZATION_HELPERS or not child.args:
            continue
        # Authorization wrappers may accept a trailing not-found detail after
        # the permission argument. Inspect every argument and retain only
        # explicit inventory permission values.
        for argument in child.args:
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                if argument.value.startswith("inventory."):
                    permissions.add(argument.value)
            elif isinstance(argument, ast.Name):
                permissions.update(_permission_values(node, argument.id))
    return permissions


def test_every_inventory_mutation_route_has_an_explicit_permission_contract():
    source_path = Path(__file__).resolve().parents[1] / "app" / "api" / "inventory.py"
    tree = ast.parse(source_path.read_text())
    routes = {node.name: node for node in _router_mutation_functions(tree)}

    assert set(routes) == set(EXPECTED_MUTATION_PERMISSIONS)

    for route_name, expected_permissions in EXPECTED_MUTATION_PERMISSIONS.items():
        assert _declared_route_permissions(routes[route_name]) == expected_permissions, (
            f"{route_name} permission contract changed; review its authorization "
            "and update this manifest deliberately."
        )


def _for_update_model_names(node):
    calls = sorted(
        (
            child
            for child in ast.walk(node)
            if isinstance(child, ast.Call)
            and isinstance(child.func, ast.Attribute)
            and child.func.attr == "with_for_update"
        ),
        key=lambda child: child.lineno,
    )
    model_names = []
    for call in calls:
        expression = call.func.value
        while (
            isinstance(expression, ast.Call)
            and isinstance(expression.func, ast.Attribute)
        ):
            expression = expression.func.value
        if (
            isinstance(expression, ast.Call)
            and isinstance(expression.func, ast.Name)
            and expression.func.id == "select"
            and expression.args
            and isinstance(expression.args[0], ast.Name)
        ):
            model_names.append(expression.args[0].id)
    return model_names


def test_stock_request_mutations_lock_parent_before_request_lines():
    source_path = Path(__file__).resolve().parents[1] / "app" / "api" / "inventory.py"
    tree = ast.parse(source_path.read_text())
    routes = {
        node.name: node
        for node in _router_mutation_functions(tree)
    }

    for route_name in (
        "decide_inventory_stock_request",
        "create_inventory_stock_issue",
        "create_inventory_stock_reservation",
    ):
        lock_order = _for_update_model_names(routes[route_name])
        assert lock_order[:2] == [
            "InventoryStockRequest",
            "InventoryStockRequestLine",
        ], (
            f"{route_name} must lock the stock request header before its "
            f"request lines to avoid parent/child row-lock deadlocks; got {lock_order!r}."
        )
