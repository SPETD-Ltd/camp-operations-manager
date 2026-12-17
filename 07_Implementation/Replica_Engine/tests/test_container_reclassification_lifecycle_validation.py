import json
import sqlite3
import uuid

import pytest

from camp_replica.cross_document_validation import (
    CrossDocumentValidationError,
    validate_container_reclassification_documents,
)


def uid():
    return str(uuid.uuid4())


def fixture(status, *, reviewed_at=None, posted_at=None, cancelled_at=None,
            transaction_id=None):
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
    record = {
        "id": uid(),
        "company_id": uid(),
        "status": status,
        "reviewed_at": reviewed_at,
        "posted_at": posted_at,
        "cancelled_at": cancelled_at,
        "posted_transaction_id": transaction_id,
        "lines": [],
    }
    db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 1, ?, 0)",
        (
            "inventory_container_reclassification",
            record["id"],
            json.dumps(record),
        ),
    )
    return db


@pytest.mark.parametrize(
    ("status", "evidence"),
    [
        ("draft", {}),
        ("reviewed", {"reviewed_at": "2026-12-17T01:00:00+00:00"}),
        (
            "posted",
            {
                "reviewed_at": "2026-12-17T01:00:00+00:00",
                "posted_at": "2026-12-17T02:00:00+00:00",
                "transaction_id": uid(),
            },
        ),
        ("cancelled", {"cancelled_at": "2026-12-17T01:00:00+00:00"}),
        (
            "cancelled",
            {
                "reviewed_at": "2026-12-17T01:00:00+00:00",
                "cancelled_at": "2026-12-17T02:00:00+00:00",
            },
        ),
    ],
)
def test_valid_reclassification_lifecycle_evidence_is_accepted(status, evidence):
    db = fixture(status, **evidence)
    validate_container_reclassification_documents(db)


@pytest.mark.parametrize(
    ("status", "evidence"),
    [
        ("draft", {"reviewed_at": "2026-12-17T01:00:00+00:00"}),
        ("draft", {"posted_at": "2026-12-17T01:00:00+00:00"}),
        ("draft", {"cancelled_at": "2026-12-17T01:00:00+00:00"}),
        ("draft", {"transaction_id": uid()}),
        ("reviewed", {}),
        ("reviewed", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "posted_at": "2026-12-17T02:00:00+00:00",
        }),
        ("reviewed", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "cancelled_at": "2026-12-17T02:00:00+00:00",
        }),
        ("reviewed", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "transaction_id": uid(),
        }),
        ("posted", {
            "posted_at": "2026-12-17T02:00:00+00:00",
            "transaction_id": uid(),
        }),
        ("posted", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "transaction_id": uid(),
        }),
        ("posted", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "posted_at": "2026-12-17T02:00:00+00:00",
            "cancelled_at": "2026-12-17T03:00:00+00:00",
            "transaction_id": uid(),
        }),
        ("posted", {
            "reviewed_at": "2026-12-17T01:00:00+00:00",
            "posted_at": "2026-12-17T02:00:00+00:00",
        }),
        ("cancelled", {}),
        ("cancelled", {
            "cancelled_at": "2026-12-17T01:00:00+00:00",
            "posted_at": "2026-12-17T02:00:00+00:00",
        }),
        ("cancelled", {
            "cancelled_at": "2026-12-17T01:00:00+00:00",
            "transaction_id": uid(),
        }),
    ],
)
def test_invalid_reclassification_lifecycle_evidence_is_rejected(status, evidence):
    db = fixture(status, **evidence)
    with pytest.raises(
        CrossDocumentValidationError,
        match="inconsistent lifecycle evidence",
    ):
        validate_container_reclassification_documents(db)
