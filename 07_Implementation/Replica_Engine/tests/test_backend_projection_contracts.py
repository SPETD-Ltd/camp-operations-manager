"""Static conformance checks between backend inventory serializers and replica contracts.

These tests deliberately inspect the production serializer source rather than
constructing synthetic payloads from the replica contract itself. They catch
field drift at the producer/consumer boundary without importing the backend
application or requiring a database.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest


REPLICA_ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATION_ROOT = REPLICA_ROOT.parent
BACKEND_ROOT = IMPLEMENTATION_ROOT / "Backend"
CONTRACTS = json.loads(
    (REPLICA_ROOT / "camp_replica" / "delivery_contracts.json").read_text(
        encoding="utf-8"
    )
)

# entity: (serializer module, header projection function, nested line function)
INVENTORY_SERIALIZERS = {
    "inventory_stock_transaction": (
        "inventory_sync_projection.py",
        "inventory_stock_transaction_projection",
        "inventory_stock_transaction_line_projection",
    ),
    "inventory_stock_reservation": (
        "inventory_sync_projection.py",
        "inventory_stock_reservation_projection",
        None,
    ),
    "inventory_stock_request": (
        "inventory_stock_request_sync_projection.py",
        "inventory_stock_request_projection",
        "inventory_stock_request_line_projection",
    ),
    "inventory_stock_issue": (
        "inventory_source_document_sync_projection.py",
        "inventory_stock_issue_projection",
        None,
    ),
    "inventory_stock_return": (
        "inventory_source_document_sync_projection.py",
        "inventory_stock_return_projection",
        "inventory_stock_return_line_projection",
    ),
    "inventory_goods_receipt": (
        "inventory_control_sync_projection.py",
        "inventory_goods_receipt_projection",
        "inventory_goods_receipt_line_projection",
    ),
    "inventory_stock_count": (
        "inventory_control_sync_projection.py",
        "inventory_stock_count_projection",
        "inventory_stock_count_line_projection",
    ),
    "inventory_stock_adjustment": (
        "inventory_control_sync_projection.py",
        "inventory_stock_adjustment_projection",
        "inventory_stock_adjustment_line_projection",
    ),
    "inventory_container_reclassification": (
        "inventory_control_sync_projection.py",
        "inventory_container_reclassification_projection",
        "inventory_container_reclassification_line_projection",
    ),
    "inventory_reorder_threshold": (
        "inventory_control_sync_projection.py",
        "inventory_reorder_threshold_projection",
        None,
    ),
    "inventory_reorder_alert_acknowledgement": (
        "inventory_control_sync_projection.py",
        "inventory_reorder_alert_acknowledgement_projection",
        None,
    ),
    "inventory_stock_transfer": (
        "inventory_transfer_sync_projection.py",
        "inventory_stock_transfer_projection",
        "inventory_stock_transfer_line_projection",
    ),
    "inventory_stock_transfer_receipt": (
        "inventory_transfer_sync_projection.py",
        "inventory_stock_transfer_receipt_projection",
        "inventory_stock_transfer_receipt_line_projection",
    ),
    "inventory_stock_transfer_discrepancy": (
        "inventory_transfer_sync_projection.py",
        "inventory_stock_transfer_discrepancy_projection",
        "inventory_stock_transfer_discrepancy_line_projection",
    ),
    "inventory_tool_asset": (
        "inventory_tool_sync_projection.py",
        "inventory_tool_asset_projection",
        None,
    ),
    "inventory_tool_event": (
        "inventory_tool_sync_projection.py",
        "inventory_tool_event_projection",
        None,
    ),
    "inventory_tool_custody_handover": (
        "inventory_tool_sync_projection.py",
        "inventory_tool_custody_handover_projection",
        "inventory_tool_custody_handover_line_projection",
    ),
    "inventory_tool_missing_investigation": (
        "inventory_tool_sync_projection.py",
        "inventory_tool_missing_investigation_projection",
        None,
    ),
}


def _function(tree: ast.Module, name: str) -> ast.FunctionDef:
    matches = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == name
    ]
    assert len(matches) == 1, f"Expected exactly one function named {name}"
    return matches[0]


def _returned_dict_keys(function: ast.FunctionDef) -> set[str]:
    returned = [
        node.value for node in ast.walk(function)
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict)
    ]
    assert returned, f"{function.name} must return a literal projection dictionary"
    # Projection helpers have one top-level return dictionary. Nested dicts
    # inside comprehensions are not Return nodes and therefore cannot leak in.
    keys = set()
    for key in returned[0].keys:
        assert isinstance(key, ast.Constant) and isinstance(key.value, str), (
            f"{function.name} contains a non-literal projection key"
        )
        keys.add(key.value)
    return keys


@pytest.fixture(scope="module")
def serializer_trees():
    trees = {}
    for filename in {entry[0] for entry in INVENTORY_SERIALIZERS.values()}:
        source = BACKEND_ROOT / "app" / "services" / filename
        trees[filename] = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    return trees


@pytest.mark.parametrize("entity", sorted(INVENTORY_SERIALIZERS))
def test_backend_inventory_projection_fields_match_replica_contract(
    entity: str, serializer_trees: dict[str, ast.Module]
):
    filename, header_name, line_name = INVENTORY_SERIALIZERS[entity]
    contract = CONTRACTS[entity]
    tree = serializer_trees[filename]

    assert _returned_dict_keys(_function(tree, header_name)) == set(
        contract["delivery_fields"]
    ), f"{entity} header projection differs from delivery_fields"

    nested_contract = contract["nested_fields"]
    if line_name is None:
        assert nested_contract == {}, f"{entity} has an unexpected nested contract"
    else:
        assert set(nested_contract) == {"lines"}, (
            f"{entity} must expose exactly its declared lines aggregate"
        )
        assert _returned_dict_keys(_function(tree, line_name)) == set(
            nested_contract["lines"]
        ), f"{entity}.lines projection differs from nested_fields"


def _inline_projection_keys(serializer_tree: ast.Module, entity: str) -> set[str]:
    serializer = _function(serializer_tree, "serialize_sync_entity")
    matching = []
    for node in ast.walk(serializer):
        if not isinstance(node, ast.If):
            continue
        test = ast.unparse(node.test)
        if f'"{entity}"' not in test and f"'{entity}'" not in test:
            continue
        for statement in node.body:
            for child in ast.walk(statement):
                if not isinstance(child, ast.Assign):
                    continue
                if any(
                    isinstance(target, ast.Name) and target.id == "projection"
                    for target in child.targets
                ) and isinstance(child.value, ast.Dict):
                    matching.append(child.value)
    assert len(matching) == 1, (
        f"Expected one inline serializer projection for {entity}"
    )
    return {
        key.value for key in matching[0].keys
        if isinstance(key, ast.Constant) and isinstance(key.value, str)
    }


@pytest.mark.parametrize("entity", ["inventory_item", "inventory_location"])
def test_backend_inline_inventory_projection_fields_match_replica_contract(entity):
    source = BACKEND_ROOT / "app" / "services" / "sync_delivery.py"
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    assert _inline_projection_keys(tree, entity) == set(
        CONTRACTS[entity]["delivery_fields"]
    ), f"{entity} inline projection differs from delivery_fields"


# Cross-document validators must consume only fields present in the approved
# GM projections. This guards the producer/consumer boundary against a
# validator accidentally depending on private or otherwise withheld fields.
CROSS_DOCUMENT_VALIDATOR_ENTITIES = {
    "validate_stock_return_documents": (
        "inventory_item",
        "inventory_stock_return",
        "inventory_stock_issue",
        "inventory_stock_transaction",
    ),
    "validate_stock_transfer_documents": (
        "inventory_item",
        "inventory_stock_transfer",
        "inventory_stock_transfer_receipt",
        "inventory_stock_transfer_discrepancy",
        "inventory_stock_transaction",
    ),
    "validate_transfer_discrepancy_documents": (
        "inventory_item",
        "inventory_stock_transfer",
        "inventory_stock_transfer_discrepancy",
        "inventory_stock_transaction",
    ),
    "validate_tool_custody_events": (
        "inventory_tool_event",
        "inventory_tool_asset",
        "inventory_stock_transaction",
        "inventory_stock_issue",
        "inventory_stock_request",
        "inventory_stock_return",
        "inventory_tool_custody_handover",
        "inventory_tool_missing_investigation",
    ),
    "validate_stock_request_issue_documents": (
        "inventory_item",
        "inventory_stock_request",
        "inventory_stock_reservation",
        "inventory_stock_issue",
        "inventory_stock_transaction",
    ),
    "validate_receipt_count_adjustment_documents": (
        "inventory_item",
        "inventory_goods_receipt",
        "inventory_stock_count",
        "inventory_stock_adjustment",
        "inventory_stock_transaction",
    ),
    "validate_container_reclassification_documents": (
        "inventory_item",
        "inventory_container_reclassification",
        "inventory_stock_transaction",
    ),
    "validate_task_relationship_documents": (
        "task",
        "task_status_history",
        "task_assignment_history",
        "task_contributor",
        "task_dependency",
        "task_workforce_requirement",
    ),
}


def _dict_get_keys(function: ast.FunctionDef) -> set[str]:
    return {
        node.args[0].value
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "get"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }


@pytest.mark.parametrize("validator_name", sorted(CROSS_DOCUMENT_VALIDATOR_ENTITIES))
def test_cross_document_validators_consume_only_approved_projection_fields(
    validator_name: str,
):
    source = (
        REPLICA_ROOT / "camp_replica" / "cross_document_validation.py"
    )
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    validator = _function(tree, validator_name)

    allowed_fields = set()
    for entity in CROSS_DOCUMENT_VALIDATOR_ENTITIES[validator_name]:
        contract = CONTRACTS[entity]
        allowed_fields.update(contract["delivery_fields"])
        for nested_fields in contract["nested_fields"].values():
            allowed_fields.update(nested_fields)

    consumed_fields = _dict_get_keys(validator)
    unavailable_fields = consumed_fields - allowed_fields
    assert not unavailable_fields, (
        f"{validator_name} reads fields absent from its approved GM "
        f"projection family: {sorted(unavailable_fields)}"
    )


def test_cross_document_projection_guard_covers_every_validator():
    """New cross-document validators must join the projection allowlist."""
    source = (
        REPLICA_ROOT / "camp_replica" / "cross_document_validation.py"
    )
    tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    validator_names = {
        node.name
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("validate_")
    }
    guarded_names = set(CROSS_DOCUMENT_VALIDATOR_ENTITIES)
    assert validator_names == guarded_names, (
        "Cross-document validator projection guard is incomplete: "
        f"unguarded={sorted(validator_names - guarded_names)}, "
        f"stale={sorted(guarded_names - validator_names)}"
    )
