import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_tool_custody_events,
)


def uid():
    return str(uuid.uuid4())


def db_with_tables():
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
    return db


def add_entity(db, entity_type, payload):
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (entity_type, payload["id"], json.dumps(payload)),
    )


def add_target(db, entity_type, target_id, root_id, company_id, item_id=None):
    db.execute(
        "INSERT INTO replica_reference_targets VALUES (?, ?, ?, ?, ?, ?)",
        (entity_type, target_id, "lines[].id", root_id, company_id, item_id),
    )


def test_tool_event_rejects_asset_from_another_company():
    db = db_with_tables()
    asset_id = uid()
    add_entity(db, "inventory_tool_asset", {
        "id": asset_id, "company_id": uid(), "item_id": uid(),
    })
    add_entity(db, "inventory_tool_event", {
        "id": uid(), "company_id": uid(), "tool_asset_id": asset_id,
        "event_type": "registered", "stock_transaction_line_id": None,
        "custody_handover_line_id": None, "missing_investigation_id": None,
        "from_location_id": None, "from_employee_id": None,
        "to_employee_id": None, "occurred_at": "2026-12-01T08:00:00+11:00",
    })
    with pytest.raises(CrossDocumentValidationError, match="event .* asset belong to different companies"):
        validate_tool_custody_events(db)


def test_tool_event_rejects_stock_transaction_from_another_company():
    db = db_with_tables()
    company, asset_id, item_id, tx_id, line_id = [uid() for _ in range(5)]
    add_entity(db, "inventory_tool_asset", {
        "id": asset_id, "company_id": company, "item_id": item_id,
    })
    add_entity(db, "inventory_stock_transaction", {
        "id": tx_id, "company_id": uid(), "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": line_id, "movement_type": "issue", "tool_asset_id": asset_id,
            "item_id": item_id, "quantity": "1.000",
        }],
    })
    add_entity(db, "inventory_tool_event", {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "issued", "stock_transaction_line_id": line_id,
    })
    add_target(db, "inventory_stock_transaction", line_id, tx_id, company, item_id)
    with pytest.raises(CrossDocumentValidationError, match="event .* stock transaction belong to different companies"):
        validate_tool_custody_events(db)


def test_valid_tool_issue_event_matches_posted_issue_movement_and_request():
    db = db_with_tables()
    company, asset_id, item_id, tx_id, line_id = [uid() for _ in range(5)]
    issue_id, request_id, employee_id, project_id, location_id = [uid() for _ in range(5)]
    occurred = "2026-12-15T08:00:00+11:00"
    asset = {
        "id": asset_id, "company_id": company, "item_id": item_id,
        "registered_at": "2026-12-01T08:00:00+11:00",
        "status": "issued", "current_location_id": None,
        "current_custodian_employee_id": employee_id, "current_project_id": project_id,
    }
    tx = {
        "id": tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": line_id, "movement_type": "issue", "tool_asset_id": asset_id,
            "item_id": item_id, "quantity": "1.000", "from_location_id": location_id,
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": tx_id,
        "request_id": request_id, "status": "acknowledged",
        "issued_to_employee_id": employee_id, "location_id": location_id,
        "issued_at": occurred,
    }
    request = {"id": request_id, "company_id": company, "project_id": project_id}
    event = {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "issued", "stock_transaction_line_id": line_id,
        "from_location_id": location_id, "to_location_id": None,
        "from_employee_id": None, "to_employee_id": employee_id,
        "project_id": project_id, "occurred_at": occurred,
        "custody_handover_line_id": None, "missing_investigation_id": None,
    }
    for kind, value in (
        ("inventory_tool_asset", asset), ("inventory_stock_transaction", tx),
        ("inventory_stock_issue", issue), ("inventory_stock_request", request),
        ("inventory_tool_event", event),
    ):
        add_entity(db, kind, value)
    add_target(db, "inventory_stock_transaction", line_id, tx_id, company, item_id)
    validate_tool_custody_events(db)


