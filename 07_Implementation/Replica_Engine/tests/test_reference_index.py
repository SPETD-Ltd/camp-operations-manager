import sqlite3
import uuid

import pytest

from camp_replica import ReplicaIntegrityError, ReplicaStore, manifest_sha256
from camp_replica.payload_validation import (
    _BOOL_FIELDS,
    _CONTRACTS,
    _DATE_FIELDS,
    _DECIMAL_FIELDS,
    _FIXED_3_FIELDS,
    _INT_FIELDS,
    _NULLABLE_FIELDS,
    _NULLABLE_NESTED_FIELDS,
)
from camp_replica.reference_index import (
    ReferenceIndexError,
    rebuild_reference_index,
    update_reference_index,
)


def uid():
    return str(uuid.uuid4())


def make_store(schemas=None):
    db = sqlite3.connect(":memory:", isolation_level=None)
    return ReplicaStore.from_connection_for_tests(
        db,
        supported_schemas=schemas or {"employee": {1}, "project": {1}},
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

def _delivery_value(field, nullable_fields):
    if field in nullable_fields:
        return None
    if field in _BOOL_FIELDS:
        return False
    if field in _INT_FIELDS:
        return 1
    if field in _DATE_FIELDS:
        return "2026-12-15"
    if field.endswith("_at"):
        return "2026-12-15T00:00:00+11:00"
    if field in _FIXED_3_FIELDS:
        return "1.000"
    if field in _DECIMAL_FIELDS:
        return "1.25"
    if field == "id" or field.endswith("_id"):
        return uid()
    if field == "item_code":
        return "TEST-ITEM"
    if field == "location_code":
        return "TEST-LOCATION"
    if field == "stock_method":
        return "quantity"
    if field == "location_type":
        return "other"
    if field.endswith("_visibility"):
        return "none"
    return "test-value"


def _delivery_payload(entity_type):
    contract = _CONTRACTS[entity_type]
    nullable = _NULLABLE_FIELDS[entity_type]
    payload = {}
    for field in contract["delivery_fields"]:
        if field in contract["nested_fields"]:
            line_nullable = _NULLABLE_NESTED_FIELDS.get(entity_type, {}).get(field, set())
            payload[field] = [{
                name: _delivery_value(name, line_nullable)
                for name in contract["nested_fields"][field]
            }]
        else:
            payload[field] = _delivery_value(field, nullable)
    if entity_type == "inventory_stock_transaction":
        payload["status"] = "posted"
        payload["transaction_type"] = "receipt"
        payload["lines"][0].update({
            "movement_type": "receipt",
            "stock_condition": "available",
            "from_location_id": None,
            "to_location_id": uid(),
            "quantity": "1.000",
            "unit": "pcs",
            "from_container_state": None,
            "to_container_state": None,
            "tool_asset_id": None,
            "goods_receipt_line_id": None,
            "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
            "reservation_id": None,
            "return_line_id": None,
            "transfer_line_id": None,
            "transfer_receipt_line_id": None,
            "stock_request_line_id": None,
        })
    return payload


def test_store_persists_pending_reference_and_resolves_it_in_later_delta():
    company_id, device_id, snapshot_id = uid(), uid(), uid()
    item_id, location_id = uid(), uid()
    item_payload = _delivery_payload("inventory_item")
    item_payload.update({"id": item_id, "company_id": company_id})
    transaction_payload = _delivery_payload("inventory_stock_transaction")
    transaction_payload.update({"id": uid(), "company_id": company_id})
    transaction_payload["lines"][0].update({
        "item_id": item_id,
        "from_location_id": None,
        "to_location_id": location_id,
    })
    values = [
        {
            "ordinal": 0,
            "entity_type": "inventory_stock_transaction",
            "schema_version": 1,
            "entity_revision": 0,
            "entity_id": transaction_payload["id"],
            "payload": transaction_payload,
        },
        {
            "ordinal": 1,
            "entity_type": "inventory_item",
            "schema_version": 1,
            "entity_revision": 0,
            "entity_id": item_id,
            "payload": item_payload,
        },
    ]
    store = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(":memory:", isolation_level=None),
        supported_schemas={
            "inventory_item": {1},
            "inventory_location": {1},
            "inventory_stock_transaction": {1},
        },
    )
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=company_id,
        device_id=device_id,
        snapshot_id=snapshot_id,
        snapshot_revision=10,
        item_count=len(values),
        manifest_digest=digest,
        page_size=10,
    )
    store.add_snapshot_page(
        snapshot_id=snapshot_id,
        offset=0,
        page_size=10,
        snapshot_revision=10,
        item_count=len(values),
        manifest_digest=digest,
        items=values,
    )
    store.install_snapshot(snapshot_id)
    store.mark_snapshot_acknowledged(
        snapshot_id=snapshot_id, manifest_digest=digest
    )
    assert store.reference_status_counts() == {
        "resolved": 1, "pending": 1, "external": 0
    }

    location_payload = _delivery_payload("inventory_location")
    location_payload.update({"id": location_id, "company_id": uid()})
    invalid_change = {
        "id": uid(),
        "company_revision": 11,
        "entity_type": "inventory_location",
        "entity_id": location_id,
        "entity_revision": 1,
        "operation_type": "create",
        "is_tombstone": False,
        "schema_version": 1,
        "payload": location_payload,
        "actor_user_id": uid(),
        "origin_device_id": None,
        "source_change_id": None,
        "occurred_at": "2026-12-15T00:00:00+11:00",
        "recorded_at": "2026-12-15T00:00:01+11:00",
    }
    with pytest.raises(ReplicaIntegrityError, match="Delta payload company"):
        store.apply_delta_batch([invalid_change])
    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("inventory_location", location_id) is None
    assert store.reference_status_counts() == {
        "resolved": 1, "pending": 1, "external": 0
    }

    location_payload["company_id"] = company_id
    valid_change = dict(invalid_change, id=uid(), payload=location_payload)
    assert store.apply_delta_batch([valid_change]) == 11
    assert store.reference_status_counts() == {
        "resolved": 2, "pending": 0, "external": 0
    }

def test_delta_rejects_duplicate_nested_target_ids_within_one_aggregate():
    store = make_store()
    company_id, receipt_id, line_id, item_id = [uid() for _ in range(4)]
    receipt = {
        "id": receipt_id,
        "company_id": company_id,
        "lines": [
            {"id": line_id, "item_id": item_id},
            {"id": line_id, "item_id": item_id},
        ],
    }
    with pytest.raises(ReferenceIndexError, match="duplicate reference target IDs"):
        update_reference_index(
            store._db,
            entity_type="inventory_goods_receipt",
            entity_id=receipt_id,
            payload=receipt,
        )


def test_external_reference_index_accepts_payload_without_nested_lines():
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
