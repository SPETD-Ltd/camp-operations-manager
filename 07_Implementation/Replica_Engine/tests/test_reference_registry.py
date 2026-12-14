import pytest

from camp_replica.reference_registry import (
    INVENTORY_STOCK_TRANSACTION_REFERENCES,
    ReferenceSpec,
    validate_reference_registry,
)


def test_stock_transaction_reference_registry_covers_every_reference_field():
    validate_reference_registry()
    declared = {
        spec.source_path.removeprefix("lines[].")
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    assert declared == {
        "item_id",
        "from_location_id",
        "to_location_id",
        "tool_asset_id",
        "goods_receipt_line_id",
        "stock_request_line_id",
        "reservation_id",
        "return_line_id",
        "transfer_line_id",
        "transfer_receipt_line_id",
        "stock_count_line_id",
        "stock_adjustment_line_id",
        "container_reclassification_line_id",
    }


def test_source_document_line_references_require_company_and_item_identity():
    by_field = {
        spec.source_path.removeprefix("lines[]."): spec
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    for field in (
        "goods_receipt_line_id",
        "stock_request_line_id",
        "reservation_id",
        "return_line_id",
        "transfer_line_id",
        "transfer_receipt_line_id",
        "stock_count_line_id",
        "stock_adjustment_line_id",
        "container_reclassification_line_id",
    ):
        assert by_field[field].scope_key == "company_item"


def test_tool_asset_reference_does_not_invent_item_composite_constraint():
    spec = next(
        item for item in INVENTORY_STOCK_TRANSACTION_REFERENCES
        if item.source_path == "lines[].tool_asset_id"
    )
    assert spec.target_entity == "inventory_tool_asset"
    assert spec.scope_key == "company"
    assert "does not add a composite item FK" in spec.notes


def test_reference_registry_rejects_duplicate_source_paths():
    duplicate = INVENTORY_STOCK_TRANSACTION_REFERENCES[0]
    with pytest.raises(ValueError, match="Duplicate reference"):
        validate_reference_registry((duplicate, duplicate))


def test_reference_registry_rejects_unknown_scope_key():
    invalid = ReferenceSpec(
        "inventory_stock_transaction",
        "lines[].item_id",
        "inventory_item",
        "id",
        "company_and_magic",
    )
    with pytest.raises(ValueError, match="Unsupported reference scope"):
        validate_reference_registry((invalid,))

def test_reverse_posting_links_cover_all_warehouse_transaction_headers():
    from camp_replica.reference_registry import (
        INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES,
    )

    declared = {
        (spec.source_entity, spec.source_path, spec.nullable)
        for spec in INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES
    }
    assert declared == {
        ("inventory_goods_receipt", "stock_transaction_id", True),
        ("inventory_stock_count", "posted_transaction_id", True),
        ("inventory_stock_adjustment", "posted_transaction_id", True),
        ("inventory_container_reclassification", "posted_transaction_id", True),
        ("inventory_stock_issue", "stock_transaction_id", False),
        ("inventory_stock_return", "stock_transaction_id", False),
        ("inventory_stock_transfer", "dispatch_transaction_id", True),
        ("inventory_stock_transfer_receipt", "stock_transaction_id", False),
    }


def test_every_warehouse_reference_declaration_passes_registry_validation():
    from camp_replica.reference_registry import ALL_INVENTORY_REFERENCE_SPECS

    validate_reference_registry(ALL_INVENTORY_REFERENCE_SPECS)

def test_stock_transaction_item_reference_is_required_but_movement_endpoints_are_optional():
    by_field = {
        spec.source_path.removeprefix("lines[]."): spec
        for spec in INVENTORY_STOCK_TRANSACTION_REFERENCES
    }
    assert by_field["item_id"].nullable is False
    assert by_field["from_location_id"].nullable is True
    assert by_field["to_location_id"].nullable is True
