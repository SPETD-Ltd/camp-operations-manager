import hashlib
import json
import os
import stat
import sqlite3
import uuid

import pytest

from camp_replica import (
    EncryptionUnavailable, ReplicaIntegrityError, ReplicaStore,
    UnsupportedSchemaError, manifest_sha256, SUPPORTED_ENTITY_SCHEMAS,
)
from camp_replica import store as store_module

COMPANY = str(uuid.uuid4())
DEVICE = str(uuid.uuid4())
ENTITY = str(uuid.uuid4())
SNAPSHOT = str(uuid.uuid4())
SCHEMAS = {"employee": {1}, "project": {1}}


def employee_payload(entity_id=ENTITY, *, first_name="Solomon", last_name="Example",
                      preferred_name=None, is_active=True):
    return {
        "id": entity_id,
        "company_id": COMPANY,
        "employee_number": "EMP001",
        "first_name": first_name,
        "last_name": last_name,
        "preferred_name": preferred_name,
        "is_active": is_active,
    }


def item(ordinal=0, entity_id=ENTITY, payload=None, entity_revision=0):
    complete = employee_payload(entity_id)
    if payload is not None:
        complete.update(payload)
    complete["id"] = entity_id
    return {
        "ordinal": ordinal, "entity_type": "employee", "schema_version": 1,
        "entity_revision": entity_revision, "entity_id": entity_id,
        "payload": complete,
    }


def add_page(store, **kwargs):
    stage = store.snapshot_metadata(kwargs["snapshot_id"])
    return store.add_snapshot_page(
        **kwargs, snapshot_revision=stage["snapshot_revision"],
        item_count=stage["item_count"], manifest_digest=stage["manifest_sha256"],
    )


def make_store():
    db = sqlite3.connect(":memory:", isolation_level=None)
    return ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)


def test_database_path_is_none_for_in_memory_replica():
    store = make_store()
    assert store.database_path is None
    store.close()


def test_database_path_is_absolute_for_file_backed_replica(tmp_path):
    database_path = tmp_path / "replica.db"
    db = sqlite3.connect(database_path, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)

    assert store.database_path == str(database_path.resolve())
    store.close()


def install(store, items=None, revision=10, snapshot_id=SNAPSHOT):
    items = items if items is not None else [item()]
    digest = manifest_sha256(items)
    store.begin_snapshot(
        company_id=COMPANY, device_id=DEVICE, snapshot_id=snapshot_id,
        snapshot_revision=revision, item_count=len(items), manifest_digest=digest,
        page_size=2,
    )
    if items:
        add_page(store, snapshot_id=snapshot_id, offset=0, page_size=2, items=items)
    assert store.install_snapshot(snapshot_id) == revision
    store.mark_snapshot_acknowledged(snapshot_id=snapshot_id, manifest_digest=digest)
    return digest


def event(revision, *, operation="update", entity_revision=1, payload=None, entity_id=ENTITY):
    return {
        "id": str(uuid.uuid4()), "company_revision": revision,
        "entity_type": "employee", "entity_id": entity_id,
        "entity_revision": entity_revision, "operation_type": operation,
        "is_tombstone": operation == "delete", "schema_version": 1,
        "payload": {"first_name": "Updated"} if payload is None else payload,
        "actor_user_id": str(uuid.uuid4()), "origin_device_id": None,
        "source_change_id": None, "occurred_at": "2026-12-07T00:00:00+00:00",
        "recorded_at": "2026-12-07T00:00:01+00:00",
    }


def test_snapshot_metadata_respects_server_item_and_page_limits():
    store = make_store()

    with pytest.raises(ReplicaIntegrityError, match="item-count limit"):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=str(uuid.uuid4()),
            snapshot_revision=1,
            item_count=100_001,
            manifest_digest="0" * 64,
            page_size=1,
        )

    with pytest.raises(ReplicaIntegrityError, match="page size exceeds"):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=str(uuid.uuid4()),
            snapshot_revision=1,
            item_count=1,
            manifest_digest="0" * 64,
            page_size=501,
        )

    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging"
    ).fetchone()[0] == 0
    store.close()


def test_snapshot_pages_enforce_total_utf8_manifest_byte_limit(monkeypatch):
    store = make_store()
    values = [
        item(0, str(uuid.uuid4()), {"first_name": "First"}),
        item(1, str(uuid.uuid4()), {"first_name": "Second"}),
    ]
    digest = manifest_sha256(values)
    one_item_bytes = len(store_module.canonical_json([values[0]]).encode("utf-8"))
    monkeypatch.setattr(store_module, "SNAPSHOT_MAX_BYTES", one_item_bytes)

    store.begin_snapshot(
        company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
        snapshot_revision=3, item_count=2, manifest_digest=digest, page_size=1,
    )
    add_page(
        store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=values[:1]
    )
    # A lost acknowledgement and exact page replay must not consume the byte
    # budget twice.
    add_page(
        store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=values[:1]
    )
    with pytest.raises(ReplicaIntegrityError, match="total byte-size limit"):
        add_page(
            store, snapshot_id=SNAPSHOT, offset=1, page_size=1, items=values[1:]
        )

    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_items WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0] == 1
    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_pages WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0] == 1
    stored_bytes = store._db.execute(
        "SELECT total_bytes FROM snapshot_staging WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0]
    assert stored_bytes == len(store_module.canonical_json(values[:1][0]).encode("utf-8"))
    store.close()


def test_snapshot_install_rechecks_total_manifest_byte_limit(monkeypatch):
    store = make_store()
    install(store)

    second = str(uuid.uuid4())
    values = [
        item(0, str(uuid.uuid4()), {"first_name": "A" * 200}),
        item(1, str(uuid.uuid4()), {"first_name": "B" * 200}),
    ]
    digest = manifest_sha256(values)
    manifest_bytes = len(store_module.canonical_json(values).encode("utf-8"))

    store.begin_snapshot(
        company_id=COMPANY, device_id=DEVICE, snapshot_id=second,
        snapshot_revision=11, item_count=2, manifest_digest=digest, page_size=1,
    )
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values[:1])
    add_page(store, snapshot_id=second, offset=1, page_size=1, items=values[1:])

    monkeypatch.setattr(store_module, "SNAPSHOT_MAX_BYTES", manifest_bytes - 1)
    with pytest.raises(ReplicaIntegrityError, match="total byte-size limit"):
        store.install_snapshot(second)

    assert store.metadata()["active_snapshot_id"] == SNAPSHOT
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert store.snapshot_metadata(second)["status"] == "receiving"
    store.close()


