import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_return_documents,
)


def uid():
    return str(uuid.uuid4())


def put_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def put_line_target(db, entity_type, line_id, root_id, company_id, item_id):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, 'lines[].id', ?, ?, ?)",
        (entity_type, line_id, root_id, company_id, item_id),
    )


def fixture():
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
    """)
    company, item, issue_id, issue_tx_id, issue_line_id = [uid() for _ in range(5)]
    return_id, return_tx_id, return_line_id, return_movement_id = [uid() for _ in range(4)]
    issue_tx = {
        "id": issue_tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": issue_line_id, "movement_type": "issue", "item_id": item,
            "unit": "pcs", "quantity": "2.000",
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": issue_tx_id,
        "status": "acknowledged",
    }
    return_line = {
        "id": return_line_id, "item_id": item,
        "original_issue_transaction_line_id": issue_line_id,
        "quantity_returned": "1.000", "unit": "pcs",
        "return_condition": "usable", "stock_condition": "available",
        "container_state": None,
    }
    return_doc = {
        "id": return_id, "company_id": company, "original_issue_id": issue_id,
        "stock_transaction_id": return_tx_id, "location_id": uid(),
        "status": "posted", "posted_at": "2026-12-16T00:00:00+00:00",
        "acknowledged_at": None, "lines": [return_line],
    }
    item_payload = {
        "id": item, "company_id": company,
        "stock_method": "standard", "base_unit": "pcs",
    }
    return_tx = {
        "id": return_tx_id, "company_id": company, "transaction_type": "return",
        "status": "posted", "lines": [{
            "id": return_movement_id, "movement_type": "return", "item_id": item,
            "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_location_id": None,
            "to_location_id": return_doc["location_id"], "return_line_id": return_line_id,
        }],
    }
    for entity_type, payload in (
        ("inventory_item", item_payload),
        ("inventory_stock_transaction", issue_tx),
        ("inventory_stock_transaction", return_tx),
        ("inventory_stock_issue", issue),
        ("inventory_stock_return", return_doc),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_transaction", issue_line_id, issue_tx_id, company, item)
    put_line_target(db, "inventory_stock_return", return_line_id, return_id, company, item)
    return db, issue_tx, return_doc, return_tx, return_line


def test_valid_posted_return_matches_original_issue_and_return_movement():
    db, *_ = fixture()
    validate_stock_return_documents(db)


def test_posted_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_and_location_links():
    db, _, return_doc, _, _ = fixture()
    return_doc["original_issue_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its original issue or receiving-location link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_unknown_lifecycle_status():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_return_documents(db)


def test_posted_stock_return_requires_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_requires_acknowledgement_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_draft_stock_return_rejects_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = "2026-12-16T00:00:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_invalid_condition_disposition():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["return_condition"] = "damaged"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity, unit or condition disposition"):
        validate_stock_return_documents(db)


def test_stock_return_requires_at_least_one_line():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no return lines"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_with_complete_timestamps_is_valid():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    validate_stock_return_documents(db)


def test_draft_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = None
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_duplicate_original_issue_movement_lines():
    db, _, return_doc, _, return_line = fixture()
    duplicate = dict(return_line)
    duplicate["id"] = uid()
    return_doc["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an original issue movement line",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_transaction_link():
    db, issue_tx, _, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue'"
    ).fetchone()
    issue = json.loads(row[0])
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (issue_tx["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_from_another_company():
    db, _, return_doc, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (return_doc["original_issue_id"],),
    ).fetchone()
    issue = json.loads(row[0])
    issue["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="original issue belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_transaction_from_another_company():
    db, issue_tx, _, _, _ = fixture()
    issue_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(issue_tx), issue_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_return_transaction_from_another_company():
    db, _, _, return_tx, _ = fixture()
    return_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Stock return .* transaction belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_line_owned_by_another_transaction():
    db, issue_tx, return_doc, _, _ = fixture()
    other_tx_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transaction' AND target_id=?",
        (other_tx_id, issue_tx["lines"][0]["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="outside its original issue"):
        validate_stock_return_documents(db)


def test_stock_return_line_cannot_exceed_original_issue_quantity():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["quantity_returned"] = "2.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exceeds or disagrees with its original issue movement"):
        validate_stock_return_documents(db)


def test_return_rejects_movement_quantity_that_disagrees_with_return_line():
    db, _, _, return_tx, _ = fixture()
    return_tx["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its return line"):
        validate_stock_return_documents(db)


def test_return_rejects_transaction_linked_to_wrong_transaction_type():
    db, _, _, return_tx, _ = fixture()
    return_tx["transaction_type"] = "receipt"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-return transaction"):
        validate_stock_return_documents(db)


def test_pending_return_line_target_is_not_treated_as_a_contradiction():
    db, _, return_doc, return_tx, return_line = fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_return' AND target_id=?",
        (return_line["id"],),
    )
    db.execute("""
        CREATE TABLE replica_reference_links (
            source_entity_type TEXT, source_entity_id TEXT, source_path TEXT,
            source_occurrence_id TEXT, status TEXT
        )
    """)
    db.execute(
        "INSERT INTO replica_reference_links VALUES "
        "('inventory_stock_transaction', ?, 'lines[].return_line_id', ?, 'pending')",
        (return_tx["id"], return_tx["lines"][0]["id"]),
    )
    validate_stock_return_documents(db)


def reclassification_fixture():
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
    company, item, record_id, transaction_id, line_id, movement_id, location_id = [
        uid() for _ in range(7)
    ]
    source_line = {
        "id": line_id, "item_id": item, "quantity": "1.000", "unit": "drum",
        "from_container_state": "full", "to_container_state": "empty",
    }
    record = {
        "id": record_id, "company_id": company, "location_id": location_id,
        "status": "posted", "reviewed_at": "2026-01-01T10:00:00+00:00",
        "posted_at": "2026-01-01T10:05:00+00:00",
        "posted_transaction_id": transaction_id, "lines": [source_line],
    }
    transaction = {
        "id": transaction_id, "company_id": company,
        "transaction_type": "container_reclassification", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "container_reclassify",
            "item_id": item, "quantity": "1.000", "unit": "drum",
            "from_location_id": location_id, "to_location_id": location_id,
            "stock_condition": "available", "from_container_state": "full",
            "to_container_state": "empty",
            "container_reclassification_line_id": line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
        }],
    }
    put_entity(db, "inventory_container_reclassification", record)
    put_entity(db, "inventory_stock_transaction", transaction)
    put_line_target(db, "inventory_container_reclassification", line_id, record_id, company, item)
    return db, record, transaction, source_line


def test_valid_container_reclassification_matches_exact_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, *_ = reclassification_fixture()
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_item_lines_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats an item"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid(), item_id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_invalid_lifecycle_status():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "complete"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_posted_transaction_before_document_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "reviewed"
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="linked to a posted ledger transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_transaction_type():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["transaction_type"] = "adjustment"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-reclassification transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_validates_item_metadata_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_accepts_valid_full_empty_item_metadata():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_full_empty_state_transition():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": uid(),
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_base_unit_mismatch():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "litre",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_fractional_container_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="whole quantity"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_revalidates_when_item_arrives_later():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db, changed_entity_type="inventory_item")


def test_container_reclassification_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["to_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_missing_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one movement"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_defers_pending_source_line_then_resolves():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, transaction, line = reclassification_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_container_reclassification'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].container_reclassification_line_id", transaction["lines"][0]["id"]),
    )
    validate_container_reclassification_documents(db)
    put_line_target(db, "inventory_container_reclassification", line["id"], record["id"],
                    record["company_id"], line["item_id"])
    validate_container_reclassification_documents(db)



def source_document_fixture():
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
    company, item, location, receipt_id, receipt_tx_id, receipt_line_id, receipt_move_id = [
        uid() for _ in range(7)
    ]
    receipt_line = {
        "id": receipt_line_id, "line_number": 1, "item_id": item, "quantity_received": "3.000",
        "quantity_accepted": "2.000", "quantity_rejected": "1.000",
        "unit": "pcs", "stock_condition": "available", "container_state": None,
    }
    receipt = {
        "id": receipt_id, "company_id": company, "location_id": location,
        "status": "posted", "stock_transaction_id": receipt_tx_id,
        "posted_at": "2026-12-16T00:01:00+00:00",
        "lines": [receipt_line],
    }
    receipt_tx = {
        "id": receipt_tx_id, "company_id": company,
        "transaction_type": "receipt", "status": "posted",
        "lines": [{
            "id": receipt_move_id, "movement_type": "receipt", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_container_state": None,
            "from_location_id": None, "to_location_id": location,
            "goods_receipt_line_id": receipt_line_id,
            "tool_asset_id": None, "stock_request_line_id": None,
            "reservation_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    count_id, count_tx_id, count_line_id, count_move_id = [uid() for _ in range(4)]
    count_line = {
        "id": count_line_id, "line_number": 1, "item_id": item, "system_quantity": "5.000",
        "counted_quantity": "7.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
    }
    count = {
        "id": count_id, "company_id": company, "location_id": location,
        "status": "posted", "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": count_tx_id,
        "lines": [count_line],
    }
    count_tx = {
        "id": count_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": count_move_id, "movement_type": "adjustment_in",
            "item_id": item, "quantity": "2.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": None,
            "to_location_id": location, "from_container_state": None,
            "to_container_state": None, "stock_count_line_id": count_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    adjustment_id, adjustment_tx_id, adjustment_line_id, adjustment_move_id = [uid() for _ in range(4)]
    adjustment_line = {
        "id": adjustment_line_id, "line_number": 1, "item_id": item, "direction": "decrease",
        "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
        "container_state": None,
    }
    adjustment = {
        "id": adjustment_id, "company_id": company, "location_id": location,
        "status": "posted", "reason_code": "loss",
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": adjustment_tx_id,
        "lines": [adjustment_line],
    }
    adjustment_tx = {
        "id": adjustment_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": adjustment_move_id, "movement_type": "adjustment_out",
            "item_id": item, "quantity": "1.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": location,
            "to_location_id": None, "from_container_state": None,
            "to_container_state": None, "stock_adjustment_line_id": adjustment_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_goods_receipt", receipt),
        ("inventory_stock_transaction", receipt_tx),
        ("inventory_stock_count", count),
        ("inventory_stock_transaction", count_tx),
        ("inventory_stock_adjustment", adjustment),
        ("inventory_stock_transaction", adjustment_tx),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_goods_receipt", receipt_line_id, receipt_id, company, item)
    put_line_target(db, "inventory_stock_count", count_line_id, count_id, company, item)
    put_line_target(db, "inventory_stock_adjustment", adjustment_line_id, adjustment_id, company, item)
    return db, receipt, receipt_tx, count, count_tx, adjustment, adjustment_tx


def test_valid_receipt_count_and_adjustment_movements_match_source_documents():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_ = source_document_fixture()
    validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    duplicate = {**receipt["lines"][0], "id": uid()}
    receipt["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_goods_receipt_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_movement_quantity_not_equal_to_accepted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "3.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="accepted source line"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_inconsistent_received_accepted_and_rejected_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_rejected"] = "0.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not reconcile received, accepted and rejected quantities",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_defers_pending_line_reference():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    line_id = receipt["lines"][0]["id"]
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_goods_receipt'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].goods_receipt_line_id", transaction["lines"][0]["id"]),
    )
    validate_receipt_count_adjustment_documents(db)
    put_line_target(db, "inventory_goods_receipt", line_id, receipt["id"],
                    receipt["company_id"], receipt["lines"][0]["item_id"])
    validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_allows_zero_variance_without_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = count["lines"][0]["system_quantity"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_movement_for_wrong_variance_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "1.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-zero variance"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_movement_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["movement_type"] = "adjustment_in"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["from_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_non_finite_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_received"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="contains an invalid quantity"):
        validate_receipt_count_adjustment_documents(db)


def stock_request_issue_fixture():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents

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
    company, item, request_id, request_line_id, reservation_id, issue_id, tx_id, movement_id, location_id = [
        uid() for _ in range(9)
    ]
    request_line = {
        "id": request_line_id, "item_id": item,
        "quantity_requested": "5.000", "quantity_approved": "5.000",
        "unit": "pcs", "container_state": None,
    }
    stock_request = {
        "id": request_id, "company_id": company, "status": "approved",
        "project_id": None, "approved_at": "2026-12-16T00:00:00+00:00",
        "lines": [request_line],
    }
    reservation = {
        "id": reservation_id, "company_id": company,
        "request_line_id": request_line_id, "item_id": item,
        "location_id": location_id, "project_id": None,
        "quantity_reserved": "2.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
        "status": "active",
    }
    issue = {
        "id": issue_id, "company_id": company, "request_id": request_id,
        "location_id": location_id, "stock_transaction_id": tx_id,
        "status": "posted",
    }
    transaction = {
        "id": tx_id, "company_id": company,
        "transaction_type": "issue", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "issue", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "from_location_id": location_id, "to_location_id": None,
            "from_container_state": None, "to_container_state": None,
            "stock_request_line_id": request_line_id,
            "reservation_id": reservation_id, "tool_asset_id": None,
            "goods_receipt_line_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_stock_request", stock_request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_request", request_line_id,
                    request_id, company, item)
    db.execute(
        "INSERT INTO replica_reference_targets VALUES "
        "('inventory_stock_reservation', ?, 'id', ?, ?, ?)",
        (reservation_id, reservation_id, company, item),
    )
    return db, stock_request, reservation, issue, transaction, request_line


def test_valid_stock_request_reservation_and_issue_relationships():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, *_ = stock_request_issue_fixture()
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["status"] = "awaiting_magic"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_decided_stock_request_requires_approval_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no approval timestamp"):
        validate_stock_request_issue_documents(db)


def test_stock_request_line_rejects_approved_quantity_above_requested():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_approved"] = "5.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_released_stock_reservation_requires_release_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["status"] = "released"
    reservation["released_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no release timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, _, _ = stock_request_issue_fixture()
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_requires_request_and_location_links():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["request_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its request or issue-location link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid delivered lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_acknowledged_stock_issue_requires_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "acknowledged"
    issue["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no acknowledgement timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_rejects_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="acknowledgement evidence"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_checks_request_company_before_transaction_delivery():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    # Keep the reservation internally consistent with the changed request so
    # this test reaches the issue/request company boundary before transaction
    # delivery is evaluated.
    reservation["company_id"] = request["company_id"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (transaction["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="request from another company"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_unapproved_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, _, *_ = stock_request_issue_fixture()
    request["status"] = "draft"
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="request that was not approved"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_at_least_one_ledger_movement():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no ledger movement lines"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_request_from_another_company():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_allows_multiple_quantity_one_tool_movements_within_limits():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_approved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "3.000"
    first["reservation_id"] = None
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "3.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed the approved quantity"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_reservation_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.500"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.500"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_linked_to_another_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    other_request_id = uid()
    other_line_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_request' AND target_id=?",
        (other_request_id, transaction["lines"][0]["stock_request_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another stock request"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_reservation_at_another_location():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, _, _, _ = stock_request_issue_fixture()
    reservation["location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_defers_pending_request_line_reference():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, line = stock_request_issue_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_request'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_reservation", reservation["id"], "request_line_id", "root"),
    )
    tx = json.loads(db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction'"
    ).fetchone()[0])
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", tx["id"],
         "lines[].stock_request_line_id", tx["lines"][0]["id"]),
    )
    validate_stock_request_issue_documents(db)
    put_line_target(db, "inventory_stock_request", line["id"], request["id"],
                    request["company_id"], line["item_id"])
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_non_finite_requested_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_requested"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_infinite_reserved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["quantity_reserved"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its approved request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_non_finite_movement_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_tool_asset_movement_above_one_unit():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["tool_asset_id"] = uid()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one unit"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_duplicate_tool_asset_movements():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    first["tool_asset_id"] = uid()
    second = dict(first)
    second["id"] = uid()
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a tool asset"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_without_request_line_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["stock_request_line_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="without its request-line link"):
        validate_stock_request_issue_documents(db)



def test_stock_count_treats_numerically_equal_quantities_as_zero_variance():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["system_quantity"] = "5"
    count["lines"][0]["counted_quantity"] = "5.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_quantity_even_without_variance_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_negative_system_or_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["system_quantity"] = "-0.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



@pytest.mark.parametrize("quantity", ["NaN", "Infinity", "0", "-1"])
def test_stock_adjustment_rejects_non_positive_or_non_finite_source_quantity(quantity):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["lines"][0]["quantity"] = quantity
    transaction["lines"][0]["quantity"] = quantity
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_adjustment_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_adjustment_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_adjustment_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize(
    ("reason_code", "direction"),
    [("found_stock", "decrease"), ("opening_balance", "decrease"),
     ("loss", "increase"), ("write_off", "increase")],
)
def test_stock_adjustment_rejects_reason_and_direction_conflict(reason_code, direction):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["reason_code"] = reason_code
    adjustment["lines"][0]["direction"] = direction
    transaction["lines"][0]["movement_type"] = (
        "adjustment_in" if direction == "increase" else "adjustment_out"
    )
    transaction["lines"][0]["from_location_id"] = (
        None if direction == "increase" else adjustment["location_id"]
    )
    transaction["lines"][0]["to_location_id"] = (
        adjustment["location_id"] if direction == "increase" else None
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_unposted_stock_adjustment_still_validates_reason_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "reviewed"
    adjustment["posted_transaction_id"] = None
    adjustment["posted_at"] = None
    adjustment["reason_code"] = "loss"
    adjustment["lines"][0]["direction"] = "increase"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_count_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_unposted_stock_count_rejects_posting_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_transaction_id"] = None
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_goods_receipt_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_cancelled_goods_receipt_rejects_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Unposted goods receipt"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_non_finite_expected_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_expected"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received, accepted and rejected quantities"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_unknown_stock_condition():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["stock_condition"] = "lost"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



def test_draft_stock_count_still_rejects_non_finite_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_validates_line_details_before_posting():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["stock_condition"] = "unknown"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_full_empty_stock_count_requires_whole_container_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, *_ = source_document_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (receipt["id"],),
    )
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (receipt_tx["id"],),
    )
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["unit"] = "drum"
    count["lines"][0]["system_quantity"] = "5.500"
    count["lines"][0]["counted_quantity"] = "6.000"
    count["lines"][0]["container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_full_empty_item_requires_whole_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    item_id = receipt["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": receipt["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    receipt["status"] = "draft"
    receipt["stock_transaction_id"] = None
    receipt["posted_at"] = None
    receipt["lines"][0].update({
        "unit": "drum", "container_state": "full",
        "quantity_received": "2.500", "quantity_accepted": "2.000",
        "quantity_rejected": "0.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_full_empty_item_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, count_tx, adjustment, _ = source_document_fixture()
    for entity_type, entity_id in (
        ("inventory_goods_receipt", receipt["id"]),
        ("inventory_stock_count", count["id"]),
        ("inventory_stock_transaction", receipt_tx["id"]),
        ("inventory_stock_transaction", count_tx["id"]),
    ):
        db.execute(
            "DELETE FROM replica_entities WHERE entity_type=? AND entity_id=?",
            (entity_type, entity_id),
        )
    item_id = adjustment["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": adjustment["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    adjustment["status"] = "draft"
    adjustment["reviewed_at"] = None
    adjustment["posted_at"] = None
    adjustment["posted_transaction_id"] = None
    adjustment["lines"][0].update({
        "unit": "drum", "container_state": "full", "quantity": "1.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_line_unit_that_differs_from_item_base_unit():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "quantity", "base_unit": "kg",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="item company or base unit"):
        validate_receipt_count_adjustment_documents(db)

def test_full_empty_stock_request_requires_state_and_whole_quantities():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": None})
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_reservation_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": "full"})
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "1.500",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_issue_requires_whole_movement_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    movement = transaction["lines"][0]
    movement.update({
        "quantity": "0.500", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)

def test_stock_request_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    put_entity(db, "inventory_item", {
        "id": request["lines"][0]["item_id"],
        "company_id": request["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_stock_request_issue_documents(db, changed_entity_type="inventory_item")

def test_valid_full_empty_stock_request_reservation_and_issue_use_whole_containers():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    transaction["lines"][0].update({
        "quantity": "2.000", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    validate_stock_request_issue_documents(db)

def test_goods_receipt_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    put_entity(db, "inventory_item", {
        "id": receipt["lines"][0]["item_id"],
        "company_id": receipt["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_receipt_count_adjustment_documents(
            db, changed_entity_type="inventory_item"
        )



def test_stock_return_rejects_item_from_another_company():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": uid(),
        "stock_method": "standard", "base_unit": "pcs",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_item_base_unit_mismatch():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_fractional_full_empty_container_quantity():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_full_empty_item_requires_container_state():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_revalidates_when_inventory_item_arrives_later():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (item_id,),
    )
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    }
    put_entity(db, "inventory_item", item)
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_stock_return_documents(db, changed_entity_type="inventory_item")


def test_stock_return_accepts_whole_full_empty_container_quantity():
    db, _, return_doc, return_tx, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.000"
    return_tx["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    validate_stock_return_documents(db)


def test_stock_count_rejects_duplicate_item_condition_container_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_return_documents,
)


def uid():
    return str(uuid.uuid4())


def put_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def put_line_target(db, entity_type, line_id, root_id, company_id, item_id):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, 'lines[].id', ?, ?, ?)",
        (entity_type, line_id, root_id, company_id, item_id),
    )


def fixture():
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
    """)
    company, item, issue_id, issue_tx_id, issue_line_id = [uid() for _ in range(5)]
    return_id, return_tx_id, return_line_id, return_movement_id = [uid() for _ in range(4)]
    issue_tx = {
        "id": issue_tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": issue_line_id, "movement_type": "issue", "item_id": item,
            "unit": "pcs", "quantity": "2.000",
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": issue_tx_id,
        "status": "acknowledged",
    }
    return_line = {
        "id": return_line_id, "item_id": item,
        "original_issue_transaction_line_id": issue_line_id,
        "quantity_returned": "1.000", "unit": "pcs",
        "return_condition": "usable", "stock_condition": "available",
        "container_state": None,
    }
    return_doc = {
        "id": return_id, "company_id": company, "original_issue_id": issue_id,
        "stock_transaction_id": return_tx_id, "location_id": uid(),
        "status": "posted", "posted_at": "2026-12-16T00:00:00+00:00",
        "acknowledged_at": None, "lines": [return_line],
    }
    item_payload = {
        "id": item, "company_id": company,
        "stock_method": "standard", "base_unit": "pcs",
    }
    return_tx = {
        "id": return_tx_id, "company_id": company, "transaction_type": "return",
        "status": "posted", "lines": [{
            "id": return_movement_id, "movement_type": "return", "item_id": item,
            "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_location_id": None,
            "to_location_id": return_doc["location_id"], "return_line_id": return_line_id,
        }],
    }
    for entity_type, payload in (
        ("inventory_item", item_payload),
        ("inventory_stock_transaction", issue_tx),
        ("inventory_stock_transaction", return_tx),
        ("inventory_stock_issue", issue),
        ("inventory_stock_return", return_doc),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_transaction", issue_line_id, issue_tx_id, company, item)
    put_line_target(db, "inventory_stock_return", return_line_id, return_id, company, item)
    return db, issue_tx, return_doc, return_tx, return_line


def test_valid_posted_return_matches_original_issue_and_return_movement():
    db, *_ = fixture()
    validate_stock_return_documents(db)


def test_posted_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_and_location_links():
    db, _, return_doc, _, _ = fixture()
    return_doc["original_issue_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its original issue or receiving-location link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_unknown_lifecycle_status():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_return_documents(db)


def test_posted_stock_return_requires_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_requires_acknowledgement_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_draft_stock_return_rejects_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = "2026-12-16T00:00:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_invalid_condition_disposition():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["return_condition"] = "damaged"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity, unit or condition disposition"):
        validate_stock_return_documents(db)


def test_stock_return_requires_at_least_one_line():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no return lines"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_with_complete_timestamps_is_valid():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    validate_stock_return_documents(db)


def test_draft_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = None
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_duplicate_original_issue_movement_lines():
    db, _, return_doc, _, return_line = fixture()
    duplicate = dict(return_line)
    duplicate["id"] = uid()
    return_doc["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an original issue movement line",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_transaction_link():
    db, issue_tx, _, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue'"
    ).fetchone()
    issue = json.loads(row[0])
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (issue_tx["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_from_another_company():
    db, _, return_doc, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (return_doc["original_issue_id"],),
    ).fetchone()
    issue = json.loads(row[0])
    issue["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="original issue belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_transaction_from_another_company():
    db, issue_tx, _, _, _ = fixture()
    issue_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(issue_tx), issue_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_return_transaction_from_another_company():
    db, _, _, return_tx, _ = fixture()
    return_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Stock return .* transaction belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_line_owned_by_another_transaction():
    db, issue_tx, return_doc, _, _ = fixture()
    other_tx_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transaction' AND target_id=?",
        (other_tx_id, issue_tx["lines"][0]["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="outside its original issue"):
        validate_stock_return_documents(db)


def test_stock_return_line_cannot_exceed_original_issue_quantity():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["quantity_returned"] = "2.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exceeds or disagrees with its original issue movement"):
        validate_stock_return_documents(db)


def test_return_rejects_movement_quantity_that_disagrees_with_return_line():
    db, _, _, return_tx, _ = fixture()
    return_tx["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its return line"):
        validate_stock_return_documents(db)


def test_return_rejects_transaction_linked_to_wrong_transaction_type():
    db, _, _, return_tx, _ = fixture()
    return_tx["transaction_type"] = "receipt"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-return transaction"):
        validate_stock_return_documents(db)


def test_pending_return_line_target_is_not_treated_as_a_contradiction():
    db, _, return_doc, return_tx, return_line = fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_return' AND target_id=?",
        (return_line["id"],),
    )
    db.execute("""
        CREATE TABLE replica_reference_links (
            source_entity_type TEXT, source_entity_id TEXT, source_path TEXT,
            source_occurrence_id TEXT, status TEXT
        )
    """)
    db.execute(
        "INSERT INTO replica_reference_links VALUES "
        "('inventory_stock_transaction', ?, 'lines[].return_line_id', ?, 'pending')",
        (return_tx["id"], return_tx["lines"][0]["id"]),
    )
    validate_stock_return_documents(db)


def reclassification_fixture():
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
    company, item, record_id, transaction_id, line_id, movement_id, location_id = [
        uid() for _ in range(7)
    ]
    source_line = {
        "id": line_id, "item_id": item, "quantity": "1.000", "unit": "drum",
        "from_container_state": "full", "to_container_state": "empty",
    }
    record = {
        "id": record_id, "company_id": company, "location_id": location_id,
        "status": "posted", "reviewed_at": "2026-01-01T10:00:00+00:00",
        "posted_at": "2026-01-01T10:05:00+00:00",
        "posted_transaction_id": transaction_id, "lines": [source_line],
    }
    transaction = {
        "id": transaction_id, "company_id": company,
        "transaction_type": "container_reclassification", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "container_reclassify",
            "item_id": item, "quantity": "1.000", "unit": "drum",
            "from_location_id": location_id, "to_location_id": location_id,
            "stock_condition": "available", "from_container_state": "full",
            "to_container_state": "empty",
            "container_reclassification_line_id": line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
        }],
    }
    put_entity(db, "inventory_container_reclassification", record)
    put_entity(db, "inventory_stock_transaction", transaction)
    put_line_target(db, "inventory_container_reclassification", line_id, record_id, company, item)
    return db, record, transaction, source_line


def test_valid_container_reclassification_matches_exact_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, *_ = reclassification_fixture()
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_item_lines_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats an item"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid(), item_id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_invalid_lifecycle_status():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "complete"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_posted_transaction_before_document_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "reviewed"
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="linked to a posted ledger transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_transaction_type():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["transaction_type"] = "adjustment"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-reclassification transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_validates_item_metadata_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_accepts_valid_full_empty_item_metadata():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_full_empty_state_transition():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": uid(),
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_base_unit_mismatch():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "litre",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_fractional_container_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="whole quantity"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_revalidates_when_item_arrives_later():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db, changed_entity_type="inventory_item")


