import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_transfer_documents,
)


def uid():
    return str(uuid.uuid4())


def add_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def add_target(db, entity_type, target_id, root_id, company_id, item_id):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, 'lines[].id', ?, ?, ?)",
        (entity_type, target_id, root_id, company_id, item_id),
    )


def transfer_fixture():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE replica_entities (
            entity_type TEXT, entity_id TEXT, schema_version INTEGER,
            entity_revision INTEGER, payload_json TEXT, is_tombstone INTEGER,
            PRIMARY KEY(entity_type, entity_id)
        );
        CREATE TABLE replica_reference_targets (
            target_entity_type TEXT, target_id TEXT, target_path TEXT,
            root_entity_id TEXT, company_id TEXT, item_id TEXT,
            PRIMARY KEY(target_entity_type, target_id, target_path)
        );
        CREATE TABLE replica_reference_links (
            source_entity_type TEXT, source_entity_id TEXT, source_path TEXT,
            source_occurrence_id TEXT, status TEXT
        );
    """)
    company, item, transfer_id, transfer_line_id = [uid() for _ in range(4)]
    dispatch_id, dispatch_movement_id = uid(), uid()
    receipt_id, receipt_line_id, receipt_tx_id, receipt_movement_id = [uid() for _ in range(4)]
    source, destination = uid(), uid()
    transfer_line = {
        "id": transfer_line_id, "line_number": 1,
        "item_id": item, "quantity_dispatched": "4.000",
        "unit": "drum", "stock_condition": "available", "container_state": "full",
    }
    transfer = {
        "id": transfer_id, "company_id": company, "transfer_code": "TRF-001",
        "status": "partially_received", "requested_at": "2026-12-16T00:00:00+00:00",
        "source_location_id": source, "destination_location_id": destination,
        "dispatched_at": "2026-12-16T00:01:00+00:00",
        "dispatched_by_employee_id": uid(), "dispatched_by_user_id": uid(),
        "dispatch_transaction_id": dispatch_id, "created_by_user_id": uid(),
        "lines": [transfer_line],
    }
    dispatch = {
        "id": dispatch_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": dispatch_movement_id, "movement_type": "issue",
            "transfer_line_id": transfer_line_id, "item_id": item,
            "quantity": "4.000", "unit": "drum", "stock_condition": "available",
            "from_container_state": "full", "to_container_state": None,
            "from_location_id": source, "to_location_id": None,
            "transfer_receipt_line_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None, "return_line_id": None,
        }],
    }
    receipt_line = {
        "id": receipt_line_id, "item_id": item, "transfer_line_id": transfer_line_id,
        "quantity_received": "2.000", "stock_condition": "available",
        "container_state": "full",
    }
    receipt = {
        "id": receipt_id, "company_id": company, "transfer_id": transfer_id,
        "receipt_code": "RCV-001", "received_at": "2026-12-16T00:00:00+00:00",
        "received_by_employee_id": uid(), "created_by_user_id": uid(),
        "received_by_user_id": uid(), "stock_transaction_id": receipt_tx_id,
        "status": "posted", "posted_at": "2026-12-16T00:00:00+00:00",
        "posted_by_user_id": uid(), "lines": [receipt_line],
    }
    receipt_tx = {
        "id": receipt_tx_id, "company_id": company, "transaction_type": "receipt",
        "status": "posted", "lines": [{
            "id": receipt_movement_id, "movement_type": "receipt",
            "transfer_receipt_line_id": receipt_line_id, "item_id": item,
            "quantity": "2.000", "unit": "drum", "stock_condition": "available",
            "to_container_state": "full", "from_container_state": None,
            "from_location_id": None, "to_location_id": destination,
            "transfer_line_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None, "return_line_id": None,
        }],
    }
    add_entity(db, "inventory_item", {
        "id": item, "company_id": company,
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    for entity_type, payload in (
        ("inventory_stock_transfer", transfer),
        ("inventory_stock_transfer_receipt", receipt),
        ("inventory_stock_transaction", dispatch),
        ("inventory_stock_transaction", receipt_tx),
    ):
        add_entity(db, entity_type, payload)
    add_target(db, "inventory_stock_transfer", transfer_line_id, transfer_id, company, item)
    add_target(db, "inventory_stock_transfer_receipt", receipt_line_id, receipt_id, company, item)
    return db, transfer, receipt, receipt_tx


def test_valid_transfer_dispatch_and_partial_receipt_match_source_documents():
    db, *_ = transfer_fixture()
    validate_stock_transfer_documents(db)


def test_closed_with_discrepancy_transfer_requires_posted_dispatch_transaction():
    db, transfer, _, _ = transfer_fixture()
    transfer["status"] = "closed_with_discrepancy"
    transfer["dispatch_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no dispatch transaction link",
    ):
        validate_stock_transfer_documents(db)


def test_posted_transfer_receipt_requires_ledger_transaction_link():
    db, _, receipt, _ = transfer_fixture()
    receipt["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("company_id", "different-company", "transaction belong to different companies"),
        ("transaction_type", "issue", "non-receipt transaction"),
        ("status", "draft", "linked to an unposted transaction"),
    ],
)
def test_transfer_receipt_validates_transaction_identity_while_transfer_is_pending(
    field, value, message
):
    db, transfer, receipt, receipt_tx = transfer_fixture()
    receipt_tx[field] = value
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(receipt_tx), receipt_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match=message):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_requires_ledger_link_while_transfer_is_pending():
    db, transfer, receipt, _ = transfer_fixture()
    receipt["stock_transaction_id"] = None
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_rejects_duplicate_company_codes():
    db, transfer, _, _ = transfer_fixture()
    duplicate = dict(transfer)
    duplicate["id"] = uid()
    duplicate["lines"] = []
    add_entity(db, "inventory_stock_transfer", duplicate)
    with pytest.raises(
        CrossDocumentValidationError,
        match="duplicates a transfer code within its company",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_duplicate_company_codes():
    db, _, receipt, _ = transfer_fixture()
    duplicate = dict(receipt)
    duplicate["id"] = uid()
    duplicate["lines"] = []
    add_entity(db, "inventory_stock_transfer_receipt", duplicate)
    with pytest.raises(
        CrossDocumentValidationError,
        match="duplicates a receipt code within its company",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_checks_item_company_while_transfer_is_pending():
    db, transfer, receipt, _ = transfer_fixture()
    item_row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (receipt["lines"][0]["item_id"],),
    ).fetchone()
    item = json.loads(item_row[0])
    item["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="line item belongs to a different company",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_checks_duplicate_lines_while_transfer_is_pending():
    db, transfer, receipt, _ = transfer_fixture()
    duplicate = dict(receipt["lines"][0])
    duplicate["id"] = uid()
    receipt["lines"].append(duplicate)
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats a dispatched transfer line",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_dispatch_rejects_transaction_from_another_company():
    db, transfer, _, _ = transfer_fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (transfer["dispatch_transaction_id"],),
    ).fetchone()
    dispatch = json.loads(row[0])
    dispatch["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(dispatch), dispatch["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="dispatch transaction belong to different companies"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_unknown_lifecycle_status():
    db, _, receipt, _ = transfer_fixture()
    receipt["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_transfer_documents(db)


def test_posted_transfer_receipt_requires_posting_timestamp():
    db, _, receipt, _ = transfer_fixture()
    receipt["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_transfer_documents(db)


def test_draft_transfer_receipt_rejects_posting_timestamp():
    db, _, receipt, _ = transfer_fixture()
    receipt["status"] = "draft"
    receipt["posted_at"] = "2026-12-16T00:00:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_transfer_documents(db)


def test_draft_transfer_receipt_requires_ledger_transaction_link():
    db, _, receipt, _ = transfer_fixture()
    receipt["status"] = "draft"
    receipt["posted_at"] = None
    receipt["posted_by_user_id"] = None
    receipt["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_transfer_documents(db)


def test_draft_transfer_receipt_rejects_posted_ledger_transaction():
    db, _, receipt, receipt_tx = transfer_fixture()
    receipt["status"] = "draft"
    receipt["posted_at"] = None
    receipt["posted_by_user_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Draft transfer receipt .* linked to a posted transaction"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_duplicate_dispatched_transfer_lines():
    db, _, receipt, _ = transfer_fixture()
    duplicate = dict(receipt["lines"][0])
    duplicate["id"] = uid()
    receipt["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats a dispatched transfer line",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_transfer_from_another_company():
    db, _, receipt, _ = transfer_fixture()
    receipt["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="receipt .* transfer belong to different companies"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_transaction_from_another_company():
    db, _, _, receipt_tx = transfer_fixture()
    receipt_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(receipt_tx), receipt_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="receipt .* transaction belong to different companies"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_movement_to_wrong_destination():
    db, _, _, receipt_tx = transfer_fixture()
    receipt_tx["lines"][0]["to_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(receipt_tx), receipt_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="destination location"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_line_from_another_transfer():
    db, _, receipt, _ = transfer_fixture()
    other_transfer_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transfer' AND target_id=?",
        (other_transfer_id, receipt["lines"][0]["transfer_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another transfer"):
        validate_stock_transfer_documents(db)


def test_transfer_dispatch_rejects_wrong_source_location():
    db, transfer, _, _ = transfer_fixture()
    dispatch_id = transfer["dispatch_transaction_id"]
    row = db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (dispatch_id,),
    ).fetchone()
    dispatch = json.loads(row[0])
    dispatch["lines"][0]["from_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(dispatch), dispatch_id),
    )
    with pytest.raises(CrossDocumentValidationError, match="source location"):
        validate_stock_transfer_documents(db)



def test_transfer_rejects_unknown_lifecycle_status():
    db, transfer, _, _ = transfer_fixture()
    transfer["status"] = "pending"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_transfer_documents(db)



@pytest.mark.parametrize("field", [
    "requested_at", "created_by_user_id",
    "source_location_id", "destination_location_id",
])
def test_transfer_requires_header_details(field):
    db, transfer, _, _ = transfer_fixture()
    transfer[field] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid required header details"):
        validate_stock_transfer_documents(db)


def test_transfer_rejects_identical_source_and_destination_locations():
    db, transfer, _, _ = transfer_fixture()
    transfer["destination_location_id"] = transfer["source_location_id"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid required header details"):
        validate_stock_transfer_documents(db)

def test_transfer_rejects_lowercase_transfer_code():
    db, transfer, _, _ = transfer_fixture()
    transfer["transfer_code"] = "trf-001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid transfer code"):
        validate_stock_transfer_documents(db)


def test_transfer_requires_dispatch_audit_evidence():
    db, transfer, _, _ = transfer_fixture()
    transfer["dispatched_by_user_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent dispatch audit evidence"):
        validate_stock_transfer_documents(db)


def test_draft_transfer_rejects_dispatch_audit_evidence():
    db, transfer, _, _ = transfer_fixture()
    transfer["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent dispatch audit evidence"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_rejects_lowercase_receipt_code():
    db, _, receipt, _ = transfer_fixture()
    receipt["receipt_code"] = "rcv-001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid receipt code"):
        validate_stock_transfer_documents(db)


def test_posted_transfer_receipt_requires_poster_identity():
    db, _, receipt, _ = transfer_fixture()
    receipt["posted_by_user_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent posting audit evidence"):
        validate_stock_transfer_documents(db)


def test_draft_transfer_receipt_rejects_poster_identity():
    db, _, receipt, _ = transfer_fixture()
    receipt.update({
        "status": "draft", "posted_at": None, "posted_by_user_id": uid(),
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent posting audit evidence"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("field", [
    "transfer_id", "received_at", "received_by_employee_id",
    "created_by_user_id", "received_by_user_id",
])
def test_transfer_receipt_requires_receiving_header_evidence(field):
    db, _, receipt, _ = transfer_fixture()
    receipt[field] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid required header details"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("quantity", ["0", "-1", "NaN", "Infinity", "not-a-number", None])
def test_transfer_receipt_rejects_invalid_received_quantities_even_when_transfer_is_pending(quantity):
    db, transfer, receipt, _ = transfer_fixture()
    receipt["lines"][0]["quantity_received"] = quantity
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid .*quantity"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("condition", ["", "unknown", None, "returned"])
def test_transfer_receipt_rejects_invalid_stock_conditions(condition):
    db, _, receipt, _ = transfer_fixture()
    receipt["lines"][0]["stock_condition"] = condition
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line condition"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("state", ["sealed", "", "damaged"])
def test_transfer_receipt_rejects_invalid_container_states(state):
    db, _, receipt, _ = transfer_fixture()
    receipt["lines"][0]["container_state"] = state
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line condition"):
        validate_stock_transfer_documents(db)


def test_transfer_receipt_checks_full_empty_quantity_while_transfer_is_pending():
    db, transfer, receipt, _ = transfer_fixture()
    receipt["lines"][0]["quantity_received"] = "1.500"
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid full/empty container quantity or state"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("field", ["id", "item_id", "transfer_line_id"])
def test_transfer_receipt_requires_line_references_while_transfer_is_pending(field):
    db, transfer, receipt, _ = transfer_fixture()
    receipt["lines"][0][field] = None
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid required line details"):
        validate_stock_transfer_documents(db)

def discrepancy_fixture():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, _, _ = transfer_fixture()
    discrepancy_id, line_id = uid(), uid()
    line = {
        "id": line_id, "line_number": 1,
        "transfer_line_id": transfer["lines"][0]["id"],
        "item_id": transfer["lines"][0]["item_id"],
        "quantity_lost": "1.000",
    }
    discrepancy = {
        "id": discrepancy_id, "company_id": transfer["company_id"],
        "transfer_id": transfer["id"], "status": "posted",
        "discrepancy_code": "TR-LOSS-001",
        "reported_at": "2026-12-16T00:00:00+00:00",
        "reported_by_employee_id": uid(),
        "reason_code": "missing",
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "cancelled_at": None,
        "lines": [line],
    }
    add_entity(db, "inventory_stock_transfer_discrepancy", discrepancy)
    add_target(db, "inventory_stock_transfer_discrepancy", line_id,
               discrepancy_id, transfer["company_id"], line["item_id"])
    return db, transfer, discrepancy, line


def test_valid_transfer_discrepancy_line_matches_dispatched_transfer_line():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, *_ = discrepancy_fixture()
    validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_unknown_reason_code():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["reason_code"] = "unverified"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid reason code"):
        validate_transfer_discrepancy_documents(db)


def test_reviewed_transfer_discrepancy_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["status"] = "reviewed"
    discrepancy["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_transfer_discrepancy_documents(db)


def test_posted_transfer_discrepancy_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_transfer_discrepancy_documents(db)


def test_cancelled_transfer_discrepancy_requires_cancellation_timestamp():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["status"] = "cancelled"
    discrepancy["cancelled_at"] = None
    discrepancy["cancelled_by_user_id"] = uid()
    discrepancy["cancellation_reason"] = "Cancelled for correction."
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no cancellation timestamp"):
        validate_transfer_discrepancy_documents(db)


def test_closed_with_discrepancy_transfer_accepts_its_posted_receipts_and_losses():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, _ = discrepancy_fixture()
    transfer["status"] = "closed_with_discrepancy"
    discrepancy["lines"][0]["quantity_lost"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    validate_stock_transfer_documents(db)
    validate_transfer_discrepancy_documents(db)


def test_posted_transfer_discrepancy_requires_dispatched_transfer():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, _, _ = discrepancy_fixture()
    transfer["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="belongs to a transfer that was not dispatched",
    ):
        validate_transfer_discrepancy_documents(db)


def test_posted_transfer_discrepancy_requires_loss_lines():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no loss lines",
    ):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_line_from_another_transfer():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, _, _ = discrepancy_fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transfer_discrepancy'"
    ).fetchone()
    discrepancy = json.loads(row[0])
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transfer' AND target_id=?",
        (uid(), discrepancy["lines"][0]["transfer_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another transfer"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, line = discrepancy_fixture()
    duplicate = {
        **line,
        "id": uid(),
        "transfer_line_id": uid(),
    }
    discrepancy["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_transfer_discrepancy_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_transfer_discrepancy_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_quantity_above_dispatched_line():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["lines"][0]["quantity_lost"] = "5.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its dispatched transfer line"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_fractional_full_empty_container_loss():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["lines"][0]["quantity_lost"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="fractional quantity"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_cumulative_posted_losses_and_receipts_over_dispatch():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, _, _ = discrepancy_fixture()
    second_id, second_line_id = uid(), uid()
    second_line = {
        "id": second_line_id, "line_number": 1,
        "transfer_line_id": transfer["lines"][0]["id"],
        "item_id": transfer["lines"][0]["item_id"],
        "quantity_lost": "2.000",
    }
    second = {
        "id": second_id, "company_id": transfer["company_id"],
        "transfer_id": transfer["id"], "status": "posted",
        "discrepancy_code": "TR-LOSS-002",
        "reason_code": "missing", "reason_details": "Additional items missing.",
        "reported_at": "2026-12-16T00:00:00+00:00",
        "reported_by_employee_id": uid(), "created_by_user_id": uid(),
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "reviewed_by_user_id": uid(),
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_by_user_id": uid(),
        "lines": [second_line],
    }
    add_entity(db, "inventory_stock_transfer_discrepancy", second)
    add_target(db, "inventory_stock_transfer_discrepancy", second_line_id,
               second_id, transfer["company_id"], second_line["item_id"])
    # Each loss is individually below the dispatched quantity (4), but the
    # posted receipt (2) plus both losses (1 + 2) exceeds it.
    with pytest.raises(CrossDocumentValidationError, match="receipts and losses exceed"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_allows_cumulative_receipts_and_losses_equal_dispatch():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, _, _ = discrepancy_fixture()
    second_id, second_line_id = uid(), uid()
    second_line = {
        "id": second_line_id, "line_number": 1,
        "transfer_line_id": transfer["lines"][0]["id"],
        "item_id": transfer["lines"][0]["item_id"],
        "quantity_lost": "1.000",
    }
    second = {
        "id": second_id, "company_id": transfer["company_id"],
        "transfer_id": transfer["id"], "status": "posted",
        "discrepancy_code": "TR-LOSS-002",
        "reason_code": "missing", "reason_details": "Additional items missing.",
        "reported_at": "2026-12-16T00:00:00+00:00",
        "reported_by_employee_id": uid(), "created_by_user_id": uid(),
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "reviewed_by_user_id": uid(),
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_by_user_id": uid(),
        "lines": [second_line],
    }
    add_entity(db, "inventory_stock_transfer_discrepancy", second)
    add_target(db, "inventory_stock_transfer_discrepancy", second_line_id,
               second_id, transfer["company_id"], second_line["item_id"])
    validate_transfer_discrepancy_documents(db)


def test_transfer_receipt_delta_revalidates_cumulative_loss_limit():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, _, _ = discrepancy_fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_transfer_receipt'"
    ).fetchone()
    receipt = json.loads(row[0])
    receipt["lines"][0]["quantity_received"] = "3.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="receipts and losses exceed"):
        validate_transfer_discrepancy_documents(
            db, changed_entity_type="inventory_stock_transfer_receipt"
        )


def test_transfer_discrepancy_rejects_non_finite_loss_quantity():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["lines"][0]["quantity_lost"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="contains an invalid quantity"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_non_finite_received_quantity():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, _, _ = discrepancy_fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_transfer_receipt'"
    ).fetchone()
    receipt = json.loads(row[0])
    receipt["lines"][0]["quantity_received"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its dispatched transfer line"):
        validate_transfer_discrepancy_documents(db)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("line_number", 0, "invalid line number"),
        ("quantity_lost", "Infinity", "invalid quantity"),
        ("item_id", None, "invalid required line details"),
    ],
)
def test_transfer_discrepancy_validates_line_local_fields_while_transfer_is_pending(
    field, value, message
):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, line = discrepancy_fixture()
    line[field] = value
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match=message):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_duplicate_transfer_lines_while_transfer_is_pending():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, line = discrepancy_fixture()
    duplicate = dict(line)
    duplicate.update({"id": uid(), "line_number": line["line_number"] + 1})
    discrepancy["lines"].append(duplicate)
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (transfer["id"],),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a transfer line"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_defers_pending_transfer_line_reference():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, line = discrepancy_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_transfer' AND target_id=?",
        (line["transfer_line_id"],),
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transfer_discrepancy", discrepancy["id"],
         "lines[].transfer_line_id", line["id"]),
    )
    receipt_row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_transfer_receipt'"
    ).fetchone()
    receipt = json.loads(receipt_row[0])
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transfer_receipt", receipt["id"],
         "lines[].transfer_line_id", receipt["lines"][0]["id"]),
    )
    validate_transfer_discrepancy_documents(db)
    add_target(db, "inventory_stock_transfer", line["transfer_line_id"],
               transfer["id"], transfer["company_id"], line["item_id"])
    validate_transfer_discrepancy_documents(db)



def test_transfer_discrepancy_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, line = discrepancy_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (line["item_id"],),
    )
    item = {
        "id": line["item_id"],
        "company_id": discrepancy["company_id"],
        "stock_method": "standard",
        "base_unit": "pcs",
    }
    add_entity(db, "inventory_item", item)
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_transfer_discrepancy_documents(
            db, changed_entity_type="inventory_item"
        )



def test_transfer_discrepancy_rejects_item_from_another_company():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, line = discrepancy_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (line["item_id"],),
    )
    add_entity(db, "inventory_item", {
        "id": line["item_id"],
        "company_id": uid(),
        "stock_method": "standard",
        "base_unit": "drum",
    })
    with pytest.raises(
        CrossDocumentValidationError,
        match="line item belongs to a different company",
    ):
        validate_transfer_discrepancy_documents(db)



def test_transfer_revalidates_when_inventory_item_metadata_changes():
    from camp_replica.cross_document_validation import validate_stock_transfer_documents
    db, transfer, *_ = transfer_fixture()
    item_id = transfer["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": transfer["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_stock_transfer_documents(db, changed_entity_type="inventory_item")


def test_transfer_receipt_full_empty_item_requires_whole_quantity():
    from camp_replica.cross_document_validation import validate_stock_transfer_documents
    db, _, receipt, *_ = transfer_fixture()
    receipt["lines"][0]["quantity_received"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity",
    ):
        validate_stock_transfer_documents(db)



def test_transfer_full_empty_item_requires_whole_dispatched_quantity():
    from camp_replica.cross_document_validation import validate_stock_transfer_documents
    db, transfer, *_ = transfer_fixture()
    transfer["lines"][0]["quantity_dispatched"] = "4.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_transfer_documents(db)



def test_transfer_rejects_duplicate_item_stock_buckets():
    db, transfer, _, _ = transfer_fixture()
    duplicate = dict(transfer["lines"][0])
    duplicate.update({"id": uid(), "line_number": 2, "quantity_dispatched": "1.000"})
    transfer["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an item stock bucket",
    ):
        validate_stock_transfer_documents(db)


def test_transfer_rejects_duplicate_line_numbers():
    db, transfer, _, _ = transfer_fixture()
    duplicate = dict(transfer["lines"][0])
    duplicate.update({"id": uid(), "line_number": 1, "item_id": uid()})
    transfer["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_transfer_rejects_invalid_line_numbers(line_number):
    db, transfer, _, _ = transfer_fixture()
    transfer["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_stock_transfer_documents(db)

@pytest.mark.parametrize(
    "quantity",
    ["0", "-1", "NaN", "Infinity", "-Infinity", "not-a-number", None],
)
def test_transfer_rejects_invalid_dispatched_quantities(quantity):
    db, transfer, *_ = transfer_fixture()
    transfer["lines"][0]["quantity_dispatched"] = quantity
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid dispatched quantity|invalid quantity, unit or stock condition",
    ):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("unit", ["", "   ", None, 7])
def test_transfer_rejects_empty_or_invalid_line_units(unit):
    db, transfer, *_ = transfer_fixture()
    transfer["lines"][0]["unit"] = unit
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid quantity, unit or stock condition",
    ):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("condition", ["", "unknown", None, "returned"])
def test_transfer_rejects_invalid_line_stock_conditions(condition):
    db, transfer, *_ = transfer_fixture()
    transfer["lines"][0]["stock_condition"] = condition
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid quantity, unit or stock condition",
    ):
        validate_stock_transfer_documents(db)


@pytest.mark.parametrize("container_state", ["sealed", "", "damaged"])
def test_transfer_rejects_invalid_line_container_states(container_state):
    db, transfer, *_ = transfer_fixture()
    transfer["lines"][0]["container_state"] = container_state
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer' AND entity_id=?",
        (json.dumps(transfer), transfer["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid quantity, unit or stock condition",
    ):
        validate_stock_transfer_documents(db)

@pytest.mark.parametrize("code", ["tr-loss-001", "Tr-Loss-001", None, 7])
def test_transfer_discrepancy_rejects_invalid_codes(code):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy["discrepancy_code"] = code
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid discrepancy code"):
        validate_transfer_discrepancy_documents(db)


@pytest.mark.parametrize(
    "field",
    ["reported_at", "reported_by_employee_id"],
)
def test_transfer_discrepancy_requires_reporting_evidence(field):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy[field] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="incomplete reporting evidence"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_rejects_duplicate_company_codes():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, _ = discrepancy_fixture()
    duplicate = {
        "id": uid(), "company_id": transfer["company_id"],
        "transfer_id": transfer["id"], "status": "draft",
        "discrepancy_code": discrepancy["discrepancy_code"],
        "reported_at": "2026-12-16T00:02:00+00:00",
        "reported_by_employee_id": uid(), "created_by_user_id": uid(),
        "reason_code": "missing", "reason_details": "Another missing item report.",
        "lines": [],
    }
    add_entity(db, "inventory_stock_transfer_discrepancy", duplicate)
    with pytest.raises(CrossDocumentValidationError, match="duplicates discrepancy code"):
        validate_transfer_discrepancy_documents(db)



@pytest.mark.parametrize(
    ("status", "reviewed_at", "posted_at", "cancelled_at"),
    [
        ("draft", None, None, None),
        ("reviewed", "2026-12-16T00:00:00+00:00", None, None),
        ("posted", "2026-12-16T00:00:00+00:00", "2026-12-16T00:01:00+00:00", None),
        ("cancelled", None, None, "2026-12-16T00:02:00+00:00"),
        ("cancelled", "2026-12-16T00:00:00+00:00", None, "2026-12-16T00:02:00+00:00"),
    ],
)
def test_discrepancy_lifecycle_accepts_only_safe_projected_evidence(
    status, reviewed_at, posted_at, cancelled_at
):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy.update({
        "status": status,
        "reviewed_at": reviewed_at,
        "posted_at": posted_at,
        "cancelled_at": cancelled_at,
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    validate_transfer_discrepancy_documents(db)


@pytest.mark.parametrize(
    ("status", "reviewed_at", "posted_at", "cancelled_at"),
    [
        ("draft", "2026-12-16T00:00:00+00:00", None, None),
        ("reviewed", None, None, None),
        ("reviewed", "2026-12-16T00:00:00+00:00", "2026-12-16T00:01:00+00:00", None),
        ("posted", None, "2026-12-16T00:01:00+00:00", None),
        ("posted", "2026-12-16T00:00:00+00:00", "2026-12-16T00:01:00+00:00", "2026-12-16T00:02:00+00:00"),
        ("cancelled", None, "2026-12-16T00:01:00+00:00", "2026-12-16T00:02:00+00:00"),
    ],
)
def test_discrepancy_lifecycle_rejects_inconsistent_projected_timestamps(
    status, reviewed_at, posted_at, cancelled_at
):
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, _, discrepancy, _ = discrepancy_fixture()
    discrepancy.update({
        "status": status,
        "reviewed_at": reviewed_at,
        "posted_at": posted_at,
        "cancelled_at": cancelled_at,
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transfer_discrepancy' AND entity_id=?",
        (json.dumps(discrepancy), discrepancy["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_transfer_discrepancy_documents(db)


def test_transfer_discrepancy_checks_company_code_when_transfer_is_pending():
    from camp_replica.cross_document_validation import validate_transfer_discrepancy_documents
    db, transfer, discrepancy, _ = discrepancy_fixture()
    pending = {
        "id": uid(), "company_id": transfer["company_id"],
        "transfer_id": uid(), "status": "draft",
        "discrepancy_code": discrepancy["discrepancy_code"],
        "reported_at": "2026-12-16T00:03:00+00:00",
        "reported_by_employee_id": uid(), "created_by_user_id": uid(),
        "reason_code": "missing", "reason_details": "Pending transfer report.",
        "lines": [],
    }
    add_entity(db, "inventory_stock_transfer_discrepancy", pending)
    with pytest.raises(CrossDocumentValidationError, match="duplicates discrepancy code"):
        validate_transfer_discrepancy_documents(db)