def test_tool_issue_event_rejects_movement_for_a_different_asset():
    db = db_with_tables()
    company, asset_id, other_asset_id, item_id, tx_id, line_id = [uid() for _ in range(6)]
    issue_id, request_id, employee_id, project_id, location_id = [uid() for _ in range(5)]
    occurred = "2026-12-15T08:00:00+11:00"
    for asset in (
        {"id": asset_id, "company_id": company, "item_id": item_id},
        {"id": other_asset_id, "company_id": company, "item_id": item_id},
    ):
        add_entity(db, "inventory_tool_asset", asset)
    tx = {
        "id": tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": line_id, "movement_type": "issue", "tool_asset_id": other_asset_id,
            "item_id": item_id, "quantity": "1.000", "from_location_id": location_id,
        }],
    }
    issue = {
        "id": issue_id, "company_id": company, "stock_transaction_id": tx_id,
        "request_id": request_id, "status": "posted",
        "issued_to_employee_id": employee_id, "location_id": location_id,
        "issued_at": occurred,
    }
    request = {"id": request_id, "company_id": company, "project_id": project_id}
    event = {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "issued", "stock_transaction_line_id": line_id,
        "from_location_id": location_id, "to_location_id": None,
        "from_employee_id": None, "to_employee_id": employee_id,
        "project_id": project_id, "occurred_at": occurred,
        "custody_handover_line_id": None, "missing_investigation_id": None,
    }
    for kind, value in (
        ("inventory_stock_transaction", tx), ("inventory_stock_issue", issue),
        ("inventory_stock_request", request), ("inventory_tool_event", event),
    ):
        add_entity(db, kind, value)
    add_target(db, "inventory_stock_transaction", line_id, tx_id, company, item_id)
    with pytest.raises(CrossDocumentValidationError, match="same tool asset"):
        validate_tool_custody_events(db)


def test_valid_handover_event_matches_acknowledged_handover_line():
    db = db_with_tables()
    company, asset_id, item_id, handover_id, line_id = [uid() for _ in range(5)]
    outgoing, incoming, project = uid(), uid(), uid()
    acknowledged = "2026-12-15T16:00:00+11:00"
    asset = {
        "id": asset_id, "company_id": company, "item_id": item_id,
        "asset_tag": "TOOL-001",
        "status": "issued", "current_custodian_employee_id": incoming,
        "current_project_id": project,
    }
    line = {
        "id": line_id, "tool_asset_id": asset_id, "asset_tag": "TOOL-001",
        "from_employee_id": outgoing, "to_employee_id": incoming,
    }
    handover = {
        "id": handover_id, "company_id": company, "status": "acknowledged",
        "project_id": project, "outgoing_employee_id": outgoing,
        "incoming_employee_id": incoming, "acknowledged_at": acknowledged,
        "lines": [line],
    }
    event = {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "handed_over", "custody_handover_line_id": line_id,
        "from_employee_id": outgoing, "to_employee_id": incoming,
        "project_id": project, "from_location_id": None, "to_location_id": None,
        "stock_transaction_line_id": None, "missing_investigation_id": None,
        "occurred_at": acknowledged,
    }
    for kind, value in (
        ("inventory_tool_asset", asset),
        ("inventory_tool_custody_handover", handover),
        ("inventory_tool_event", event),
    ):
        add_entity(db, kind, value)
    add_target(db, "inventory_tool_custody_handover", line_id, handover_id, company, item_id)
    validate_tool_custody_events(db)


def test_missing_report_event_must_match_open_investigation():
    db = db_with_tables()
    company, asset_id, item_id, investigation_id = [uid() for _ in range(4)]
    project, custodian = uid(), uid()
    reported = "2026-12-15T09:00:00+11:00"
    asset = {"id": asset_id, "company_id": company, "item_id": item_id}
    issue_tx_id, last_issue_line_id = uid(), uid()
    issue_tx = {
        "id": issue_tx_id, "company_id": company, "transaction_type": "issue",
        "status": "posted", "lines": [{
            "id": last_issue_line_id, "movement_type": "issue",
            "tool_asset_id": asset_id, "item_id": item_id, "quantity": "1.000",
        }],
    }
    investigation = {
        "id": investigation_id, "company_id": company, "tool_asset_id": asset_id,
        "project_id": project, "last_issue_transaction_line_id": last_issue_line_id,
        "last_known_custodian_employee_id": custodian,
        "status": "open", "reported_at": reported, "resolved_at": None,
    }
    event = {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "missing_reported", "missing_investigation_id": investigation_id,
        "project_id": project, "from_employee_id": uid(), "to_employee_id": None,
        "from_location_id": None, "to_location_id": None,
        "stock_transaction_line_id": None, "custody_handover_line_id": None,
        "occurred_at": reported,
    }
    for kind, value in (
        ("inventory_tool_asset", asset),
        ("inventory_stock_transaction", issue_tx),
        ("inventory_tool_missing_investigation", investigation),
        ("inventory_tool_event", event),
    ):
        add_entity(db, kind, value)
    add_target(db, "inventory_stock_transaction", last_issue_line_id, issue_tx_id, company, item_id)
    with pytest.raises(CrossDocumentValidationError, match="investigation lifecycle"):
        validate_tool_custody_events(db)