def test_snapshot_install_rejects_inconsistent_staged_byte_counter():
    store = make_store()
    values = [item()]
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
        snapshot_revision=3, item_count=1, manifest_digest=digest, page_size=1,
    )
    add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=values)
    store._db.execute(
        "UPDATE snapshot_staging SET total_bytes = total_bytes + 1 WHERE snapshot_id = ?",
        (SNAPSHOT,),
    )

    with pytest.raises(ReplicaIntegrityError, match="byte counter"):
        store.install_snapshot(SNAPSHOT)

    assert store.metadata() is None
    assert store.snapshot_metadata(SNAPSHOT)["status"] == "receiving"
    store.close()


def test_legacy_snapshot_staging_bytes_are_backfilled_during_schema_upgrade():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute(
        """
        CREATE TABLE snapshot_staging (
            snapshot_id TEXT PRIMARY KEY,
            company_id TEXT NOT NULL,
            device_id TEXT NOT NULL,
            snapshot_revision INTEGER NOT NULL,
            item_count INTEGER NOT NULL,
            manifest_sha256 TEXT NOT NULL,
            page_size INTEGER NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    db.execute(
        """
        CREATE TABLE snapshot_staging_items (
            snapshot_id TEXT NOT NULL,
            ordinal INTEGER NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            schema_version INTEGER NOT NULL,
            entity_revision INTEGER NOT NULL,
            payload_json TEXT NOT NULL,
            item_json TEXT NOT NULL
        )
        """
    )
    legacy_item = item()
    legacy_json = store_module.canonical_json(legacy_item)
    db.execute(
        "INSERT INTO snapshot_staging VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (SNAPSHOT, COMPANY, DEVICE, 3, 1, manifest_sha256([legacy_item]), 1, "receiving"),
    )
    db.execute(
        "INSERT INTO snapshot_staging_items VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            SNAPSHOT, 0, "employee", ENTITY, 1, 0,
            store_module.canonical_json(legacy_item["payload"]), legacy_json,
        ),
    )
    db.execute("PRAGMA user_version = 1")

    store = ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)

    assert store._db.execute(
        "SELECT total_bytes FROM snapshot_staging WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0] == len(legacy_json.encode("utf-8"))
    assert store._db.execute("PRAGMA user_version").fetchone()[0] == 2
    store.close()


def test_snapshot_is_installed_and_acknowledged_only_after_commit():
    store = make_store()
    digest = install(store)
    assert store.encrypted is False  # test adapter is explicitly not production storage
    assert store.metadata()["state"] == "ready"
    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.metadata()["last_acknowledged_company_revision"] == 10
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert digest == store.metadata()["manifest_sha256"]


def test_snapshot_pages_are_idempotent_but_not_mutable():
    store = make_store()
    values = [item(0), item(1, str(uuid.uuid4()), {"first_name": "Brian"})]
    digest = manifest_sha256(values)
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
                         snapshot_revision=3, item_count=2, manifest_digest=digest, page_size=2)
    add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=2, items=values)
    add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=2, items=values)
    changed = [dict(values[0], payload={"first_name": "Tampered"}), values[1]]
    with pytest.raises(ReplicaIntegrityError):
        add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=2, items=changed)


def test_incomplete_snapshot_does_not_replace_active_replica():
    store = make_store()
    install(store)
    second = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "New"}),
              item(1, str(uuid.uuid4()), {"first_name": "Other"})]
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=second,
                         snapshot_revision=11, item_count=2, manifest_digest=manifest_sha256(values), page_size=1)
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values[:1])
    with pytest.raises(ReplicaIntegrityError, match="incomplete"):
        store.install_snapshot(second)
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert store.metadata()["active_snapshot_id"] == SNAPSHOT


def test_manifest_mismatch_does_not_replace_active_replica():
    store = make_store()
    install(store)
    second = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "New"})]
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=second,
                         snapshot_revision=11, item_count=1, manifest_digest="0" * 64, page_size=1)
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values)
    with pytest.raises(ReplicaIntegrityError, match="SHA-256"):
        store.install_snapshot(second)
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"


def test_delta_update_merges_partial_payload_and_advances_revision():
    store = make_store()
    install(store)
    change = event(11, entity_revision=1, payload={"preferred_name": "Sol"})
    assert store.apply_delta_batch([change]) == 11
    result = store.get_entity("employee", ENTITY)
    assert result["payload"]["first_name"] == "Solomon"
    assert result["payload"]["preferred_name"] == "Sol"
    assert result["entity_revision"] == 1
    assert store.metadata()["last_applied_company_revision"] == 11


def test_delta_replay_is_idempotent_after_lost_acknowledgement():
    store = make_store()
    install(store)
    change = event(11, entity_revision=1)
    assert store.apply_delta_batch([change]) == 11
    assert store.apply_delta_batch([change]) == 11
    assert store.mark_acknowledged(11) == 11
    assert store.mark_acknowledged(11) == 11


def test_same_revision_with_different_contents_stops_replica():
    store = make_store()
    install(store)
    change = event(11, entity_revision=1)
    store.apply_delta_batch([change])
    tampered = dict(change, payload={"first_name": "Different"})
    with pytest.raises(ReplicaIntegrityError, match="unknown or has different"):
        store.apply_delta_batch([tampered])


def test_revision_gap_rolls_back_entire_batch():
    store = make_store()
    install(store)
    first = event(11, entity_revision=1)
    second = event(13, entity_revision=2)
    with pytest.raises(ReplicaIntegrityError, match="not contiguous"):
        store.apply_delta_batch([first, second])
    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", ENTITY)["entity_revision"] == 0


def test_entity_revision_gap_rolls_back_entire_batch():
    store = make_store()
    install(store)
    change = event(11, entity_revision=2)
    with pytest.raises(ReplicaIntegrityError, match="Entity revision"):
        store.apply_delta_batch([change])
    assert store.metadata()["last_applied_company_revision"] == 10


def test_delta_requires_snapshot_acknowledgement_first():
    store = make_store()
    values = [item()]
    digest = manifest_sha256(values)
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
                         snapshot_revision=10, item_count=1, manifest_digest=digest, page_size=1)
    add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=values)
    store.install_snapshot(SNAPSHOT)
    with pytest.raises(ReplicaIntegrityError, match="not ready"):
        store.apply_delta_batch([])


def test_unsupported_entity_schema_fails_closed():
    store = make_store()
    unsupported = dict(item(), schema_version=2)
    digest = manifest_sha256([unsupported])
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
                         snapshot_revision=1, item_count=1, manifest_digest=digest, page_size=1)
    with pytest.raises(UnsupportedSchemaError):
        add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=[unsupported])


def test_delete_creates_local_tombstone_not_silent_physical_purge():
    store = make_store()
    install(store)
    change = event(11, operation="delete", entity_revision=1, payload={})
    assert store.apply_delta_batch([change]) == 11
    entity = store.get_entity("employee", ENTITY)
    assert entity["is_tombstone"] is True
    assert entity["entity_revision"] == 1


def test_create_event_adds_new_entity_at_revision_one():
    store = make_store()
    install(store)
    new_id = str(uuid.uuid4())
    change = event(11, operation="create", entity_revision=1,
                   payload=employee_payload(new_id, first_name="New employee"),
                   entity_id=new_id)
    assert store.apply_delta_batch([change]) == 11
    assert store.get_entity("employee", new_id)["payload"]["first_name"] == "New employee"


def test_acknowledgement_cannot_exceed_durable_applied_cursor():
    store = make_store()
    install(store)
    with pytest.raises(ReplicaIntegrityError, match="outside"):
        store.mark_acknowledged(11)
    assert store.metadata()["last_acknowledged_company_revision"] == 10


def test_new_snapshot_replaces_old_journal_and_cannot_roll_back_cursor():
    store = make_store()
    install(store)
    store.apply_delta_batch([event(11, entity_revision=1)])
    second = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "Fresh baseline"}, 1)]
    digest = manifest_sha256(values)
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=second,
                         snapshot_revision=12, item_count=1, manifest_digest=digest, page_size=1)
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values)
    store.install_snapshot(second)
    assert store.metadata()["last_applied_company_revision"] == 12
    with pytest.raises(ReplicaIntegrityError, match="not ready"):
        store.apply_delta_batch([])
    store.mark_snapshot_acknowledged(snapshot_id=second, manifest_digest=digest)
    assert store.metadata()["last_acknowledged_company_revision"] == 12


def test_snapshot_older_than_locally_committed_cursor_is_rejected():
    store = make_store()
    install(store)
    store.apply_delta_batch([event(11, entity_revision=1)])
    older = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "Stale"})]
    digest = manifest_sha256(values)
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=older,
                         snapshot_revision=10, item_count=1, manifest_digest=digest, page_size=1)
    add_page(store, snapshot_id=older, offset=0, page_size=1, items=values)
    with pytest.raises(ReplicaIntegrityError, match="older than the locally committed"):
        store.install_snapshot(older)
    assert store.metadata()["last_applied_company_revision"] == 11


def test_delta_requires_boolean_tombstone_and_valid_actor_identity():
    store = make_store()
    install(store)
    malformed = dict(event(11, entity_revision=1), is_tombstone="false")
    with pytest.raises(ReplicaIntegrityError, match="tombstone"):
        store.apply_delta_batch([malformed])
    malformed = dict(event(11, entity_revision=1), actor_user_id="not-a-uuid")
    with pytest.raises(ReplicaIntegrityError, match="actor UUID"):
        store.apply_delta_batch([malformed])
    assert store.metadata()["last_applied_company_revision"] == 10


def test_snapshot_page_metadata_must_match_staged_manifest():
    store = make_store()
    values = [item()]
    digest = manifest_sha256(values)
    store.begin_snapshot(company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
                         snapshot_revision=10, item_count=1, manifest_digest=digest, page_size=1)
    with pytest.raises(ReplicaIntegrityError, match="page metadata"):
        store.add_snapshot_page(snapshot_id=SNAPSHOT, offset=0, page_size=1,
                                snapshot_revision=9, item_count=1,
                                manifest_digest=digest, items=values)



@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("snapshot_revision", True),
        ("item_count", True),
    ],
)
def test_snapshot_page_rejects_boolean_manifest_integers(field, value):
    store = make_store()
    values = [item()]
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=SNAPSHOT,
        snapshot_revision=10,
        item_count=1,
        manifest_digest=digest,
        page_size=1,
    )

    arguments = {
        "snapshot_id": SNAPSHOT,
        "offset": 0,
        "page_size": 1,
        "snapshot_revision": 10,
        "item_count": 1,
        "manifest_digest": digest,
        "items": values,
    }
    arguments[field] = value
    with pytest.raises(ReplicaIntegrityError, match="integer"):
        store.add_snapshot_page(**arguments)

    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_items WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0] == 0
    store.close()

def test_client_registry_covers_all_40_backend_gm_delivery_entities():
    assert len(SUPPORTED_ENTITY_SCHEMAS) == 40
    assert {"employment_period", "employment_status_event"} <= set(SUPPORTED_ENTITY_SCHEMAS)
    assert all(versions == frozenset({1}) for versions in SUPPORTED_ENTITY_SCHEMAS.values())
    assert "employee" in SUPPORTED_ENTITY_SCHEMAS
    assert "inventory_stock_issue" in SUPPORTED_ENTITY_SCHEMAS
    assert "inventory_stock_return" in SUPPORTED_ENTITY_SCHEMAS
    assert "payroll_rate" not in SUPPORTED_ENTITY_SCHEMAS


def test_workforce_requirement_visibility_uses_required_position_id():
    from camp_replica.payload_validation import PayloadValidationError, _validate_visibility

    payload = {
        "required_position_id": str(uuid.uuid4()),
        "position_visibility": "visible",
        "competency_definition_id": None,
        "competency_visibility": "none",
        "authorisation_definition_id": None,
        "authorisation_visibility": "none",
    }
    _validate_visibility(payload, "task_workforce_requirement")

    invalid = dict(payload, position_visibility="restricted")
    with pytest.raises(PayloadValidationError, match="must be null when reference is not visible"):
        _validate_visibility(invalid, "task_workforce_requirement")


def test_create_event_rejects_incomplete_delivery_projection():
    store = make_store()
    install(store)

    new_id = str(uuid.uuid4())
    payload = employee_payload(new_id)
    del payload["last_name"]

    change = event(
        11,
        operation="create",
        entity_revision=1,
        payload=payload,
        entity_id=new_id,
    )

    with pytest.raises(ReplicaIntegrityError, match="missing fields"):
        store.apply_delta_batch([change])

    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", new_id) is None


def test_create_event_rejects_payload_identity_mismatch():
    store = make_store()
    install(store)

    envelope_id = str(uuid.uuid4())
    payload_id = str(uuid.uuid4())

    change = event(
        11,
        operation="create",
        entity_revision=1,
        payload=employee_payload(payload_id),
        entity_id=envelope_id,
    )

    with pytest.raises(ReplicaIntegrityError, match="identity"):
        store.apply_delta_batch([change])

    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", envelope_id) is None


def test_update_rejects_null_for_required_field_without_mutating_entity():
    store = make_store()
    install(store)

    change = event(
        11,
        operation="update",
        entity_revision=1,
        payload={"first_name": None},
    )

    with pytest.raises(ReplicaIntegrityError, match="null is not allowed"):
        store.apply_delta_batch([change])

    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert store.get_entity("employee", ENTITY)["entity_revision"] == 0


def test_invalid_later_event_rolls_back_entire_delta_batch():
    store = make_store()
    install(store)

    valid_change = event(
        11,
        operation="update",
        entity_revision=1,
        payload={"first_name": "Should roll back"},
    )
    invalid_change = event(
        12,
        operation="update",
        entity_revision=2,
        payload={"first_name": None},
    )

    with pytest.raises(ReplicaIntegrityError, match="null is not allowed"):
        store.apply_delta_batch([valid_change, invalid_change])

    assert store.metadata()["last_applied_company_revision"] == 10

    entity = store.get_entity("employee", ENTITY)
    assert entity["payload"]["first_name"] == "Solomon"
    assert entity["entity_revision"] == 0
    assert entity["is_tombstone"] is False


def test_delete_rejects_nonempty_business_payload_without_tombstoning():
    store = make_store()
    install(store)

    change = event(
        11,
        operation="delete",
        entity_revision=1,
        payload={"first_name": "Must not be accepted"},
    )

    with pytest.raises(ReplicaIntegrityError, match="Delete event payload"):
        store.apply_delta_batch([change])

    assert store.metadata()["last_applied_company_revision"] == 10

    entity = store.get_entity("employee", ENTITY)
    assert entity["is_tombstone"] is False
    assert entity["entity_revision"] == 0
    assert entity["payload"]["first_name"] == "Solomon"


def test_snapshot_rejects_payload_identity_mismatch_before_staging():
    store = make_store()

    envelope_id = ENTITY
    payload_id = str(uuid.uuid4())
    malformed = item(entity_id=envelope_id)
    malformed["payload"]["id"] = payload_id

    digest = manifest_sha256([malformed])
    store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=SNAPSHOT,
        snapshot_revision=10,
        item_count=1,
        manifest_digest=digest,
        page_size=1,
    )

    with pytest.raises(ReplicaIntegrityError, match="identity"):
        add_page(
            store,
            snapshot_id=SNAPSHOT,
            offset=0,
            page_size=1,
            items=[malformed],
        )

    staged = store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_items WHERE snapshot_id = ?",
        (SNAPSHOT,),
    ).fetchone()[0]
    assert staged == 0
    assert store.metadata() is None


def test_delete_rejects_integer_one_as_deleted_boolean():
    store = make_store()
    install(store)

    change = event(
        11,
        operation="delete",
        entity_revision=1,
        payload={"deleted": 1},
    )

    with pytest.raises(ReplicaIntegrityError, match="Delete event payload"):
        store.apply_delta_batch([change])

    assert store.metadata()["last_applied_company_revision"] == 10
    entity = store.get_entity("employee", ENTITY)
    assert entity["is_tombstone"] is False

def test_snapshot_rejects_payload_from_another_company():
    store = make_store()
    other_company_id = str(uuid.uuid4())
    value = item(payload={"company_id": other_company_id})
    digest = manifest_sha256([value])
    store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=SNAPSHOT,
        snapshot_revision=1,
        item_count=1,
        manifest_digest=digest,
        page_size=1,
    )
    with pytest.raises(ReplicaIntegrityError, match="company"):
        add_page(
            store,
            snapshot_id=SNAPSHOT,
            offset=0,
            page_size=1,
            items=[value],
        )

def _make_pre_reference_index_database(path, *, entity_type="employee", payload=None):
    db = sqlite3.connect(path, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)
    value = employee_payload() if payload is None else payload
    store._db.execute(
        "INSERT INTO replica_entities VALUES (?, ?, 1, 0, ?, 0)",
        (entity_type, value["id"], json.dumps(value, sort_keys=True, separators=(",", ":"))),
    )
    store.close()

    legacy = sqlite3.connect(path, isolation_level=None)
    legacy.execute("DROP TABLE replica_reference_links")
    legacy.execute("DROP TABLE replica_reference_targets")
    legacy.execute("PRAGMA user_version = 0")
    legacy.close()


def test_legacy_local_store_rebuilds_reference_index_before_opening(tmp_path):
    path = tmp_path / "legacy-replica.sqlite"
    _make_pre_reference_index_database(path)

    db = sqlite3.connect(path, isolation_level=None)
    upgraded = ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)

    assert db.execute("PRAGMA user_version").fetchone()[0] == 2
    target = db.execute(
        "SELECT target_entity_type, target_id, target_path, root_entity_id, company_id "
        "FROM replica_reference_targets"
    ).fetchone()
    assert target == ("employee", ENTITY, "id", ENTITY, COMPANY)
    assert upgraded.reference_status_counts() == {
        "resolved": 0, "pending": 0, "external": 0,
    }
    upgraded.close()


def test_legacy_local_store_upgrade_fails_closed_and_rolls_back_on_missing_required_target(tmp_path):
    path = tmp_path / "legacy-invalid-replica.sqlite"
    transaction_id = str(uuid.uuid4())
    missing_item_id = str(uuid.uuid4())
    payload = {
        "id": transaction_id,
        "company_id": COMPANY,
        "lines": [{"id": str(uuid.uuid4()), "item_id": missing_item_id}],
    }
    _make_pre_reference_index_database(
        path, entity_type="inventory_stock_transaction", payload=payload,
    )

    db = sqlite3.connect(path, isolation_level=None)
    with pytest.raises(ReplicaIntegrityError, match="fresh complete snapshot"):
        ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)

    assert db.execute("PRAGMA user_version").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM replica_reference_targets").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM replica_reference_links").fetchone()[0] == 0
    assert db.execute(
        "SELECT COUNT(*) FROM replica_entities WHERE entity_type = 'inventory_stock_transaction'"
    ).fetchone()[0] == 1
    db.close()

def test_local_store_rejects_a_newer_schema_version(tmp_path):
    path = tmp_path / "future-replica.sqlite"
    db = sqlite3.connect(path, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(db, supported_schemas=SCHEMAS)
    db.execute("PRAGMA user_version = 3")
    store.close()

    newer_db = sqlite3.connect(path, isolation_level=None)
    with pytest.raises(UnsupportedSchemaError, match="newer than supported"):
        ReplicaStore.from_connection_for_tests(newer_db, supported_schemas=SCHEMAS)
    assert newer_db.execute("PRAGMA user_version").fetchone()[0] == 3
    newer_db.close()




def test_snapshot_install_runs_transfer_discrepancy_validation_atomically(monkeypatch):
    store = make_store()
    install(store)

    second = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "Replacement"})]
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=second,
        snapshot_revision=11,
        item_count=1,
        manifest_digest=digest,
        page_size=1,
    )
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values)

    from camp_replica.cross_document_validation import CrossDocumentValidationError

    def reject_transfer_discrepancies(db):
        raise CrossDocumentValidationError("invalid transfer discrepancy")

    monkeypatch.setattr(
        "camp_replica.store.validate_transfer_discrepancy_documents",
        reject_transfer_discrepancies,
    )

    with pytest.raises(ReplicaIntegrityError, match="Snapshot reference integrity validation failed"):
        store.install_snapshot(second)

    assert store.metadata()["active_snapshot_id"] == SNAPSHOT
    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert store.get_entity("employee", values[0]["entity_id"]) is None
    staged_status = store._db.execute(
        "SELECT status FROM snapshot_staging WHERE snapshot_id = ?",
        (second,),
    ).fetchone()[0]
    assert staged_status == "receiving"


def test_commit_failure_rolls_back_and_releases_transaction():
    store = make_store()
    connection = store._db

    class CommitFailingConnection:
        def __init__(self, wrapped):
            self._wrapped = wrapped

        def __getattr__(self, name):
            return getattr(self._wrapped, name)

        def commit(self):
            raise sqlite3.OperationalError("disk I/O error")

    store._db = CommitFailingConnection(connection)

    with pytest.raises(sqlite3.OperationalError, match="disk I/O error"):
        with store._transaction() as db:
            db.execute(
                "INSERT INTO replica_entities VALUES (?, ?, ?, ?, ?, 0)",
                ("employee", str(uuid.uuid4()), 1, 1, "{}"),
            )

    assert connection.in_transaction is False
    assert connection.execute("SELECT COUNT(*) FROM replica_entities").fetchone()[0] == 0
    store.close()

def test_delta_commit_failure_is_not_visible_after_reopen_and_can_be_retried(tmp_path):
    db_path = tmp_path / "delta-commit-failure.sqlite"
    connection = sqlite3.connect(db_path, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(connection, supported_schemas=SCHEMAS)
    install(store)
    change = event(11, entity_revision=1)

    class FailOnceCommitConnection:
        def __init__(self, wrapped):
            self._wrapped = wrapped
            self._fail = True

        def __getattr__(self, name):
            return getattr(self._wrapped, name)

        def commit(self):
            if self._fail:
                self._fail = False
                raise sqlite3.OperationalError("database or disk is full")
            return self._wrapped.commit()

    store._db = FailOnceCommitConnection(connection)
    with pytest.raises(sqlite3.OperationalError, match="disk is full"):
        store.apply_delta_batch([change])

    assert connection.in_transaction is False
    store.close()

    reopened = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(db_path, isolation_level=None), supported_schemas=SCHEMAS
    )
    assert reopened.metadata()["last_applied_company_revision"] == 10
    assert reopened.metadata()["last_acknowledged_company_revision"] == 10
    assert reopened.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert reopened._db.execute(
        "SELECT COUNT(*) FROM replica_event_journal"
    ).fetchone()[0] == 0

    assert reopened.apply_delta_batch([change]) == 11
    assert reopened.get_entity("employee", ENTITY)["payload"]["first_name"] == "Updated"
    assert reopened._db.execute(
        "SELECT COUNT(*) FROM replica_event_journal"
    ).fetchone()[0] == 1
    reopened.close()


def test_snapshot_install_rejects_corrupted_staged_page_digest_atomically():
    store = make_store()
    install(store)

    second = str(uuid.uuid4())
    values = [item(0, str(uuid.uuid4()), {"first_name": "Replacement"})]
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=second,
        snapshot_revision=11,
        item_count=1,
        manifest_digest=digest,
        page_size=1,
    )
    add_page(store, snapshot_id=second, offset=0, page_size=1, items=values)
    store._db.execute(
        "UPDATE snapshot_staging_pages SET page_sha256 = ? WHERE snapshot_id = ?",
        ("0" * 64, second),
    )

    with pytest.raises(ReplicaIntegrityError, match="page metadata or SHA-256"):
        store.install_snapshot(second)

    assert store.metadata()["active_snapshot_id"] == SNAPSHOT
    assert store.metadata()["last_applied_company_revision"] == 10
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    assert store.get_entity("employee", values[0]["entity_id"]) is None
    assert store.snapshot_metadata(second)["status"] == "receiving"
    store.close()



def test_abort_snapshot_discards_only_the_selected_receiving_stage():
    store = make_store()
    install(store)

    abandoned_id = str(uuid.uuid4())
    retained_id = str(uuid.uuid4())
    abandoned_items = [item(0, str(uuid.uuid4()), {"first_name": "Abandoned"})]
    retained_items = [item(0, str(uuid.uuid4()), {"first_name": "Retained"})]

    for snapshot_id, values in (
        (abandoned_id, abandoned_items),
        (retained_id, retained_items),
    ):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=snapshot_id,
            snapshot_revision=11,
            item_count=1,
            manifest_digest=manifest_sha256(values),
            page_size=1,
        )
        add_page(store, snapshot_id=snapshot_id, offset=0, page_size=1, items=values)

    assert store.abort_snapshot(abandoned_id) is True
    assert store.abort_snapshot(abandoned_id) is False
    assert store.snapshot_metadata(abandoned_id) is None
    assert store.snapshot_metadata(retained_id)["status"] == "receiving"
    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_pages WHERE snapshot_id = ?",
        (abandoned_id,),
    ).fetchone()[0] == 0
    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging_items WHERE snapshot_id = ?",
        (abandoned_id,),
    ).fetchone()[0] == 0
    assert store.metadata()["active_snapshot_id"] == SNAPSHOT
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    store.close()


def test_abort_snapshot_rejects_installed_snapshot_without_mutation():
    store = make_store()
    install(store)

    with pytest.raises(ReplicaIntegrityError, match="installed snapshot cannot be aborted"):
        store.abort_snapshot(SNAPSHOT)

    assert store.snapshot_metadata(SNAPSHOT)["status"] == "installed"
    assert store.metadata()["active_snapshot_id"] == SNAPSHOT
    assert store.get_entity("employee", ENTITY)["payload"]["first_name"] == "Solomon"
    store.close()


def test_receiving_snapshot_stages_are_discoverable_after_restart(tmp_path):
    db_path = tmp_path / "replica.sqlite"
    first_id = str(uuid.uuid4())
    second_id = str(uuid.uuid4())
    first_items = [
        item(0, str(uuid.uuid4()), {"employee_number": "EMP201"}),
        item(1, str(uuid.uuid4()), {"employee_number": "EMP202"}),
    ]
    second_items = [item(0, str(uuid.uuid4()), {"employee_number": "EMP203"})]

    store = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(db_path, isolation_level=None), supported_schemas=SCHEMAS
    )
    for snapshot_id, values, revision in (
        (first_id, first_items, 20),
        (second_id, second_items, 21),
    ):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=snapshot_id,
            snapshot_revision=revision,
            item_count=len(values),
            manifest_digest=manifest_sha256(values),
            page_size=1,
        )
    add_page(store, snapshot_id=first_id, offset=0, page_size=1, items=first_items[:1])
    store.close()

    resumed_store = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(db_path, isolation_level=None), supported_schemas=SCHEMAS
    )
    stages = {
        stage["snapshot_id"]: stage
        for stage in resumed_store.list_receiving_snapshots()
    }

    assert set(stages) == {first_id, second_id}
    assert stages[first_id]["company_id"] == COMPANY
    assert stages[first_id]["device_id"] == DEVICE
    assert stages[first_id]["snapshot_revision"] == 20
    assert stages[first_id]["item_count"] == 2
    assert stages[first_id]["manifest_sha256"] == manifest_sha256(first_items)
    assert stages[first_id]["page_size"] == 1
    assert stages[first_id]["received_page_offsets"] == [0]
    assert stages[first_id]["received_item_count"] == 1
    assert stages[second_id]["received_page_offsets"] == []
    assert stages[second_id]["received_item_count"] == 0
    assert all("items" not in stage and "payload" not in stage for stage in stages.values())

    original_total_bytes = stages[first_id]["total_bytes"]
    resumed_store._db.execute(
        "UPDATE snapshot_staging SET total_bytes = total_bytes + 1 WHERE snapshot_id = ?",
        (first_id,),
    )
    with pytest.raises(ReplicaIntegrityError, match="byte counter"):
        resumed_store.list_receiving_snapshots()
    resumed_store._db.execute(
        "UPDATE snapshot_staging SET total_bytes = ? WHERE snapshot_id = ?",
        (original_total_bytes, first_id),
    )

    assert resumed_store.abort_snapshot(second_id) is True
    assert [stage["snapshot_id"] for stage in resumed_store.list_receiving_snapshots()] == [first_id]
    resumed_store.close()


def test_snapshot_transfer_resumes_after_store_close_and_reopen(tmp_path):
    db_path = tmp_path / "replica.sqlite"
    snapshot_id = str(uuid.uuid4())
    values = [
        item(0, str(uuid.uuid4()), {"employee_number": "EMP101"}),
        item(1, str(uuid.uuid4()), {"employee_number": "EMP102"}),
    ]
    digest = manifest_sha256(values)

    first_store = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(db_path, isolation_level=None), supported_schemas=SCHEMAS
    )
    first_store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=snapshot_id,
        snapshot_revision=12,
        item_count=2,
        manifest_digest=digest,
        page_size=1,
    )
    add_page(first_store, snapshot_id=snapshot_id, offset=0, page_size=1, items=values[:1])
    first_store.close()

    resumed_store = ReplicaStore.from_connection_for_tests(
        sqlite3.connect(db_path, isolation_level=None), supported_schemas=SCHEMAS
    )
    resumed_store.begin_snapshot(
        company_id=COMPANY,
        device_id=DEVICE,
        snapshot_id=snapshot_id,
        snapshot_revision=12,
        item_count=2,
        manifest_digest=digest,
        page_size=1,
    )
    # A sender may safely retry the last page when its acknowledgement was lost.
    add_page(resumed_store, snapshot_id=snapshot_id, offset=0, page_size=1, items=values[:1])
    add_page(resumed_store, snapshot_id=snapshot_id, offset=1, page_size=1, items=values[1:])

    assert resumed_store.install_snapshot(snapshot_id) == 12
    assert resumed_store.metadata()["active_snapshot_id"] == snapshot_id
    assert resumed_store.get_entity("employee", values[0]["entity_id"]) is not None
    assert resumed_store.get_entity("employee", values[1]["entity_id"]) is not None
    resumed_store.close()




def test_encrypted_store_rejects_invalid_key_before_touching_disk(tmp_path):
    database_path = tmp_path / "replica.db"

    with pytest.raises(EncryptionUnavailable, match="32 random bytes"):
        ReplicaStore.open_encrypted(
            database_path,
            key=b"too-short",
            supported_schemas=SCHEMAS,
        )

    assert not database_path.exists()






def test_encrypted_store_creates_database_with_private_permissions(tmp_path):
    database_path = tmp_path / "replica.db"
    store = ReplicaStore.open_encrypted(
        database_path,
        key=b"k" * 32,
        supported_schemas=SCHEMAS,
    )
    try:
        assert stat.S_IMODE(database_path.stat().st_mode) == 0o600
    finally:
        store.close()


def test_encrypted_store_restricts_permissions_of_existing_database(tmp_path):
    database_path = tmp_path / "replica.db"
    database_path.write_bytes(b"")
    database_path.chmod(0o644)

    store = ReplicaStore.open_encrypted(
        database_path,
        key=b"k" * 32,
        supported_schemas=SCHEMAS,
    )
    try:
        assert stat.S_IMODE(database_path.stat().st_mode) == 0o600
    finally:
        store.close()


def test_encrypted_store_rejects_database_symlink_without_touching_target(tmp_path):
    if not hasattr(store_module.os, "O_NOFOLLOW"):
        pytest.skip("This platform does not expose O_NOFOLLOW.")

    target_path = tmp_path / "target.db"
    target_path.write_bytes(b"untouched")
    database_path = tmp_path / "replica.db"
    database_path.symlink_to(target_path)

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not securely prepare the encrypted replica database file",
    ):
        ReplicaStore.open_encrypted(
            database_path,
            key=b"k" * 32,
            supported_schemas=SCHEMAS,
        )

    assert target_path.read_bytes() == b"untouched"
    assert database_path.is_symlink()


def test_encrypted_store_sanitizes_wrong_key_errors_and_closes_connection(
    tmp_path, monkeypatch
):
    import sys
    from types import SimpleNamespace

    class Cursor:
        def __init__(self, value=None):
            self.value = value

        def fetchone(self):
            return self.value

    class RejectingConnection:
        def __init__(self):
            self.closed = False
            self.statements = []

        def execute(self, statement):
            self.statements.append(statement)
            if statement == "PRAGMA cipher_version":
                return Cursor(("4.6.1",))
            if statement == "SELECT count(*) FROM sqlite_master":
                raise RuntimeError(f"file is encrypted or is not a database: {tmp_path}")
            return Cursor()

        def close(self):
            self.closed = True
            raise RuntimeError("private connection close diagnostic")

    connection = RejectingConnection()
    fake_sqlcipher = SimpleNamespace(
        connect=lambda *args, **kwargs: connection
    )
    monkeypatch.setitem(
        sys.modules,
        "sqlcipher3",
        SimpleNamespace(dbapi2=fake_sqlcipher),
    )

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not unlock the encrypted replica database",
    ) as exc_info:
        ReplicaStore.open_encrypted(
            tmp_path / "replica.db",
            key=b"k" * 32,
            supported_schemas=SCHEMAS,
        )

    assert str(tmp_path) not in str(exc_info.value)
    assert "private" not in str(exc_info.value)
    assert connection.closed is True
    assert "PRAGMA journal_mode = WAL" not in connection.statements


def test_encrypted_store_rejects_driver_without_cipher_support_before_schema_writes(
    tmp_path, monkeypatch
):
    import sys
    from types import SimpleNamespace

    class Cursor:
        def fetchone(self):
            return None

    class PlainDriverConnection:
        def __init__(self):
            self.statements = []
            self.closed = False

        def execute(self, statement):
            self.statements.append(statement)
            return Cursor()

        def executescript(self, statement):
            raise AssertionError("Schema writes must not run without SQLCipher.")

        def close(self):
            self.closed = True

    connection = PlainDriverConnection()
    fake_sqlcipher = SimpleNamespace(
        connect=lambda *args, **kwargs: connection
    )
    monkeypatch.setitem(
        sys.modules,
        "sqlcipher3",
        SimpleNamespace(dbapi2=fake_sqlcipher),
    )

    with pytest.raises(EncryptionUnavailable, match="does not expose SQLCipher"):
        ReplicaStore.open_encrypted(
            tmp_path / "replica.db",
            key=b"k" * 32,
            supported_schemas=SCHEMAS,
        )

    assert connection.closed is True
    assert any("PRAGMA cipher_version" in item for item in connection.statements)
    assert not any("sqlite_master" in item for item in connection.statements)


def test_encrypted_store_refuses_plaintext_fallback_when_sqlcipher_is_missing(
    tmp_path, monkeypatch
):
    import sys

    database_path = tmp_path / "replica.db"
    monkeypatch.setitem(sys.modules, "sqlcipher3", None)

    with pytest.raises(EncryptionUnavailable, match="SQLCipher is not installed"):
        ReplicaStore.open_encrypted(
            database_path,
            key=b"k" * 32,
            supported_schemas=SCHEMAS,
        )

    assert not database_path.exists()


def test_delta_event_allows_nullable_actor_user_id():
    store = make_store()
    install(store)
    event_data = event(11, entity_revision=1)
    event_data["actor_user_id"] = None

    assert store.apply_delta_batch([event_data]) == 11
    assert store.metadata()["last_applied_company_revision"] == 11
    store.close()



@pytest.mark.parametrize("failure_point", ["fstat", "fchmod"])
def test_secure_database_file_sanitizes_descriptor_failures_and_close_errors(
    tmp_path, monkeypatch, failure_point
):
    database_path = tmp_path / "replica.db"
    original_open = store_module.os.open
    original_close = store_module.os.close
    opened_descriptor = None

    def record_open(path, flags, mode=0o777):
        nonlocal opened_descriptor
        descriptor = original_open(path, flags, mode)
        if str(path) == str(database_path):
            opened_descriptor = descriptor
        return descriptor

    def close_then_fail(descriptor):
        original_close(descriptor)
        if descriptor == opened_descriptor:
            raise OSError("private descriptor close diagnostic")

    monkeypatch.setattr(store_module.os, "open", record_open)
    monkeypatch.setattr(store_module.os, "close", close_then_fail)

    if failure_point == "fstat":
        def fail_fstat(descriptor):
            raise OSError("private descriptor inspection diagnostic")
        monkeypatch.setattr(store_module, "_fstat", fail_fstat)
    else:
        def fail_fchmod(descriptor, mode):
            raise OSError("private permission diagnostic")
        monkeypatch.setattr(store_module.os, "fchmod", fail_fchmod)

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not secure the encrypted replica database file permissions",
    ) as error:
        store_module._secure_database_file(database_path)

    assert "private" not in str(error.value)
    assert database_path.is_file()


def test_secure_database_file_close_failure_does_not_replace_success(
    tmp_path, monkeypatch
):
    database_path = tmp_path / "replica.db"
    original_open = store_module.os.open
    original_close = store_module.os.close
    opened_descriptor = None

    def record_open(path, flags, mode=0o777):
        nonlocal opened_descriptor
        descriptor = original_open(path, flags, mode)
        if str(path) == str(database_path):
            opened_descriptor = descriptor
        return descriptor

    def close_then_fail(descriptor):
        original_close(descriptor)
        if descriptor == opened_descriptor:
            raise OSError("private descriptor close diagnostic")

    monkeypatch.setattr(store_module.os, "open", record_open)
    monkeypatch.setattr(store_module.os, "close", close_then_fail)

    store_module._secure_database_file(database_path)

    assert database_path.is_file()
    assert stat.S_IMODE(database_path.stat().st_mode) == 0o600


def test_positive_integer_enforces_sqlite_signed_integer_boundaries():
    assert store_module._positive_int(
        store_module.SQLITE_INTEGER_MAX, "test integer"
    ) == store_module.SQLITE_INTEGER_MAX

    with pytest.raises(ReplicaIntegrityError, match="integer"):
        store_module._positive_int(
            store_module.SQLITE_INTEGER_MAX + 1, "test integer"
        )


def test_snapshot_revision_rejects_integer_outside_sqlite_range_before_write():
    store = make_store()

    with pytest.raises(ReplicaIntegrityError, match="snapshot revision integer"):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=SNAPSHOT,
            snapshot_revision=store_module.SQLITE_INTEGER_MAX + 1,
            item_count=0,
            manifest_digest=manifest_sha256([]),
            page_size=1,
        )

    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging"
    ).fetchone()[0] == 0
    store.close()


def test_delta_revision_rejects_integer_outside_sqlite_range_without_advancing_cursor():
    store = make_store()
    install(store)

    oversized = event(
        store_module.SQLITE_INTEGER_MAX + 1,
        entity_revision=1,
    )
    with pytest.raises(ReplicaIntegrityError, match="company revision integer"):
        store.apply_delta_batch([oversized])

    assert store.metadata()["last_applied_company_revision"] == 10
    assert store._db.execute(
        "SELECT COUNT(*) FROM replica_event_journal"
    ).fetchone()[0] == 0
    store.close()


@pytest.mark.parametrize("invalid_digest", [None, 123, b"0" * 64, ["0" * 64]])
def test_begin_snapshot_rejects_non_string_manifest_digest(invalid_digest):
    store = make_store()

    with pytest.raises(ReplicaIntegrityError, match="manifest digest"):
        store.begin_snapshot(
            company_id=COMPANY,
            device_id=DEVICE,
            snapshot_id=SNAPSHOT,
            snapshot_revision=1,
            item_count=0,
            manifest_digest=invalid_digest,
            page_size=1,
        )

    assert store._db.execute(
        "SELECT COUNT(*) FROM snapshot_staging"
    ).fetchone()[0] == 0
    store.close()



def test_encrypted_store_rejects_hard_linked_database_without_changing_target(
    tmp_path
):
    target_path = tmp_path / "existing-target.db"
    target_path.write_bytes(b"preserve this unrelated file")
    target_path.chmod(0o644)
    database_path = tmp_path / "replica.db"
    os.link(target_path, database_path)

    with pytest.raises(
        EncryptionUnavailable,
        match="regular, unaliased file",
    ):
        ReplicaStore.open_encrypted(
            database_path,
            key=b"k" * 32,
            supported_schemas=SCHEMAS,
        )

    assert target_path.read_bytes() == b"preserve this unrelated file"
    assert stat.S_IMODE(target_path.stat().st_mode) == 0o644
    assert target_path.stat().st_ino == database_path.stat().st_ino
    assert target_path.stat().st_nlink == 2


@pytest.mark.parametrize(
    "tamper_sql, parameters",
    [
        (
            "UPDATE snapshot_staging_items SET payload_json = replace(payload_json, 'Solomon', 'Corrupted')",
            (),
        ),
        (
            "UPDATE snapshot_staging_items SET entity_revision = entity_revision + 1",
            (),
        ),
        (
            "UPDATE snapshot_staging_items SET item_json = replace(item_json, ?, ?)",
            ('"ordinal":0', '"ordinal":0,"ordinal":0'),
        ),
    ],
)
def test_snapshot_install_rejects_inconsistent_stored_item_projections(
    tamper_sql, parameters
):
    store = make_store()
    values = [item()]
    digest = manifest_sha256(values)
    store.begin_snapshot(
        company_id=COMPANY, device_id=DEVICE, snapshot_id=SNAPSHOT,
        snapshot_revision=3, item_count=1, manifest_digest=digest, page_size=1,
    )
    add_page(store, snapshot_id=SNAPSHOT, offset=0, page_size=1, items=values)
    store._db.execute(tamper_sql, parameters)

    with pytest.raises(
        ReplicaIntegrityError, match="item contents failed integrity verification"
    ):
        store.install_snapshot(SNAPSHOT)

    assert store.metadata() is None
    assert store.snapshot_metadata(SNAPSHOT)["status"] == "receiving"
    assert store._db.execute(
        "SELECT COUNT(*) FROM replica_entities"
    ).fetchone()[0] == 0
    store.close()