def test_container_reclassification_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["to_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_missing_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one movement"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_defers_pending_source_line_then_resolves():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, transaction, line = reclassification_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_container_reclassification'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].container_reclassification_line_id", transaction["lines"][0]["id"]),
    )
    validate_container_reclassification_documents(db)
    put_line_target(db, "inventory_container_reclassification", line["id"], record["id"],
                    record["company_id"], line["item_id"])
    validate_container_reclassification_documents(db)



def source_document_fixture():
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
    company, item, location, receipt_id, receipt_tx_id, receipt_line_id, receipt_move_id = [
        uid() for _ in range(7)
    ]
    receipt_line = {
        "id": receipt_line_id, "line_number": 1, "item_id": item, "quantity_received": "3.000",
        "quantity_accepted": "2.000", "quantity_rejected": "1.000",
        "unit": "pcs", "stock_condition": "available", "container_state": None,
    }
    receipt = {
        "id": receipt_id, "company_id": company, "location_id": location,
        "status": "posted", "stock_transaction_id": receipt_tx_id,
        "posted_at": "2026-12-16T00:01:00+00:00",
        "lines": [receipt_line],
    }
    receipt_tx = {
        "id": receipt_tx_id, "company_id": company,
        "transaction_type": "receipt", "status": "posted",
        "lines": [{
            "id": receipt_move_id, "movement_type": "receipt", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_container_state": None,
            "from_location_id": None, "to_location_id": location,
            "goods_receipt_line_id": receipt_line_id,
            "tool_asset_id": None, "stock_request_line_id": None,
            "reservation_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    count_id, count_tx_id, count_line_id, count_move_id = [uid() for _ in range(4)]
    count_line = {
        "id": count_line_id, "line_number": 1, "item_id": item, "system_quantity": "5.000",
        "counted_quantity": "7.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
    }
    count = {
        "id": count_id, "company_id": company, "location_id": location,
        "status": "posted", "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": count_tx_id,
        "lines": [count_line],
    }
    count_tx = {
        "id": count_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": count_move_id, "movement_type": "adjustment_in",
            "item_id": item, "quantity": "2.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": None,
            "to_location_id": location, "from_container_state": None,
            "to_container_state": None, "stock_count_line_id": count_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    adjustment_id, adjustment_tx_id, adjustment_line_id, adjustment_move_id = [uid() for _ in range(4)]
    adjustment_line = {
        "id": adjustment_line_id, "line_number": 1, "item_id": item, "direction": "decrease",
        "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
        "container_state": None,
    }
    adjustment = {
        "id": adjustment_id, "company_id": company, "location_id": location,
        "status": "posted", "reason_code": "loss",
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": adjustment_tx_id,
        "lines": [adjustment_line],
    }
    adjustment_tx = {
        "id": adjustment_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": adjustment_move_id, "movement_type": "adjustment_out",
            "item_id": item, "quantity": "1.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": location,
            "to_location_id": None, "from_container_state": None,
            "to_container_state": None, "stock_adjustment_line_id": adjustment_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_goods_receipt", receipt),
        ("inventory_stock_transaction", receipt_tx),
        ("inventory_stock_count", count),
        ("inventory_stock_transaction", count_tx),
        ("inventory_stock_adjustment", adjustment),
        ("inventory_stock_transaction", adjustment_tx),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_goods_receipt", receipt_line_id, receipt_id, company, item)
    put_line_target(db, "inventory_stock_count", count_line_id, count_id, company, item)
    put_line_target(db, "inventory_stock_adjustment", adjustment_line_id, adjustment_id, company, item)
    return db, receipt, receipt_tx, count, count_tx, adjustment, adjustment_tx


def test_valid_receipt_count_and_adjustment_movements_match_source_documents():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_ = source_document_fixture()
    validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    duplicate = {**receipt["lines"][0], "id": uid()}
    receipt["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_goods_receipt_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_movement_quantity_not_equal_to_accepted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "3.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="accepted source line"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_inconsistent_received_accepted_and_rejected_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_rejected"] = "0.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not reconcile received, accepted and rejected quantities",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_defers_pending_line_reference():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    line_id = receipt["lines"][0]["id"]
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_goods_receipt'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].goods_receipt_line_id", transaction["lines"][0]["id"]),
    )
    validate_receipt_count_adjustment_documents(db)
    put_line_target(db, "inventory_goods_receipt", line_id, receipt["id"],
                    receipt["company_id"], receipt["lines"][0]["item_id"])
    validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_allows_zero_variance_without_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = count["lines"][0]["system_quantity"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_movement_for_wrong_variance_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "1.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-zero variance"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_movement_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["movement_type"] = "adjustment_in"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["from_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_non_finite_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_received"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="contains an invalid quantity"):
        validate_receipt_count_adjustment_documents(db)


def stock_request_issue_fixture():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents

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
    company, item, request_id, request_line_id, reservation_id, issue_id, tx_id, movement_id, location_id = [
        uid() for _ in range(9)
    ]
    request_line = {
        "id": request_line_id, "item_id": item,
        "quantity_requested": "5.000", "quantity_approved": "5.000",
        "unit": "pcs", "container_state": None,
    }
    stock_request = {
        "id": request_id, "company_id": company, "status": "approved",
        "project_id": None, "approved_at": "2026-12-16T00:00:00+00:00",
        "lines": [request_line],
    }
    reservation = {
        "id": reservation_id, "company_id": company,
        "request_line_id": request_line_id, "item_id": item,
        "location_id": location_id, "project_id": None,
        "quantity_reserved": "2.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
        "status": "active",
    }
    issue = {
        "id": issue_id, "company_id": company, "request_id": request_id,
        "location_id": location_id, "stock_transaction_id": tx_id,
        "status": "posted",
    }
    transaction = {
        "id": tx_id, "company_id": company,
        "transaction_type": "issue", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "issue", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "from_location_id": location_id, "to_location_id": None,
            "from_container_state": None, "to_container_state": None,
            "stock_request_line_id": request_line_id,
            "reservation_id": reservation_id, "tool_asset_id": None,
            "goods_receipt_line_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_stock_request", stock_request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_request", request_line_id,
                    request_id, company, item)
    db.execute(
        "INSERT INTO replica_reference_targets VALUES "
        "('inventory_stock_reservation', ?, 'id', ?, ?, ?)",
        (reservation_id, reservation_id, company, item),
    )
    return db, stock_request, reservation, issue, transaction, request_line


def test_valid_stock_request_reservation_and_issue_relationships():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, *_ = stock_request_issue_fixture()
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["status"] = "awaiting_magic"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_decided_stock_request_requires_approval_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no approval timestamp"):
        validate_stock_request_issue_documents(db)


def test_stock_request_line_rejects_approved_quantity_above_requested():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_approved"] = "5.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_released_stock_reservation_requires_release_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["status"] = "released"
    reservation["released_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no release timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, _, _ = stock_request_issue_fixture()
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_requires_request_and_location_links():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["request_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its request or issue-location link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid delivered lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_acknowledged_stock_issue_requires_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "acknowledged"
    issue["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no acknowledgement timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_rejects_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="acknowledgement evidence"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_checks_request_company_before_transaction_delivery():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    # Keep the reservation internally consistent with the changed request so
    # this test reaches the issue/request company boundary before transaction
    # delivery is evaluated.
    reservation["company_id"] = request["company_id"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (transaction["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="request from another company"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_unapproved_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, _, *_ = stock_request_issue_fixture()
    request["status"] = "draft"
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="request that was not approved"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_at_least_one_ledger_movement():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no ledger movement lines"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_request_from_another_company():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_allows_multiple_quantity_one_tool_movements_within_limits():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_approved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "3.000"
    first["reservation_id"] = None
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "3.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed the approved quantity"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_reservation_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.500"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.500"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_linked_to_another_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    other_request_id = uid()
    other_line_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_request' AND target_id=?",
        (other_request_id, transaction["lines"][0]["stock_request_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another stock request"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_reservation_at_another_location():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, _, _, _ = stock_request_issue_fixture()
    reservation["location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_defers_pending_request_line_reference():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, line = stock_request_issue_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_request'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_reservation", reservation["id"], "request_line_id", "root"),
    )
    tx = json.loads(db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction'"
    ).fetchone()[0])
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", tx["id"],
         "lines[].stock_request_line_id", tx["lines"][0]["id"]),
    )
    validate_stock_request_issue_documents(db)
    put_line_target(db, "inventory_stock_request", line["id"], request["id"],
                    request["company_id"], line["item_id"])
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_non_finite_requested_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_requested"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_infinite_reserved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["quantity_reserved"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its approved request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_non_finite_movement_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_tool_asset_movement_above_one_unit():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["tool_asset_id"] = uid()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one unit"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_duplicate_tool_asset_movements():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    first["tool_asset_id"] = uid()
    second = dict(first)
    second["id"] = uid()
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a tool asset"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_without_request_line_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["stock_request_line_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="without its request-line link"):
        validate_stock_request_issue_documents(db)



def test_stock_count_treats_numerically_equal_quantities_as_zero_variance():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["system_quantity"] = "5"
    count["lines"][0]["counted_quantity"] = "5.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_quantity_even_without_variance_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_negative_system_or_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["system_quantity"] = "-0.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



@pytest.mark.parametrize("quantity", ["NaN", "Infinity", "0", "-1"])
def test_stock_adjustment_rejects_non_positive_or_non_finite_source_quantity(quantity):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["lines"][0]["quantity"] = quantity
    transaction["lines"][0]["quantity"] = quantity
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_adjustment_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_adjustment_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_adjustment_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize(
    ("reason_code", "direction"),
    [("found_stock", "decrease"), ("opening_balance", "decrease"),
     ("loss", "increase"), ("write_off", "increase")],
)
def test_stock_adjustment_rejects_reason_and_direction_conflict(reason_code, direction):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["reason_code"] = reason_code
    adjustment["lines"][0]["direction"] = direction
    transaction["lines"][0]["movement_type"] = (
        "adjustment_in" if direction == "increase" else "adjustment_out"
    )
    transaction["lines"][0]["from_location_id"] = (
        None if direction == "increase" else adjustment["location_id"]
    )
    transaction["lines"][0]["to_location_id"] = (
        adjustment["location_id"] if direction == "increase" else None
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_unposted_stock_adjustment_still_validates_reason_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "reviewed"
    adjustment["posted_transaction_id"] = None
    adjustment["posted_at"] = None
    adjustment["reason_code"] = "loss"
    adjustment["lines"][0]["direction"] = "increase"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_count_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_unposted_stock_count_rejects_posting_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_transaction_id"] = None
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_goods_receipt_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_cancelled_goods_receipt_rejects_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Unposted goods receipt"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_non_finite_expected_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_expected"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received, accepted and rejected quantities"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_unknown_stock_condition():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["stock_condition"] = "lost"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



def test_draft_stock_count_still_rejects_non_finite_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_validates_line_details_before_posting():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["stock_condition"] = "unknown"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_full_empty_stock_count_requires_whole_container_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, *_ = source_document_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (receipt["id"],),
    )
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (receipt_tx["id"],),
    )
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["unit"] = "drum"
    count["lines"][0]["system_quantity"] = "5.500"
    count["lines"][0]["counted_quantity"] = "6.000"
    count["lines"][0]["container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_full_empty_item_requires_whole_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    item_id = receipt["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": receipt["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    receipt["status"] = "draft"
    receipt["stock_transaction_id"] = None
    receipt["posted_at"] = None
    receipt["lines"][0].update({
        "unit": "drum", "container_state": "full",
        "quantity_received": "2.500", "quantity_accepted": "2.000",
        "quantity_rejected": "0.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_full_empty_item_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, count_tx, adjustment, _ = source_document_fixture()
    for entity_type, entity_id in (
        ("inventory_goods_receipt", receipt["id"]),
        ("inventory_stock_count", count["id"]),
        ("inventory_stock_transaction", receipt_tx["id"]),
        ("inventory_stock_transaction", count_tx["id"]),
    ):
        db.execute(
            "DELETE FROM replica_entities WHERE entity_type=? AND entity_id=?",
            (entity_type, entity_id),
        )
    item_id = adjustment["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": adjustment["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    adjustment["status"] = "draft"
    adjustment["reviewed_at"] = None
    adjustment["posted_at"] = None
    adjustment["posted_transaction_id"] = None
    adjustment["lines"][0].update({
        "unit": "drum", "container_state": "full", "quantity": "1.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_line_unit_that_differs_from_item_base_unit():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "quantity", "base_unit": "kg",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="item company or base unit"):
        validate_receipt_count_adjustment_documents(db)

def test_full_empty_stock_request_requires_state_and_whole_quantities():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": None})
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_reservation_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": "full"})
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "1.500",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_issue_requires_whole_movement_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    movement = transaction["lines"][0]
    movement.update({
        "quantity": "0.500", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)

def test_stock_request_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    put_entity(db, "inventory_item", {
        "id": request["lines"][0]["item_id"],
        "company_id": request["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_stock_request_issue_documents(db, changed_entity_type="inventory_item")

def test_valid_full_empty_stock_request_reservation_and_issue_use_whole_containers():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    transaction["lines"][0].update({
        "quantity": "2.000", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    validate_stock_request_issue_documents(db)

def test_goods_receipt_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    put_entity(db, "inventory_item", {
        "id": receipt["lines"][0]["item_id"],
        "company_id": receipt["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_receipt_count_adjustment_documents(
            db, changed_entity_type="inventory_item"
        )



def test_stock_return_rejects_item_from_another_company():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": uid(),
        "stock_method": "standard", "base_unit": "pcs",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_item_base_unit_mismatch():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_fractional_full_empty_container_quantity():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_full_empty_item_requires_container_state():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_revalidates_when_inventory_item_arrives_later():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (item_id,),
    )
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    }
    put_entity(db, "inventory_item", item)
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_stock_return_documents(db, changed_entity_type="inventory_item")


def test_stock_return_accepts_whole_full_empty_container_quantity():
    db, _, return_doc, return_tx, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.000"
    return_tx["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    validate_stock_return_documents(db)


def test_stock_count_rejects_duplicate_item_condition_container_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    duplicate["line_number"] = count["lines"][0]["line_number"] + 1

    count["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an item condition/container bucket",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    duplicate["line_number"] = count["lines"][0]["line_number"]
    duplicate["item_id"] = uid()
    count["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_stock_count_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_duplicate_item_direction_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    duplicate = dict(adjustment["lines"][0])
    duplicate["id"] = uid()
    import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_return_documents,
)


def uid():
    return str(uuid.uuid4())


def put_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def put_line_target(db, entity_type, line_id, root_id, company_id, item_id):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, 'lines[].id', ?, ?, ?)",
        (entity_type, line_id, root_id, company_id, item_id),
    )


def fixture():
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
    """)
    company, item, issue_id, issue_tx_id, issue_line_id = [uid() for _ in range(5)]
    return_id, return_tx_id, return_line_id, return_movement_id = [uid() for _ in range(4)]
    issue_tx = {
        "id": issue_tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": issue_line_id, "movement_type": "issue", "item_id": item,
            "unit": "pcs", "quantity": "2.000",
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": issue_tx_id,
        "status": "acknowledged",
    }
    return_line = {
        "id": return_line_id, "item_id": item,
        "original_issue_transaction_line_id": issue_line_id,
        "quantity_returned": "1.000", "unit": "pcs",
        "return_condition": "usable", "stock_condition": "available",
        "container_state": None,
    }
    return_doc = {
        "id": return_id, "company_id": company, "original_issue_id": issue_id,
        "stock_transaction_id": return_tx_id, "location_id": uid(),
        "status": "posted", "posted_at": "2026-12-16T00:00:00+00:00",
        "acknowledged_at": None, "lines": [return_line],
    }
    item_payload = {
        "id": item, "company_id": company,
        "stock_method": "standard", "base_unit": "pcs",
    }
    return_tx = {
        "id": return_tx_id, "company_id": company, "transaction_type": "return",
        "status": "posted", "lines": [{
            "id": return_movement_id, "movement_type": "return", "item_id": item,
            "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_location_id": None,
            "to_location_id": return_doc["location_id"], "return_line_id": return_line_id,
        }],
    }
    for entity_type, payload in (
        ("inventory_item", item_payload),
        ("inventory_stock_transaction", issue_tx),
        ("inventory_stock_transaction", return_tx),
        ("inventory_stock_issue", issue),
        ("inventory_stock_return", return_doc),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_transaction", issue_line_id, issue_tx_id, company, item)
    put_line_target(db, "inventory_stock_return", return_line_id, return_id, company, item)
    return db, issue_tx, return_doc, return_tx, return_line


def test_valid_posted_return_matches_original_issue_and_return_movement():
    db, *_ = fixture()
    validate_stock_return_documents(db)


def test_posted_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_and_location_links():
    db, _, return_doc, _, _ = fixture()
    return_doc["original_issue_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its original issue or receiving-location link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_unknown_lifecycle_status():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_return_documents(db)


def test_posted_stock_return_requires_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_requires_acknowledgement_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_draft_stock_return_rejects_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = "2026-12-16T00:00:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_invalid_condition_disposition():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["return_condition"] = "damaged"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity, unit or condition disposition"):
        validate_stock_return_documents(db)


def test_stock_return_requires_at_least_one_line():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no return lines"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_with_complete_timestamps_is_valid():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    validate_stock_return_documents(db)


def test_draft_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = None
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_duplicate_original_issue_movement_lines():
    db, _, return_doc, _, return_line = fixture()
    duplicate = dict(return_line)
    duplicate["id"] = uid()
    return_doc["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an original issue movement line",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_transaction_link():
    db, issue_tx, _, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue'"
    ).fetchone()
    issue = json.loads(row[0])
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (issue_tx["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_from_another_company():
    db, _, return_doc, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (return_doc["original_issue_id"],),
    ).fetchone()
    issue = json.loads(row[0])
    issue["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="original issue belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_transaction_from_another_company():
    db, issue_tx, _, _, _ = fixture()
    issue_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(issue_tx), issue_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_return_transaction_from_another_company():
    db, _, _, return_tx, _ = fixture()
    return_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Stock return .* transaction belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_line_owned_by_another_transaction():
    db, issue_tx, return_doc, _, _ = fixture()
    other_tx_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transaction' AND target_id=?",
        (other_tx_id, issue_tx["lines"][0]["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="outside its original issue"):
        validate_stock_return_documents(db)


def test_stock_return_line_cannot_exceed_original_issue_quantity():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["quantity_returned"] = "2.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exceeds or disagrees with its original issue movement"):
        validate_stock_return_documents(db)


def test_return_rejects_movement_quantity_that_disagrees_with_return_line():
    db, _, _, return_tx, _ = fixture()
    return_tx["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its return line"):
        validate_stock_return_documents(db)


def test_return_rejects_transaction_linked_to_wrong_transaction_type():
    db, _, _, return_tx, _ = fixture()
    return_tx["transaction_type"] = "receipt"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-return transaction"):
        validate_stock_return_documents(db)


def test_pending_return_line_target_is_not_treated_as_a_contradiction():
    db, _, return_doc, return_tx, return_line = fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_return' AND target_id=?",
        (return_line["id"],),
    )
    db.execute("""
        CREATE TABLE replica_reference_links (
            source_entity_type TEXT, source_entity_id TEXT, source_path TEXT,
            source_occurrence_id TEXT, status TEXT
        )
    """)
    db.execute(
        "INSERT INTO replica_reference_links VALUES "
        "('inventory_stock_transaction', ?, 'lines[].return_line_id', ?, 'pending')",
        (return_tx["id"], return_tx["lines"][0]["id"]),
    )
    validate_stock_return_documents(db)


def reclassification_fixture():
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
    company, item, record_id, transaction_id, line_id, movement_id, location_id = [
        uid() for _ in range(7)
    ]
    source_line = {
        "id": line_id, "item_id": item, "quantity": "1.000", "unit": "drum",
        "from_container_state": "full", "to_container_state": "empty",
    }
    record = {
        "id": record_id, "company_id": company, "location_id": location_id,
        "status": "posted", "reviewed_at": "2026-01-01T10:00:00+00:00",
        "posted_at": "2026-01-01T10:05:00+00:00",
        "posted_transaction_id": transaction_id, "lines": [source_line],
    }
    transaction = {
        "id": transaction_id, "company_id": company,
        "transaction_type": "container_reclassification", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "container_reclassify",
            "item_id": item, "quantity": "1.000", "unit": "drum",
            "from_location_id": location_id, "to_location_id": location_id,
            "stock_condition": "available", "from_container_state": "full",
            "to_container_state": "empty",
            "container_reclassification_line_id": line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
        }],
    }
    put_entity(db, "inventory_container_reclassification", record)
    put_entity(db, "inventory_stock_transaction", transaction)
    put_line_target(db, "inventory_container_reclassification", line_id, record_id, company, item)
    return db, record, transaction, source_line


def test_valid_container_reclassification_matches_exact_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, *_ = reclassification_fixture()
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_item_lines_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats an item"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid(), item_id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_invalid_lifecycle_status():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "complete"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_posted_transaction_before_document_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "reviewed"
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="linked to a posted ledger transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_transaction_type():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["transaction_type"] = "adjustment"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-reclassification transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_validates_item_metadata_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_accepts_valid_full_empty_item_metadata():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_full_empty_state_transition():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": uid(),
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_base_unit_mismatch():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "litre",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_fractional_container_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="whole quantity"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_revalidates_when_item_arrives_later():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db, changed_entity_type="inventory_item")


def test_container_reclassification_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["to_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_missing_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one movement"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_defers_pending_source_line_then_resolves():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, transaction, line = reclassification_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_container_reclassification'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].container_reclassification_line_id", transaction["lines"][0]["id"]),
    )
    validate_container_reclassification_documents(db)
    put_line_target(db, "inventory_container_reclassification", line["id"], record["id"],
                    record["company_id"], line["item_id"])
    validate_container_reclassification_documents(db)



def source_document_fixture():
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
    company, item, location, receipt_id, receipt_tx_id, receipt_line_id, receipt_move_id = [
        uid() for _ in range(7)
    ]
    receipt_line = {
        "id": receipt_line_id, "line_number": 1, "item_id": item, "quantity_received": "3.000",
        "quantity_accepted": "2.000", "quantity_rejected": "1.000",
        "unit": "pcs", "stock_condition": "available", "container_state": None,
    }
    receipt = {
        "id": receipt_id, "company_id": company, "location_id": location,
        "status": "posted", "stock_transaction_id": receipt_tx_id,
        "posted_at": "2026-12-16T00:01:00+00:00",
        "lines": [receipt_line],
    }
    receipt_tx = {
        "id": receipt_tx_id, "company_id": company,
        "transaction_type": "receipt", "status": "posted",
        "lines": [{
            "id": receipt_move_id, "movement_type": "receipt", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_container_state": None,
            "from_location_id": None, "to_location_id": location,
            "goods_receipt_line_id": receipt_line_id,
            "tool_asset_id": None, "stock_request_line_id": None,
            "reservation_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    count_id, count_tx_id, count_line_id, count_move_id = [uid() for _ in range(4)]
    count_line = {
        "id": count_line_id, "line_number": 1, "item_id": item, "system_quantity": "5.000",
        "counted_quantity": "7.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
    }
    count = {
        "id": count_id, "company_id": company, "location_id": location,
        "status": "posted", "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": count_tx_id,
        "lines": [count_line],
    }
    count_tx = {
        "id": count_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": count_move_id, "movement_type": "adjustment_in",
            "item_id": item, "quantity": "2.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": None,
            "to_location_id": location, "from_container_state": None,
            "to_container_state": None, "stock_count_line_id": count_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    adjustment_id, adjustment_tx_id, adjustment_line_id, adjustment_move_id = [uid() for _ in range(4)]
    adjustment_line = {
        "id": adjustment_line_id, "line_number": 1, "item_id": item, "direction": "decrease",
        "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
        "container_state": None,
    }
    adjustment = {
        "id": adjustment_id, "company_id": company, "location_id": location,
        "status": "posted", "reason_code": "loss",
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": adjustment_tx_id,
        "lines": [adjustment_line],
    }
    adjustment_tx = {
        "id": adjustment_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": adjustment_move_id, "movement_type": "adjustment_out",
            "item_id": item, "quantity": "1.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": location,
            "to_location_id": None, "from_container_state": None,
            "to_container_state": None, "stock_adjustment_line_id": adjustment_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_goods_receipt", receipt),
        ("inventory_stock_transaction", receipt_tx),
        ("inventory_stock_count", count),
        ("inventory_stock_transaction", count_tx),
        ("inventory_stock_adjustment", adjustment),
        ("inventory_stock_transaction", adjustment_tx),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_goods_receipt", receipt_line_id, receipt_id, company, item)
    put_line_target(db, "inventory_stock_count", count_line_id, count_id, company, item)
    put_line_target(db, "inventory_stock_adjustment", adjustment_line_id, adjustment_id, company, item)
    return db, receipt, receipt_tx, count, count_tx, adjustment, adjustment_tx


def test_valid_receipt_count_and_adjustment_movements_match_source_documents():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_ = source_document_fixture()
    validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    duplicate = {**receipt["lines"][0], "id": uid()}
    receipt["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_goods_receipt_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_movement_quantity_not_equal_to_accepted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "3.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="accepted source line"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_inconsistent_received_accepted_and_rejected_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_rejected"] = "0.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not reconcile received, accepted and rejected quantities",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_defers_pending_line_reference():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    line_id = receipt["lines"][0]["id"]
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_goods_receipt'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].goods_receipt_line_id", transaction["lines"][0]["id"]),
    )
    validate_receipt_count_adjustment_documents(db)
    put_line_target(db, "inventory_goods_receipt", line_id, receipt["id"],
                    receipt["company_id"], receipt["lines"][0]["item_id"])
    validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_allows_zero_variance_without_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = count["lines"][0]["system_quantity"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_movement_for_wrong_variance_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "1.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-zero variance"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_movement_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["movement_type"] = "adjustment_in"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["from_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_non_finite_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_received"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="contains an invalid quantity"):
        validate_receipt_count_adjustment_documents(db)


def stock_request_issue_fixture():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents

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
    company, item, request_id, request_line_id, reservation_id, issue_id, tx_id, movement_id, location_id = [
        uid() for _ in range(9)
    ]
    request_line = {
        "id": request_line_id, "item_id": item,
        "quantity_requested": "5.000", "quantity_approved": "5.000",
        "unit": "pcs", "container_state": None,
    }
    stock_request = {
        "id": request_id, "company_id": company, "status": "approved",
        "project_id": None, "approved_at": "2026-12-16T00:00:00+00:00",
        "lines": [request_line],
    }
    reservation = {
        "id": reservation_id, "company_id": company,
        "request_line_id": request_line_id, "item_id": item,
        "location_id": location_id, "project_id": None,
        "quantity_reserved": "2.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
        "status": "active",
    }
    issue = {
        "id": issue_id, "company_id": company, "request_id": request_id,
        "location_id": location_id, "stock_transaction_id": tx_id,
        "status": "posted",
    }
    transaction = {
        "id": tx_id, "company_id": company,
        "transaction_type": "issue", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "issue", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "from_location_id": location_id, "to_location_id": None,
            "from_container_state": None, "to_container_state": None,
            "stock_request_line_id": request_line_id,
            "reservation_id": reservation_id, "tool_asset_id": None,
            "goods_receipt_line_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_stock_request", stock_request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_request", request_line_id,
                    request_id, company, item)
    db.execute(
        "INSERT INTO replica_reference_targets VALUES "
        "('inventory_stock_reservation', ?, 'id', ?, ?, ?)",
        (reservation_id, reservation_id, company, item),
    )
    return db, stock_request, reservation, issue, transaction, request_line


def test_valid_stock_request_reservation_and_issue_relationships():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, *_ = stock_request_issue_fixture()
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["status"] = "awaiting_magic"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_decided_stock_request_requires_approval_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no approval timestamp"):
        validate_stock_request_issue_documents(db)


def test_stock_request_line_rejects_approved_quantity_above_requested():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_approved"] = "5.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_released_stock_reservation_requires_release_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["status"] = "released"
    reservation["released_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no release timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, _, _ = stock_request_issue_fixture()
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_requires_request_and_location_links():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["request_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its request or issue-location link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid delivered lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_acknowledged_stock_issue_requires_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "acknowledged"
    issue["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no acknowledgement timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_rejects_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="acknowledgement evidence"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_checks_request_company_before_transaction_delivery():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    # Keep the reservation internally consistent with the changed request so
    # this test reaches the issue/request company boundary before transaction
    # delivery is evaluated.
    reservation["company_id"] = request["company_id"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (transaction["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="request from another company"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_unapproved_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, _, *_ = stock_request_issue_fixture()
    request["status"] = "draft"
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="request that was not approved"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_at_least_one_ledger_movement():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no ledger movement lines"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_request_from_another_company():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_allows_multiple_quantity_one_tool_movements_within_limits():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_approved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "3.000"
    first["reservation_id"] = None
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "3.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed the approved quantity"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_reservation_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.500"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.500"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_linked_to_another_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    other_request_id = uid()
    other_line_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_request' AND target_id=?",
        (other_request_id, transaction["lines"][0]["stock_request_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another stock request"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_reservation_at_another_location():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, _, _, _ = stock_request_issue_fixture()
    reservation["location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_defers_pending_request_line_reference():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, line = stock_request_issue_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_request'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_reservation", reservation["id"], "request_line_id", "root"),
    )
    tx = json.loads(db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction'"
    ).fetchone()[0])
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", tx["id"],
         "lines[].stock_request_line_id", tx["lines"][0]["id"]),
    )
    validate_stock_request_issue_documents(db)
    put_line_target(db, "inventory_stock_request", line["id"], request["id"],
                    request["company_id"], line["item_id"])
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_non_finite_requested_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_requested"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_infinite_reserved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["quantity_reserved"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its approved request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_non_finite_movement_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_tool_asset_movement_above_one_unit():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["tool_asset_id"] = uid()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one unit"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_duplicate_tool_asset_movements():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    first["tool_asset_id"] = uid()
    second = dict(first)
    second["id"] = uid()
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a tool asset"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_without_request_line_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["stock_request_line_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="without its request-line link"):
        validate_stock_request_issue_documents(db)



def test_stock_count_treats_numerically_equal_quantities_as_zero_variance():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["system_quantity"] = "5"
    count["lines"][0]["counted_quantity"] = "5.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_quantity_even_without_variance_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_negative_system_or_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["system_quantity"] = "-0.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



@pytest.mark.parametrize("quantity", ["NaN", "Infinity", "0", "-1"])
def test_stock_adjustment_rejects_non_positive_or_non_finite_source_quantity(quantity):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["lines"][0]["quantity"] = quantity
    transaction["lines"][0]["quantity"] = quantity
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_adjustment_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_adjustment_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_adjustment_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize(
    ("reason_code", "direction"),
    [("found_stock", "decrease"), ("opening_balance", "decrease"),
     ("loss", "increase"), ("write_off", "increase")],
)
def test_stock_adjustment_rejects_reason_and_direction_conflict(reason_code, direction):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["reason_code"] = reason_code
    adjustment["lines"][0]["direction"] = direction
    transaction["lines"][0]["movement_type"] = (
        "adjustment_in" if direction == "increase" else "adjustment_out"
    )
    transaction["lines"][0]["from_location_id"] = (
        None if direction == "increase" else adjustment["location_id"]
    )
    transaction["lines"][0]["to_location_id"] = (
        adjustment["location_id"] if direction == "increase" else None
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_unposted_stock_adjustment_still_validates_reason_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "reviewed"
    adjustment["posted_transaction_id"] = None
    adjustment["posted_at"] = None
    adjustment["reason_code"] = "loss"
    adjustment["lines"][0]["direction"] = "increase"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_count_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_unposted_stock_count_rejects_posting_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_transaction_id"] = None
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_goods_receipt_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_cancelled_goods_receipt_rejects_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Unposted goods receipt"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_non_finite_expected_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_expected"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received, accepted and rejected quantities"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_unknown_stock_condition():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["stock_condition"] = "lost"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



def test_draft_stock_count_still_rejects_non_finite_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_validates_line_details_before_posting():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["stock_condition"] = "unknown"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_full_empty_stock_count_requires_whole_container_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, *_ = source_document_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (receipt["id"],),
    )
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (receipt_tx["id"],),
    )
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["unit"] = "drum"
    count["lines"][0]["system_quantity"] = "5.500"
    count["lines"][0]["counted_quantity"] = "6.000"
    count["lines"][0]["container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_full_empty_item_requires_whole_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    item_id = receipt["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": receipt["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    receipt["status"] = "draft"
    receipt["stock_transaction_id"] = None
    receipt["posted_at"] = None
    receipt["lines"][0].update({
        "unit": "drum", "container_state": "full",
        "quantity_received": "2.500", "quantity_accepted": "2.000",
        "quantity_rejected": "0.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_full_empty_item_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, count_tx, adjustment, _ = source_document_fixture()
    for entity_type, entity_id in (
        ("inventory_goods_receipt", receipt["id"]),
        ("inventory_stock_count", count["id"]),
        ("inventory_stock_transaction", receipt_tx["id"]),
        ("inventory_stock_transaction", count_tx["id"]),
    ):
        db.execute(
            "DELETE FROM replica_entities WHERE entity_type=? AND entity_id=?",
            (entity_type, entity_id),
        )
    item_id = adjustment["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": adjustment["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    adjustment["status"] = "draft"
    adjustment["reviewed_at"] = None
    adjustment["posted_at"] = None
    adjustment["posted_transaction_id"] = None
    adjustment["lines"][0].update({
        "unit": "drum", "container_state": "full", "quantity": "1.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_line_unit_that_differs_from_item_base_unit():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "quantity", "base_unit": "kg",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="item company or base unit"):
        validate_receipt_count_adjustment_documents(db)

def test_full_empty_stock_request_requires_state_and_whole_quantities():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": None})
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_reservation_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": "full"})
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "1.500",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_issue_requires_whole_movement_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    movement = transaction["lines"][0]
    movement.update({
        "quantity": "0.500", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)

def test_stock_request_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    put_entity(db, "inventory_item", {
        "id": request["lines"][0]["item_id"],
        "company_id": request["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_stock_request_issue_documents(db, changed_entity_type="inventory_item")

def test_valid_full_empty_stock_request_reservation_and_issue_use_whole_containers():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    transaction["lines"][0].update({
        "quantity": "2.000", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    validate_stock_request_issue_documents(db)

def test_goods_receipt_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    put_entity(db, "inventory_item", {
        "id": receipt["lines"][0]["item_id"],
        "company_id": receipt["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_receipt_count_adjustment_documents(
            db, changed_entity_type="inventory_item"
        )



def test_stock_return_rejects_item_from_another_company():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": uid(),
        "stock_method": "standard", "base_unit": "pcs",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_item_base_unit_mismatch():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_fractional_full_empty_container_quantity():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_full_empty_item_requires_container_state():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_revalidates_when_inventory_item_arrives_later():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (item_id,),
    )
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    }
    put_entity(db, "inventory_item", item)
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_stock_return_documents(db, changed_entity_type="inventory_item")


def test_stock_return_accepts_whole_full_empty_container_quantity():
    db, _, return_doc, return_tx, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.000"
    return_tx["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    validate_stock_return_documents(db)


def test_stock_count_rejects_duplicate_item_condition_container_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_return_documents,
)


def uid():
    return str(uuid.uuid4())


def put_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def put_line_target(db, entity_type, line_id, root_id, company_id, item_id):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, 'lines[].id', ?, ?, ?)",
        (entity_type, line_id, root_id, company_id, item_id),
    )


def fixture():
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
    """)
    company, item, issue_id, issue_tx_id, issue_line_id = [uid() for _ in range(5)]
    return_id, return_tx_id, return_line_id, return_movement_id = [uid() for _ in range(4)]
    issue_tx = {
        "id": issue_tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": issue_line_id, "movement_type": "issue", "item_id": item,
            "unit": "pcs", "quantity": "2.000",
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": issue_tx_id,
        "status": "acknowledged",
    }
    return_line = {
        "id": return_line_id, "item_id": item,
        "original_issue_transaction_line_id": issue_line_id,
        "quantity_returned": "1.000", "unit": "pcs",
        "return_condition": "usable", "stock_condition": "available",
        "container_state": None,
    }
    return_doc = {
        "id": return_id, "company_id": company, "original_issue_id": issue_id,
        "stock_transaction_id": return_tx_id, "location_id": uid(),
        "status": "posted", "posted_at": "2026-12-16T00:00:00+00:00",
        "acknowledged_at": None, "lines": [return_line],
    }
    item_payload = {
        "id": item, "company_id": company,
        "stock_method": "standard", "base_unit": "pcs",
    }
    return_tx = {
        "id": return_tx_id, "company_id": company, "transaction_type": "return",
        "status": "posted", "lines": [{
            "id": return_movement_id, "movement_type": "return", "item_id": item,
            "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_location_id": None,
            "to_location_id": return_doc["location_id"], "return_line_id": return_line_id,
        }],
    }
    for entity_type, payload in (
        ("inventory_item", item_payload),
        ("inventory_stock_transaction", issue_tx),
        ("inventory_stock_transaction", return_tx),
        ("inventory_stock_issue", issue),
        ("inventory_stock_return", return_doc),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_transaction", issue_line_id, issue_tx_id, company, item)
    put_line_target(db, "inventory_stock_return", return_line_id, return_id, company, item)
    return db, issue_tx, return_doc, return_tx, return_line


def test_valid_posted_return_matches_original_issue_and_return_movement():
    db, *_ = fixture()
    validate_stock_return_documents(db)


def test_posted_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="has no ledger transaction link",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_and_location_links():
    db, _, return_doc, _, _ = fixture()
    return_doc["original_issue_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its original issue or receiving-location link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_unknown_lifecycle_status():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_return_documents(db)


def test_posted_stock_return_requires_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_requires_acknowledgement_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_draft_stock_return_rejects_posting_timestamp():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = "2026-12-16T00:00:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="inconsistent lifecycle timestamps"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_invalid_condition_disposition():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["return_condition"] = "damaged"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity, unit or condition disposition"):
        validate_stock_return_documents(db)


def test_stock_return_requires_at_least_one_line():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no return lines"):
        validate_stock_return_documents(db)


def test_acknowledged_stock_return_with_complete_timestamps_is_valid():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "acknowledged"
    return_doc["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    validate_stock_return_documents(db)


def test_draft_stock_return_requires_ledger_transaction_link():
    db, _, return_doc, _, _ = fixture()
    return_doc["status"] = "draft"
    return_doc["posted_at"] = None
    return_doc["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_stock_return_rejects_duplicate_original_issue_movement_lines():
    db, _, return_doc, _, return_line = fixture()
    duplicate = dict(return_line)
    duplicate["id"] = uid()
    return_doc["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an original issue movement line",
    ):
        validate_stock_return_documents(db)


def test_stock_return_requires_original_issue_transaction_link():
    db, issue_tx, _, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue'"
    ).fetchone()
    issue = json.loads(row[0])
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (issue_tx["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* has no ledger transaction link"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_from_another_company():
    db, _, return_doc, _, _ = fixture()
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (return_doc["original_issue_id"],),
    ).fetchone()
    issue = json.loads(row[0])
    issue["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="original issue belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_transaction_from_another_company():
    db, issue_tx, _, _, _ = fixture()
    issue_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(issue_tx), issue_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Original issue .* belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_return_transaction_from_another_company():
    db, _, _, return_tx, _ = fixture()
    return_tx["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Stock return .* transaction belong to different companies"):
        validate_stock_return_documents(db)


def test_return_rejects_original_issue_line_owned_by_another_transaction():
    db, issue_tx, return_doc, _, _ = fixture()
    other_tx_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_transaction' AND target_id=?",
        (other_tx_id, issue_tx["lines"][0]["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="outside its original issue"):
        validate_stock_return_documents(db)


def test_stock_return_line_cannot_exceed_original_issue_quantity():
    db, _, return_doc, _, _ = fixture()
    return_doc["lines"][0]["quantity_returned"] = "2.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exceeds or disagrees with its original issue movement"):
        validate_stock_return_documents(db)


def test_return_rejects_movement_quantity_that_disagrees_with_return_line():
    db, _, _, return_tx, _ = fixture()
    return_tx["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its return line"):
        validate_stock_return_documents(db)


def test_return_rejects_transaction_linked_to_wrong_transaction_type():
    db, _, _, return_tx, _ = fixture()
    return_tx["transaction_type"] = "receipt"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-return transaction"):
        validate_stock_return_documents(db)


def test_pending_return_line_target_is_not_treated_as_a_contradiction():
    db, _, return_doc, return_tx, return_line = fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_return' AND target_id=?",
        (return_line["id"],),
    )
    db.execute("""
        CREATE TABLE replica_reference_links (
            source_entity_type TEXT, source_entity_id TEXT, source_path TEXT,
            source_occurrence_id TEXT, status TEXT
        )
    """)
    db.execute(
        "INSERT INTO replica_reference_links VALUES "
        "('inventory_stock_transaction', ?, 'lines[].return_line_id', ?, 'pending')",
        (return_tx["id"], return_tx["lines"][0]["id"]),
    )
    validate_stock_return_documents(db)


def reclassification_fixture():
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
    company, item, record_id, transaction_id, line_id, movement_id, location_id = [
        uid() for _ in range(7)
    ]
    source_line = {
        "id": line_id, "item_id": item, "quantity": "1.000", "unit": "drum",
        "from_container_state": "full", "to_container_state": "empty",
    }
    record = {
        "id": record_id, "company_id": company, "location_id": location_id,
        "status": "posted", "reviewed_at": "2026-01-01T10:00:00+00:00",
        "posted_at": "2026-01-01T10:05:00+00:00",
        "posted_transaction_id": transaction_id, "lines": [source_line],
    }
    transaction = {
        "id": transaction_id, "company_id": company,
        "transaction_type": "container_reclassification", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "container_reclassify",
            "item_id": item, "quantity": "1.000", "unit": "drum",
            "from_location_id": location_id, "to_location_id": location_id,
            "stock_condition": "available", "from_container_state": "full",
            "to_container_state": "empty",
            "container_reclassification_line_id": line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "stock_adjustment_line_id": None,
        }],
    }
    put_entity(db, "inventory_container_reclassification", record)
    put_entity(db, "inventory_stock_transaction", transaction)
    put_line_target(db, "inventory_container_reclassification", line_id, record_id, company, item)
    return db, record, transaction, source_line


def test_valid_container_reclassification_matches_exact_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, *_ = reclassification_fixture()
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_item_lines_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats an item"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, source_line = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    record["posted_at"] = None
    duplicate = dict(source_line, id=uid(), item_id=uid())
    record["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_invalid_lifecycle_status():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "complete"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_posted_transaction_before_document_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "reviewed"
    record["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="linked to a posted ledger transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_transaction_type():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["transaction_type"] = "adjustment"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-reclassification transaction"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_validates_item_metadata_before_posting():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    record["status"] = "draft"
    record["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_accepts_valid_full_empty_item_metadata():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_wrong_full_empty_state_transition():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_from_another_company():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": uid(),
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_item_base_unit_mismatch():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "litre",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_fractional_container_quantity():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    record["lines"][0]["quantity"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_container_reclassification' AND entity_id=?",
        (json.dumps(record), record["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="whole quantity"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_revalidates_when_item_arrives_later():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, _, _ = reclassification_fixture()
    put_entity(db, "inventory_item", {
        "id": record["lines"][0]["item_id"], "company_id": record["company_id"],
        "stock_method": "quantity", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="full/empty item company"):
        validate_container_reclassification_documents(db, changed_entity_type="inventory_item")


def test_container_reclassification_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"][0]["to_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its source line"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_rejects_missing_movement():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, _, transaction, _ = reclassification_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one movement"):
        validate_container_reclassification_documents(db)


def test_container_reclassification_defers_pending_source_line_then_resolves():
    from camp_replica.cross_document_validation import validate_container_reclassification_documents
    db, record, transaction, line = reclassification_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_container_reclassification'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].container_reclassification_line_id", transaction["lines"][0]["id"]),
    )
    validate_container_reclassification_documents(db)
    put_line_target(db, "inventory_container_reclassification", line["id"], record["id"],
                    record["company_id"], line["item_id"])
    validate_container_reclassification_documents(db)



def source_document_fixture():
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
    company, item, location, receipt_id, receipt_tx_id, receipt_line_id, receipt_move_id = [
        uid() for _ in range(7)
    ]
    receipt_line = {
        "id": receipt_line_id, "line_number": 1, "item_id": item, "quantity_received": "3.000",
        "quantity_accepted": "2.000", "quantity_rejected": "1.000",
        "unit": "pcs", "stock_condition": "available", "container_state": None,
    }
    receipt = {
        "id": receipt_id, "company_id": company, "location_id": location,
        "status": "posted", "stock_transaction_id": receipt_tx_id,
        "posted_at": "2026-12-16T00:01:00+00:00",
        "lines": [receipt_line],
    }
    receipt_tx = {
        "id": receipt_tx_id, "company_id": company,
        "transaction_type": "receipt", "status": "posted",
        "lines": [{
            "id": receipt_move_id, "movement_type": "receipt", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "to_container_state": None, "from_container_state": None,
            "from_location_id": None, "to_location_id": location,
            "goods_receipt_line_id": receipt_line_id,
            "tool_asset_id": None, "stock_request_line_id": None,
            "reservation_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    count_id, count_tx_id, count_line_id, count_move_id = [uid() for _ in range(4)]
    count_line = {
        "id": count_line_id, "line_number": 1, "item_id": item, "system_quantity": "5.000",
        "counted_quantity": "7.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
    }
    count = {
        "id": count_id, "company_id": company, "location_id": location,
        "status": "posted", "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": count_tx_id,
        "lines": [count_line],
    }
    count_tx = {
        "id": count_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": count_move_id, "movement_type": "adjustment_in",
            "item_id": item, "quantity": "2.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": None,
            "to_location_id": location, "from_container_state": None,
            "to_container_state": None, "stock_count_line_id": count_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    adjustment_id, adjustment_tx_id, adjustment_line_id, adjustment_move_id = [uid() for _ in range(4)]
    adjustment_line = {
        "id": adjustment_line_id, "line_number": 1, "item_id": item, "direction": "decrease",
        "quantity": "1.000", "unit": "pcs", "stock_condition": "available",
        "container_state": None,
    }
    adjustment = {
        "id": adjustment_id, "company_id": company, "location_id": location,
        "status": "posted", "reason_code": "loss",
        "reviewed_at": "2026-12-16T00:00:00+00:00",
        "posted_at": "2026-12-16T00:01:00+00:00",
        "posted_transaction_id": adjustment_tx_id,
        "lines": [adjustment_line],
    }
    adjustment_tx = {
        "id": adjustment_tx_id, "company_id": company,
        "transaction_type": "adjustment", "status": "posted",
        "lines": [{
            "id": adjustment_move_id, "movement_type": "adjustment_out",
            "item_id": item, "quantity": "1.000", "unit": "pcs",
            "stock_condition": "available", "from_location_id": location,
            "to_location_id": None, "from_container_state": None,
            "to_container_state": None, "stock_adjustment_line_id": adjustment_line_id,
            "tool_asset_id": None, "goods_receipt_line_id": None,
            "stock_request_line_id": None, "reservation_id": None,
            "return_line_id": None, "transfer_line_id": None,
            "transfer_receipt_line_id": None, "stock_count_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_goods_receipt", receipt),
        ("inventory_stock_transaction", receipt_tx),
        ("inventory_stock_count", count),
        ("inventory_stock_transaction", count_tx),
        ("inventory_stock_adjustment", adjustment),
        ("inventory_stock_transaction", adjustment_tx),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_goods_receipt", receipt_line_id, receipt_id, company, item)
    put_line_target(db, "inventory_stock_count", count_line_id, count_id, company, item)
    put_line_target(db, "inventory_stock_adjustment", adjustment_line_id, adjustment_id, company, item)
    return db, receipt, receipt_tx, count, count_tx, adjustment, adjustment_tx


def test_valid_receipt_count_and_adjustment_movements_match_source_documents():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_ = source_document_fixture()
    validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    duplicate = {**receipt["lines"][0], "id": uid()}
    receipt["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_goods_receipt_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, transaction, *_ = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_transaction_from_another_company():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_movement_quantity_not_equal_to_accepted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "3.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="accepted source line"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_inconsistent_received_accepted_and_rejected_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_rejected"] = "0.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not reconcile received, accepted and rejected quantities",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_defers_pending_line_reference():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, transaction, *_ = source_document_fixture()
    line_id = receipt["lines"][0]["id"]
    db.execute(
        "DELETE FROM replica_reference_targets WHERE target_entity_type='inventory_goods_receipt'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", transaction["id"],
         "lines[].goods_receipt_line_id", transaction["lines"][0]["id"]),
    )
    validate_receipt_count_adjustment_documents(db)
    put_line_target(db, "inventory_goods_receipt", line_id, receipt["id"],
                    receipt["company_id"], receipt["lines"][0]["item_id"])
    validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_allows_zero_variance_without_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = count["lines"][0]["system_quantity"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_movement_for_wrong_variance_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, transaction, *_ = source_document_fixture()
    transaction["lines"][0]["quantity"] = "1.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="non-zero variance"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_movement_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["movement_type"] = "adjustment_in"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_wrong_location():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, transaction = source_document_fixture()
    transaction["lines"][0]["from_location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="source line and direction"):
        validate_receipt_count_adjustment_documents(db)


def test_goods_receipt_rejects_non_finite_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_received"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="contains an invalid quantity"):
        validate_receipt_count_adjustment_documents(db)


def stock_request_issue_fixture():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents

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
    company, item, request_id, request_line_id, reservation_id, issue_id, tx_id, movement_id, location_id = [
        uid() for _ in range(9)
    ]
    request_line = {
        "id": request_line_id, "item_id": item,
        "quantity_requested": "5.000", "quantity_approved": "5.000",
        "unit": "pcs", "container_state": None,
    }
    stock_request = {
        "id": request_id, "company_id": company, "status": "approved",
        "project_id": None, "approved_at": "2026-12-16T00:00:00+00:00",
        "lines": [request_line],
    }
    reservation = {
        "id": reservation_id, "company_id": company,
        "request_line_id": request_line_id, "item_id": item,
        "location_id": location_id, "project_id": None,
        "quantity_reserved": "2.000", "unit": "pcs",
        "stock_condition": "available", "container_state": None,
        "status": "active",
    }
    issue = {
        "id": issue_id, "company_id": company, "request_id": request_id,
        "location_id": location_id, "stock_transaction_id": tx_id,
        "status": "posted",
    }
    transaction = {
        "id": tx_id, "company_id": company,
        "transaction_type": "issue", "status": "posted",
        "lines": [{
            "id": movement_id, "movement_type": "issue", "item_id": item,
            "quantity": "2.000", "unit": "pcs", "stock_condition": "available",
            "from_location_id": location_id, "to_location_id": None,
            "from_container_state": None, "to_container_state": None,
            "stock_request_line_id": request_line_id,
            "reservation_id": reservation_id, "tool_asset_id": None,
            "goods_receipt_line_id": None, "return_line_id": None,
            "transfer_line_id": None, "transfer_receipt_line_id": None,
            "stock_count_line_id": None, "stock_adjustment_line_id": None,
            "container_reclassification_line_id": None,
        }],
    }
    for entity_type, payload in (
        ("inventory_stock_request", stock_request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        put_entity(db, entity_type, payload)
    put_line_target(db, "inventory_stock_request", request_line_id,
                    request_id, company, item)
    db.execute(
        "INSERT INTO replica_reference_targets VALUES "
        "('inventory_stock_reservation', ?, 'id', ?, ?, ?)",
        (reservation_id, reservation_id, company, item),
    )
    return db, stock_request, reservation, issue, transaction, request_line


def test_valid_stock_request_reservation_and_issue_relationships():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, *_ = stock_request_issue_fixture()
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["status"] = "awaiting_magic"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_decided_stock_request_requires_approval_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no approval timestamp"):
        validate_stock_request_issue_documents(db)


def test_stock_request_line_rejects_approved_quantity_above_requested():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_approved"] = "5.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_released_stock_reservation_requires_release_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["status"] = "released"
    reservation["released_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no release timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, _, _ = stock_request_issue_fixture()
    issue["stock_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="has no ledger transaction link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_requires_request_and_location_links():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["request_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="missing its request or issue-location link"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "draft"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid delivered lifecycle status"):
        validate_stock_request_issue_documents(db)


def test_acknowledged_stock_issue_requires_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["status"] = "acknowledged"
    issue["acknowledged_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no acknowledgement timestamp"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_rejects_acknowledgement_timestamp():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, issue, *_ = stock_request_issue_fixture()
    issue["acknowledged_at"] = "2026-12-16T00:01:00+00:00"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_issue' AND entity_id=?",
        (json.dumps(issue), issue["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="acknowledgement evidence"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_checks_request_company_before_transaction_delivery():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    # Keep the reservation internally consistent with the changed request so
    # this test reaches the issue/request company boundary before transaction
    # delivery is evaluated.
    reservation["company_id"] = request["company_id"]
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    db.execute(
        "DELETE FROM replica_entities "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (transaction["id"],),
    )
    with pytest.raises(CrossDocumentValidationError, match="request from another company"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_unapproved_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, _, *_ = stock_request_issue_fixture()
    request["status"] = "draft"
    request["approved_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="request that was not approved"):
        validate_stock_request_issue_documents(db)


def test_posted_stock_issue_requires_at_least_one_ledger_movement():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"] = []
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no ledger movement lines"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_request_from_another_company():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, _ = stock_request_issue_fixture()
    request["company_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="belong to different companies"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_allows_multiple_quantity_one_tool_movements_within_limits():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_approved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "3.000"
    first["reservation_id"] = None
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "3.000"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed the approved quantity"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_aggregate_movements_above_reservation_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.500"
    second = dict(first)
    second["id"] = uid()
    second["quantity"] = "1.500"
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="aggregate movements exceed reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_linked_to_another_request():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    other_request_id = uid()
    other_line_id = uid()
    db.execute(
        "UPDATE replica_reference_targets SET root_entity_id=? "
        "WHERE target_entity_type='inventory_stock_request' AND target_id=?",
        (other_request_id, transaction["lines"][0]["stock_request_line_id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="another stock request"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_reservation_at_another_location():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, _, _, _ = stock_request_issue_fixture()
    reservation["location_id"] = uid()
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its reservation"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_defers_pending_request_line_reference():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, _, _, line = stock_request_issue_fixture()
    db.execute(
        "DELETE FROM replica_reference_targets "
        "WHERE target_entity_type='inventory_stock_request'"
    )
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_reservation", reservation["id"], "request_line_id", "root"),
    )
    tx = json.loads(db.execute(
        "SELECT payload_json FROM replica_entities WHERE entity_type='inventory_stock_transaction'"
    ).fetchone()[0])
    db.execute(
        "INSERT INTO replica_reference_links VALUES (?, ?, ?, ?, 'pending')",
        ("inventory_stock_transaction", tx["id"],
         "lines[].stock_request_line_id", tx["lines"][0]["id"]),
    )
    validate_stock_request_issue_documents(db)
    put_line_target(db, "inventory_stock_request", line["id"], request["id"],
                    request["company_id"], line["item_id"])
    validate_stock_request_issue_documents(db)


def test_stock_request_rejects_non_finite_requested_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    request["lines"][0]["quantity_requested"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid requested or approved details"):
        validate_stock_request_issue_documents(db)


def test_stock_reservation_rejects_infinite_reserved_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, reservation, *_ = stock_request_issue_fixture()
    reservation["quantity_reserved"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_reservation' AND entity_id=?",
        (json.dumps(reservation), reservation["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its approved request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_non_finite_movement_quantity():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not match its request line"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_tool_asset_movement_above_one_unit():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["tool_asset_id"] = uid()
    transaction["lines"][0]["quantity"] = "2.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="exactly one unit"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_duplicate_tool_asset_movements():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    first = transaction["lines"][0]
    first["quantity"] = "1.000"
    first["tool_asset_id"] = uid()
    second = dict(first)
    second["id"] = uid()
    transaction["lines"].append(second)
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a tool asset"):
        validate_stock_request_issue_documents(db)


def test_stock_issue_rejects_movement_without_request_line_link():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, _, _, _, transaction, _ = stock_request_issue_fixture()
    transaction["lines"][0]["stock_request_line_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="without its request-line link"):
        validate_stock_request_issue_documents(db)



def test_stock_count_treats_numerically_equal_quantities_as_zero_variance():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["system_quantity"] = "5"
    count["lines"][0]["counted_quantity"] = "5.000"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_non_finite_quantity_even_without_variance_transaction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_negative_system_or_counted_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["system_quantity"] = "-0.001"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



@pytest.mark.parametrize("quantity", ["NaN", "Infinity", "0", "-1"])
def test_stock_adjustment_rejects_non_positive_or_non_finite_source_quantity(quantity):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["lines"][0]["quantity"] = quantity
    transaction["lines"][0]["quantity"] = quantity
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_adjustment_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_adjustment_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_adjustment_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize(
    ("reason_code", "direction"),
    [("found_stock", "decrease"), ("opening_balance", "decrease"),
     ("loss", "increase"), ("write_off", "increase")],
)
def test_stock_adjustment_rejects_reason_and_direction_conflict(reason_code, direction):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, transaction = source_document_fixture()
    adjustment["reason_code"] = reason_code
    adjustment["lines"][0]["direction"] = direction
    transaction["lines"][0]["movement_type"] = (
        "adjustment_in" if direction == "increase" else "adjustment_out"
    )
    transaction["lines"][0]["from_location_id"] = (
        None if direction == "increase" else adjustment["location_id"]
    )
    transaction["lines"][0]["to_location_id"] = (
        adjustment["location_id"] if direction == "increase" else None
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(transaction), transaction["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_unposted_stock_adjustment_still_validates_reason_direction():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = "reviewed"
    adjustment["posted_transaction_id"] = None
    adjustment["posted_at"] = None
    adjustment["reason_code"] = "loss"
    adjustment["lines"][0]["direction"] = "increase"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line quantity or detail"):
        validate_receipt_count_adjustment_documents(db)



def test_stock_count_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_requires_review_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["reviewed_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no review timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_stock_count_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_unposted_stock_count_rejects_posting_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_transaction_id"] = None
    count["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_unknown_lifecycle_status():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "approved"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid lifecycle status"):
        validate_receipt_count_adjustment_documents(db)


def test_posted_goods_receipt_requires_posting_timestamp():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["posted_at"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="no posting timestamp"):
        validate_receipt_count_adjustment_documents(db)


def test_cancelled_goods_receipt_rejects_ledger_transaction_link():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["status"] = "cancelled"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="Unposted goods receipt"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_rejects_non_finite_expected_quantity():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    receipt["lines"][0]["quantity_expected"] = "Infinity"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="does not reconcile received, accepted and rejected quantities"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_unknown_stock_condition():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, _, *_ = source_document_fixture()
    count["lines"][0]["stock_condition"] = "lost"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)



def test_draft_stock_count_still_rejects_non_finite_quantities():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["counted_quantity"] = "NaN"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_reviewed_stock_count_validates_line_details_before_posting():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["status"] = "reviewed"
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["stock_condition"] = "unknown"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid quantity or line detail"):
        validate_receipt_count_adjustment_documents(db)


def test_full_empty_stock_count_requires_whole_container_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, *_ = source_document_fixture()
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (receipt["id"],),
    )
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (receipt_tx["id"],),
    )
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    count["lines"][0]["unit"] = "drum"
    count["lines"][0]["system_quantity"] = "5.500"
    count["lines"][0]["counted_quantity"] = "6.000"
    count["lines"][0]["container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)



def test_goods_receipt_full_empty_item_requires_whole_quantities_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    item_id = receipt["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": receipt["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    receipt["status"] = "draft"
    receipt["stock_transaction_id"] = None
    receipt["posted_at"] = None
    receipt["lines"][0].update({
        "unit": "drum", "container_state": "full",
        "quantity_received": "2.500", "quantity_accepted": "2.000",
        "quantity_rejected": "0.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_goods_receipt' AND entity_id=?",
        (json.dumps(receipt), receipt["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_full_empty_item_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, receipt_tx, count, count_tx, adjustment, _ = source_document_fixture()
    for entity_type, entity_id in (
        ("inventory_goods_receipt", receipt["id"]),
        ("inventory_stock_count", count["id"]),
        ("inventory_stock_transaction", receipt_tx["id"]),
        ("inventory_stock_transaction", count_tx["id"]),
    ):
        db.execute(
            "DELETE FROM replica_entities WHERE entity_type=? AND entity_id=?",
            (entity_type, entity_id),
        )
    item_id = adjustment["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": adjustment["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    adjustment["status"] = "draft"
    adjustment["reviewed_at"] = None
    adjustment["posted_at"] = None
    adjustment["posted_transaction_id"] = None
    adjustment["lines"][0].update({
        "unit": "drum", "container_state": "full", "quantity": "1.500",
    })
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_line_unit_that_differs_from_item_base_unit():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    item_id = count["lines"][0]["item_id"]
    put_entity(db, "inventory_item", {
        "id": item_id, "company_id": count["company_id"],
        "stock_method": "quantity", "base_unit": "kg",
    })
    count["status"] = "draft"
    count["reviewed_at"] = None
    count["posted_at"] = None
    count["posted_transaction_id"] = None
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="item company or base unit"):
        validate_receipt_count_adjustment_documents(db)

def test_full_empty_stock_request_requires_state_and_whole_quantities():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": None})
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_request' AND entity_id=?",
        (json.dumps(request), request["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_reservation_requires_whole_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({"unit": "drum", "container_state": "full"})
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "1.500",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)


def test_full_empty_stock_issue_requires_whole_movement_quantity_and_state():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    movement = transaction["lines"][0]
    movement.update({
        "quantity": "0.500", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    with pytest.raises(CrossDocumentValidationError, match="full/empty container quantity or state"):
        validate_stock_request_issue_documents(db)

def test_stock_request_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, *_ = stock_request_issue_fixture()
    put_entity(db, "inventory_item", {
        "id": request["lines"][0]["item_id"],
        "company_id": request["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_stock_request_issue_documents(db, changed_entity_type="inventory_item")

def test_valid_full_empty_stock_request_reservation_and_issue_use_whole_containers():
    from camp_replica.cross_document_validation import validate_stock_request_issue_documents
    db, request, reservation, issue, transaction, *_ = stock_request_issue_fixture()
    line = request["lines"][0]
    put_entity(db, "inventory_item", {
        "id": line["item_id"], "company_id": request["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "drum",
    })
    line.update({
        "quantity_requested": "2.000", "quantity_approved": "2.000",
        "unit": "drum", "container_state": "full",
    })
    reservation.update({
        "unit": "drum", "container_state": "full", "quantity_reserved": "2.000",
    })
    transaction["lines"][0].update({
        "quantity": "2.000", "unit": "drum", "from_container_state": "full",
    })
    for entity_type, payload in (
        ("inventory_stock_request", request),
        ("inventory_stock_reservation", reservation),
        ("inventory_stock_issue", issue),
        ("inventory_stock_transaction", transaction),
    ):
        db.execute(
            "UPDATE replica_entities SET payload_json=? WHERE entity_type=? AND entity_id=?",
            (json.dumps(payload), entity_type, payload["id"]),
        )
    validate_stock_request_issue_documents(db)

def test_goods_receipt_revalidates_when_inventory_item_arrives_later():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, receipt, *_ = source_document_fixture()
    put_entity(db, "inventory_item", {
        "id": receipt["lines"][0]["item_id"],
        "company_id": receipt["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    })
    with pytest.raises(CrossDocumentValidationError, match="does not match its item company or base unit"):
        validate_receipt_count_adjustment_documents(
            db, changed_entity_type="inventory_item"
        )



def test_stock_return_rejects_item_from_another_company():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": uid(),
        "stock_method": "standard", "base_unit": "pcs",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_item_base_unit_mismatch():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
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
        validate_stock_return_documents(db)


def test_stock_return_rejects_fractional_full_empty_container_quantity():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.500"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_full_empty_item_requires_container_state():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="invalid full/empty container quantity or state",
    ):
        validate_stock_return_documents(db)


def test_stock_return_revalidates_when_inventory_item_arrives_later():
    db, _, return_doc, _, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    db.execute(
        "DELETE FROM replica_entities WHERE entity_type='inventory_item' AND entity_id=?",
        (item_id,),
    )
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "standard", "base_unit": "drum",
    }
    put_entity(db, "inventory_item", item)
    with pytest.raises(
        CrossDocumentValidationError,
        match="does not match its item company or base unit",
    ):
        validate_stock_return_documents(db, changed_entity_type="inventory_item")


def test_stock_return_accepts_whole_full_empty_container_quantity():
    db, _, return_doc, return_tx, _ = fixture()
    item_id = return_doc["lines"][0]["item_id"]
    item = {
        "id": item_id, "company_id": return_doc["company_id"],
        "stock_method": "full_empty_containers", "base_unit": "pcs",
    }
    return_doc["lines"][0]["container_state"] = "full"
    return_doc["lines"][0]["quantity_returned"] = "1.000"
    return_tx["lines"][0]["to_container_state"] = "full"
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_item' AND entity_id=?",
        (json.dumps(item), item_id),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_return' AND entity_id=?",
        (json.dumps(return_doc), return_doc["id"]),
    )
    db.execute(
        "UPDATE replica_entities SET payload_json=? "
        "WHERE entity_type='inventory_stock_transaction' AND entity_id=?",
        (json.dumps(return_tx), return_tx["id"]),
    )
    validate_stock_return_documents(db)


def test_stock_count_rejects_duplicate_item_condition_container_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    
    count["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an item condition/container bucket",
    ):
        validate_receipt_count_adjustment_documents(db)


def test_stock_count_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    duplicate = dict(count["lines"][0])
    duplicate["id"] = uid()
    duplicate["line_number"] = count["lines"][0]["line_number"]
    duplicate["item_id"] = uid()
    count["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_stock_count_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, count, *_ = source_document_fixture()
    count["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_count' AND entity_id=?",
        (json.dumps(count), count["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)


def test_stock_adjustment_rejects_duplicate_item_direction_bucket():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    duplicate = dict(adjustment["lines"][0])
    duplicate["id"] = uid()
    duplicate["line_number"] = adjustment["lines"][0]["line_number"] + 1

    adjustment["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="repeats an item adjustment bucket",
    ):
        validate_receipt_count_adjustment_documents(db)

def test_stock_adjustment_rejects_duplicate_line_numbers():
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, _, adjustment, *_ = source_document_fixture()
    duplicate = dict(adjustment["lines"][0])
    duplicate["id"] = uid()
    duplicate["line_number"] = adjustment["lines"][0]["line_number"]
    duplicate["item_id"] = uid()
    adjustment["lines"].append(duplicate)
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="repeats a line number"):
        validate_receipt_count_adjustment_documents(db)


@pytest.mark.parametrize("line_number", [0, -1, 1.5, True, "1", None])
def test_stock_adjustment_rejects_invalid_line_numbers(line_number):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, _, _, _, _, adjustment, *_ = source_document_fixture()
    adjustment["lines"][0]["line_number"] = line_number
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(CrossDocumentValidationError, match="invalid line number"):
        validate_receipt_count_adjustment_documents(db)



@pytest.mark.parametrize("status", ["draft", "reviewed", "cancelled"])
def test_unposted_stock_adjustment_rejects_posting_transaction_link(status):
    from camp_replica.cross_document_validation import validate_receipt_count_adjustment_documents
    db, *_, adjustment, _ = source_document_fixture()
    adjustment["status"] = status
    db.execute(
        "UPDATE replica_entities SET payload_json=? WHERE entity_type='inventory_stock_adjustment' AND entity_id=?",
        (json.dumps(adjustment), adjustment["id"]),
    )
    with pytest.raises(
        CrossDocumentValidationError,
        match="Unposted stock adjustment .* has a posting transaction link",
    ):
        validate_receipt_count_adjustment_documents(db)
