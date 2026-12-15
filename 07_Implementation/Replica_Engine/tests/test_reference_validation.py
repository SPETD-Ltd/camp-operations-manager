import uuid

import pytest

from camp_replica.reference_validation import (
    ReferenceLink,
    ReferenceTarget,
    ReferenceValidationError,
    extract_entity_reference_links,
    extract_entity_reference_targets,
    validate_entity_references,
    validate_reference_identity,
)


def uid():
    return str(uuid.uuid4())


def test_extracts_nested_stock_transaction_links_with_source_item_identity():
    company_id, transaction_id, line_id, item_id, location_id = [uid() for _ in range(5)]
    payload = {
        "id": transaction_id,
        "company_id": company_id,
        "lines": [{
            "id": line_id,
            "item_id": item_id,
            "from_location_id": location_id,
            "to_location_id": None,
            "tool_asset_id": None,
            "goods_receipt_line_id": None,
            "stock_request_line_id": None,
            "reservation_id": None,
            "return_line_id": None,
            "transfer_line_id": None,
            "transfer_receipt_line_id": None,
            "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }

    links = extract_entity_reference_links("inventory_stock_transaction", payload)
    by_path = {link.source_path: link for link in links}
    assert set(by_path) == {
        "lines[].item_id",
        "lines[].from_location_id",
    }
    assert by_path["lines[].item_id"].target_id == item_id
    assert by_path["lines[].item_id"].target_visibility == "required"
    assert by_path["lines[].from_location_id"].expected_item_id is None
    assert by_path["lines[].from_location_id"].source_occurrence_id == line_id


def test_extracts_nested_target_line_identity_and_item():
    company_id, receipt_id, line_id, item_id = [uid() for _ in range(4)]
    payload = {
        "id": receipt_id,
        "company_id": company_id,
        "lines": [{"id": line_id, "item_id": item_id}],
    }

    targets = extract_entity_reference_targets("inventory_goods_receipt", payload)
    nested = next(target for target in targets if target.target_path == "lines[].id")
    assert nested.target_id == line_id
    assert nested.root_id == receipt_id
    assert nested.item_id == item_id


def test_company_item_reference_rejects_wrong_item_even_when_company_matches():
    company_id, source_id, target_id, source_item, target_item = [uid() for _ in range(5)]
    link = ReferenceLink(
        source_entity="inventory_stock_transaction",
        source_id=source_id,
        source_path="lines[].goods_receipt_line_id",
        source_occurrence_id=uid(),
        target_entity="inventory_goods_receipt",
        target_id=target_id,
        target_path="lines[].id",
        company_id=company_id,
        expected_item_id=source_item,
        scope_key="company_item",
        target_visibility="may_be_withheld",
    )
    target = ReferenceTarget(
        entity_type="inventory_goods_receipt",
        target_id=target_id,
        target_path="lines[].id",
        root_id=uid(),
        company_id=company_id,
        item_id=target_item,
    )

    with pytest.raises(ReferenceValidationError, match="different inventory item"):
        validate_reference_identity(link, target)


def test_required_missing_target_fails_but_scope_withheld_target_is_returned():
    company_id, source_id, item_id, location_id = [uid() for _ in range(4)]
    payload = {
        "id": source_id,
        "company_id": company_id,
        "lines": [{
            "id": uid(),
            "item_id": item_id,
            "from_location_id": location_id,
        }],
    }

    def lookup(entity_type, target_id, target_path):
        return None

    with pytest.raises(ReferenceValidationError, match="Required target"):
        validate_entity_references("inventory_stock_transaction", payload, lookup)

    payload["lines"][0]["item_id"] = None
    unresolved = validate_entity_references(
        "inventory_stock_transaction", payload, lookup
    )
    assert len(unresolved) == 1
    assert unresolved[0].target_entity == "inventory_location"
    assert unresolved[0].target_visibility == "may_be_withheld"


def test_external_targets_are_not_looked_up():
    company_id, request_id, project_location_id = [uid() for _ in range(3)]
    payload = {
        "id": request_id,
        "company_id": company_id,
        "project_location_id": project_location_id,
    }
    calls = []

    def lookup(entity_type, target_id, target_path):
        calls.append((entity_type, target_id, target_path))
        return None

    unresolved = validate_entity_references("inventory_stock_request", payload, lookup)
    assert unresolved == []
    assert calls == []


def test_absent_nested_lines_do_not_create_line_item_references():
    company_id, request_id, project_location_id = [uid() for _ in range(3)]
    payload = {
        "id": request_id,
        "company_id": company_id,
        "project_location_id": project_location_id,
    }

    links = extract_entity_reference_links("inventory_stock_request", payload)
    assert len(links) == 1
    assert links[0].source_path == "project_location_id"
    assert links[0].target_visibility == "external"
    targets = extract_entity_reference_targets("inventory_stock_request", payload)
    assert len(targets) == 1
    assert targets[0].target_path == "id"
    assert targets[0].target_id == request_id


def test_present_non_array_nested_lines_are_still_rejected():
    payload = {"id": uid(), "company_id": uid(), "lines": None}
    with pytest.raises(ReferenceValidationError, match="lines must be an array"):
        extract_entity_reference_links("inventory_stock_request", payload)
    with pytest.raises(ReferenceValidationError, match="lines must be an array"):
        extract_entity_reference_targets("inventory_stock_request", payload)
