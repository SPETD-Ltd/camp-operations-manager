import sqlite3
import uuid

import pytest

from camp_replica import ReplicaStore
from camp_replica.reference_index import (
    ReferenceIndexError,
    rebuild_reference_index,
    update_reference_index,
)


def uid():
    return str(uuid.uuid4())


def make_store():
    db = sqlite3.connect(":memory:", isolation_level=None)
    return ReplicaStore.from_connection_for_tests(
        db, supported_schemas={"employee": {1}, "project": {1}}
    )


def stock_transaction(company_id, item_id, *, location_id=None, receipt_line_id=None):
    return {
        "id": uid(),
        "company_id": company_id,
        "lines": [{
            "id": uid(),
            "item_id": item_id,
            "from_location_id": location_id,
            "to_location_id": None,
            "tool_asset_id": None,
            "goods_receipt_line_id": receipt_line_id,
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


def test_snapshot_reference_index_is_independent_of_manifest_order():
    store = make_store()
    company_id, item_id, location_id = uid(), uid(), uid()
    transaction = stock_transaction(company_id, item_id, location_id=location_id)
    item = {"id": item_id, "company_id": company_id}
    location = {"id": location_id, "company_id": company_id}

    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_location", location_id, location),
            ("inventory_item", item_id, item),
        ],
    )

    assert store.reference_status_counts() == {
        "resolved": 2, "pending": 0, "external": 0
    }


def test_scope_withheld_reference_is_persisted_and_resolved_when_target_arrives():
    store = make_store()
    company_id, item_id, location_id = uid(), uid(), uid()
    transaction = stock_transaction(company_id, item_id, location_id=location_id)
    item = {"id": item_id, "company_id": company_id}

    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_item", item_id, item),
        ],
    )
    assert store.reference_status_counts() == {
        "resolved": 1, "pending": 1, "external": 0
    }

    update_reference_index(
        store._db,
        entity_type="inventory_location",
        entity_id=location_id,
        payload={"id": location_id, "company_id": company_id},
    )
    assert store.reference_status_counts() == {
        "resolved": 2, "pending": 0, "external": 0
    }


def test_missing_required_target_rejects_snapshot_reference_index():
    store = make_store()
    company_id, item_id = uid(), uid()
    transaction = stock_transaction(company_id, item_id)

    with pytest.raises(ReferenceIndexError, match="Required target inventory_item"):
        rebuild_reference_index(
            store._db,
            [("inventory_stock_transaction", transaction["id"], transaction)],
        )


def test_pending_reference_rejects_wrong_company_when_target_arrives():
    store = make_store()
    company_id, other_company_id, item_id, location_id = uid(), uid(), uid(), uid()
    transaction = stock_transaction(company_id, item_id, location_id=location_id)
    item = {"id": item_id, "company_id": company_id}
    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_item", item_id, item),
        ],
    )

    with pytest.raises(ReferenceIndexError, match="crosses company boundaries"):
        update_reference_index(
            store._db,
            entity_type="inventory_location",
            entity_id=location_id,
            payload={"id": location_id, "company_id": other_company_id},
        )


def test_pending_company_item_reference_rejects_wrong_item_when_target_arrives():
    store = make_store()
    company_id, item_id, other_item_id, receipt_id, receipt_line_id = [uid() for _ in range(5)]
    transaction = stock_transaction(
        company_id, item_id, receipt_line_id=receipt_line_id
    )
    item = {"id": item_id, "company_id": company_id}
    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_item", item_id, item),
        ],
    )

    with pytest.raises(ReferenceIndexError, match="different inventory item"):
        update_reference_index(
            store._db,
            entity_type="inventory_goods_receipt",
            entity_id=receipt_id,
            payload={
                "id": receipt_id,
                "company_id": company_id,
                "lines": [{"id": receipt_line_id, "item_id": other_item_id}],
            },
        )


def test_external_reference_is_recorded_without_a_local_target():
    store = make_store()
    company_id, request_id, project_location_id = uid(), uid(), uid()
    request = {
        "id": request_id,
        "company_id": company_id,
        "project_location_id": project_location_id,
    }
    rebuild_reference_index(
        store._db,
        [("inventory_stock_request", request_id, request)],
    )
    assert store.reference_status_counts() == {
        "resolved": 0, "pending": 0, "external": 1
    }


def test_referenced_target_cannot_be_removed_or_tombstoned():
    store = make_store()
    company_id, item_id = uid(), uid()
    transaction = stock_transaction(company_id, item_id)
    item = {"id": item_id, "company_id": company_id}
    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_item", item_id, item),
        ],
    )

    with pytest.raises(ReferenceIndexError, match="Cannot remove referenced inventory_item"):
        update_reference_index(
            store._db,
            entity_type="inventory_item",
            entity_id=item_id,
            payload=None,
        )


def test_duplicate_nested_target_identity_across_aggregates_is_rejected():
    store = make_store()
    company_id, line_id, item_id = uid(), uid(), uid()
    first_id, second_id = uid(), uid()
    first = {
        "id": first_id, "company_id": company_id,
        "lines": [{"id": line_id, "item_id": item_id}],
    }
    second = {
        "id": second_id, "company_id": company_id,
        "lines": [{"id": line_id, "item_id": item_id}],
    }

    with pytest.raises(ReferenceIndexError, match="Duplicate reference target identity"):
        rebuild_reference_index(
            store._db,
            [
                ("inventory_goods_receipt", first_id, first),
                ("inventory_goods_receipt", second_id, second),
            ],
        )

def test_tombstone_cannot_leave_a_pending_reference_unresolved():
    store = make_store()
    company_id, item_id, location_id = uid(), uid(), uid()
    transaction = stock_transaction(company_id, item_id, location_id=location_id)
    item = {"id": item_id, "company_id": company_id}
    rebuild_reference_index(
        store._db,
        [
            ("inventory_stock_transaction", transaction["id"], transaction),
            ("inventory_item", item_id, item),
        ],
    )

    with pytest.raises(ReferenceIndexError, match="pending"):
        update_reference_index(
            store._db,
            entity_type="inventory_location",
            entity_id=location_id,
            payload=None,
        )