def test_valid_tool_return_event_matches_posted_return_movement():
    db = db_with_tables()
    company, asset_id, item_id, tx_id, movement_id = [uid() for _ in range(5)]
    return_id, return_line_id, location_id = uid(), uid(), uid()
    occurred = "2026-12-15T17:00:00+11:00"
    asset = {
        "id": asset_id, "company_id": company, "item_id": item_id,
        "status": "in_stock", "current_location_id": location_id,
        "current_custodian_employee_id": None, "current_project_id": None,
    }
    movement = {
        "id": movement_id, "movement_type": "return", "tool_asset_id": asset_id,
        "item_id": item_id, "quantity": "1.000", "return_line_id": return_line_id,
        "to_location_id": location_id,
    }
    tx = {
        "id": tx_id, "company_id": company, "transaction_type": "return",
        "status": "posted", "lines": [movement],
    }
    return_line = {"id": return_line_id, "item_id": item_id}
    return_doc = {
        "id": return_id, "company_id": company, "status": "posted",
        "stock_transaction_id": tx_id, "returned_at": occurred,
        "lines": [return_line],
    }
    event = {
        "id": uid(), "company_id": company, "tool_asset_id": asset_id,
        "event_type": "returned", "stock_transaction_line_id": movement_id,
        "from_employee_id": uid(), "to_employee_id": None,
        "from_location_id": None, "to_location_id": location_id,
        "project_id": None, "occurred_at": occurred,
        "custody_handover_line_id": None, "missing_investigation_id": None,
    }
    for kind, value in (
        ("inventory_tool_asset", asset),
        ("inventory_stock_transaction", tx),
        ("inventory_stock_return", return_doc),
        ("inventory_tool_event", event),
    ):
        add_entity(db, kind, value)
    add_target(db, "inventory_stock_transaction", movement_id, tx_id, company, item_id)
    add_target(db, "inventory_stock_return", return_line_id, return_id, company, item_id)
    validate_tool_custody_events(db)

@pytest.mark.parametrize(
    ("event_type", "source_field", "error_fragment"),
    [
        ("registered", "tool_asset_id", "more than one registration event"),
        ("issued", "stock_transaction_line_id", "repeat stock movement"),
        ("handed_over", "custody_handover_line_id", "repeat custody handover line"),
        ("missing_reported", "missing_investigation_id", "repeat investigation"),
    ],
)
def test_tool_event_partial_unique_indexes_reject_duplicate_keys(
    event_type, source_field, error_fragment
):
    db = db_with_tables()
    company_id = uid()
    shared_value = uid()
    for _ in range(2):
        event = {
            "id": uid(),
            "company_id": company_id,
            "tool_asset_id": shared_value if source_field == "tool_asset_id" else uid(),
            "event_type": event_type,
            "stock_transaction_line_id": None,
            "custody_handover_line_id": None,
            "missing_investigation_id": None,
        }
        if source_field != "tool_asset_id":
            event[source_field] = shared_value
        add_entity(db, "inventory_tool_event", event)

    with pytest.raises(CrossDocumentValidationError, match=error_fragment):
        validate_tool_custody_events(db)


def test_tool_event_partial_unique_indexes_remain_company_scoped():
    db = db_with_tables()
    shared_asset_id = uid()
    for company_id in (uid(), uid()):
        add_entity(db, "inventory_tool_event", {
            "id": uid(),
            "company_id": company_id,
            "tool_asset_id": shared_asset_id,
            "event_type": "registered",
            "stock_transaction_line_id": None,
            "custody_handover_line_id": None,
            "missing_investigation_id": None,
        })

    validate_tool_custody_events(db)

