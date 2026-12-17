from __future__ import annotations

import hashlib
import json
import os
import stat
import threading
import uuid

import pytest

import camp_replica.sync_client as sync_client
from camp_replica.sync_client import GMReplicaSyncClient, ReplicaSyncError
from camp_replica.transport import SyncHTTPError


COMPANY = "11111111-1111-4111-8111-111111111111"
DEVICE = "22222222-2222-4222-8222-222222222222"
SNAPSHOT = "33333333-3333-4333-8333-333333333333"
EVENT_ID = "44444444-4444-4444-8444-444444444444"
ENTITY_ID = "55555555-5555-4555-8555-555555555555"
ACTOR_ID = "66666666-6666-4666-8666-666666666666"
DIGEST = hashlib.sha256(b"[]").hexdigest()


class FakeStore:
    def __init__(self, ready=False, *, operations=None):
        self._metadata = None
        self.manifests = {}
        self.operations = operations if operations is not None else []
        self.receiving_snapshots = []
        self._revision = 5 if ready else 0
        self._acknowledged = 5 if ready else 0
        if ready:
            self._metadata = {
                "company_id": COMPANY, "device_id": DEVICE,
                "active_snapshot_id": SNAPSHOT, "manifest_sha256": DIGEST,
                "last_applied_company_revision": 5,
                "last_acknowledged_company_revision": 5, "state": "ready",
            }

    def metadata(self):
        return None if self._metadata is None else dict(self._metadata)

    def list_receiving_snapshots(self):
        return [dict(item) for item in self.receiving_snapshots]

    def abort_snapshot(self, snapshot_id):
        self.operations.append(("abort_snapshot", snapshot_id))
        self.receiving_snapshots = [
            item for item in self.receiving_snapshots
            if item["snapshot_id"] != snapshot_id
        ]
        return True

    def begin_snapshot(self, **kwargs):
        self.operations.append("begin_snapshot")
        self.manifests[kwargs["snapshot_id"]] = {
            "company_id": kwargs["company_id"], "device_id": kwargs["device_id"],
            "snapshot_revision": kwargs["snapshot_revision"],
            "item_count": kwargs["item_count"], "manifest_sha256": kwargs["manifest_digest"],
            "page_size": kwargs["page_size"], "status": "receiving",
        }

    def snapshot_metadata(self, snapshot_id):
        return self.manifests.get(snapshot_id)

    def add_snapshot_page(self, **kwargs):
        self.operations.append("add_page")

    def install_snapshot(self, snapshot_id):
        self.operations.append("install_snapshot")
        self.manifests[snapshot_id]["status"] = "installed"
        manifest = self.manifests[snapshot_id]
        self._revision = manifest["snapshot_revision"]
        self._metadata = {
            "company_id": manifest["company_id"], "device_id": manifest["device_id"],
            "active_snapshot_id": snapshot_id,
            "manifest_sha256": manifest["manifest_sha256"],
            "last_applied_company_revision": self._revision,
            "last_acknowledged_company_revision": 0,
            "state": "awaiting_snapshot_ack",
        }
        return self._revision

    def mark_snapshot_acknowledged(self, *, snapshot_id, manifest_digest):
        self.operations.append("mark_snapshot_acknowledged")
        self._metadata["last_acknowledged_company_revision"] = self._revision
        self._metadata["state"] = "ready"
        return self._revision

    def apply_delta_batch(self, events):
        self.operations.append("apply_delta_batch")
        self._revision = events[-1]["company_revision"]
        self._metadata["last_applied_company_revision"] = self._revision
        return self._revision

    def mark_acknowledged(self, revision):
        self.operations.append("mark_acknowledged")
        self._acknowledged = revision
        self._metadata["last_acknowledged_company_revision"] = revision
        return revision


class FakeTransport:
    def __init__(self, *, fail_delta_ack_once=False, changes=None, operations=None):
        self.device_id = DEVICE
        self.operations = operations if operations is not None else []
        self.fail_delta_ack_once = fail_delta_ack_once
        self.changes = changes or []
        self.remote_ack = 0

    def create_snapshot(self):
        self.operations.append("create_snapshot")
        return {
            "snapshot_id": SNAPSHOT, "device_id": DEVICE, "company_id": COMPANY,
            "snapshot_revision": 5, "item_count": 0,
            "manifest_sha256": DIGEST, "page_size": 500,
        }

    def get_snapshot_page(self, snapshot_id, *, offset):
        self.operations.append("get_snapshot_page")
        raise AssertionError("An empty snapshot must not request a page.")

    def acknowledge_snapshot(self, snapshot_id, *, item_count, manifest_sha256):
        self.operations.append("acknowledge_snapshot")
        return {"snapshot_id": snapshot_id, "acknowledged": True, "snapshot_required": False}

    def pull_changes(self, *, after_revision, limit):
        self.operations.append(("pull_changes", after_revision))
        changes = [item for item in self.changes if item["company_revision"] > after_revision]
        selected = changes[:limit]
        through = selected[-1]["company_revision"] if selected else after_revision
        return {
            "device_id": DEVICE, "after_revision": after_revision,
            "through_revision": through, "has_more": len(changes) > len(selected),
            "changes": selected,
        }

    def acknowledge_changes(self, *, through_revision):
        self.operations.append(("acknowledge_changes", through_revision))
        if self.fail_delta_ack_once:
            self.fail_delta_ack_once = False
            self.remote_ack = through_revision
            raise RuntimeError("simulated lost acknowledgement response")
        self.remote_ack = through_revision
        return {
            "device_id": DEVICE, "last_delivered_revision": through_revision,
            "last_acknowledged_revision": through_revision,
        }


def event(revision=6):
    return {
        "id": EVENT_ID, "company_revision": revision, "entity_type": "employee",
        "entity_id": ENTITY_ID, "entity_revision": 1, "operation_type": "create",
        "is_tombstone": False, "schema_version": 1,
        "payload": {"id": ENTITY_ID, "company_id": COMPANY},
        "actor_user_id": ACTOR_ID, "origin_device_id": None,
        "source_change_id": None, "occurred_at": "2026-12-16T00:00:00+00:00",
        "recorded_at": "2026-12-16T00:00:01+00:00",
    }


@pytest.mark.parametrize("state", ["ready", "awaiting_snapshot_ack"])
@pytest.mark.parametrize("identity_field", ["company_id", "device_id"])
def test_existing_replica_must_match_configured_company_and_device(state, identity_field):
    store = FakeStore(ready=True)
    store._metadata["state"] = state
    store._metadata[identity_field] = (
        "77777777-7777-4777-8777-777777777777"
    )
    transport = FakeTransport()
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(ReplicaSyncError, match="different company or device"):
        client.sync_once()

    assert transport.operations == []
    assert store.operations == []


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("last_applied_company_revision", True, "invalid local applied"),
        ("last_acknowledged_company_revision", True, "invalid local acknowledged"),
        ("last_acknowledged_company_revision", 6, "ahead of the applied"),
    ],
)
def test_existing_replica_rejects_invalid_durable_cursors(field, value, message):
    store = FakeStore(ready=True)
    store._metadata[field] = value
    transport = FakeTransport()
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(ReplicaSyncError, match=message):
        client.sync_once()

    assert transport.operations == []
    assert store.operations == []


def test_sync_lock_serializes_clients_sharing_a_database_file(tmp_path):
    database_path = tmp_path / "replica.db"
    first_store = FakeStore(ready=True)
    second_store = FakeStore(ready=True)
    first_store.database_path = str(database_path)
    second_store.database_path = str(database_path)
    first = GMReplicaSyncClient(
        store=first_store, transport=FakeTransport(), company_id=COMPANY
    )
    second = GMReplicaSyncClient(
        store=second_store, transport=FakeTransport(), company_id=COMPANY
    )
    acquired = threading.Event()
    started = threading.Event()

    with first._exclusive_sync_lock():
        lock_path = tmp_path / "replica.db.sync.lock"
        assert lock_path.exists()
        assert stat.S_IMODE(lock_path.stat().st_mode) == 0o600

        def acquire_from_second_client():
            started.set()
            with second._exclusive_sync_lock():
                acquired.set()

        worker = threading.Thread(target=acquire_from_second_client)
        worker.start()
        assert started.wait(1)
        assert not acquired.wait(0.1)

    assert acquired.wait(1)
    worker.join(timeout=1)
    assert not worker.is_alive()


def test_sync_lock_refuses_a_symlink_lock_file(tmp_path):
    store = FakeStore(ready=True)
    database_path = tmp_path / "replica.db"
    store.database_path = str(database_path)
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )
    target = tmp_path / "attacker-controlled-target"
    target.write_text("not a lock")
    (tmp_path / "replica.db.sync.lock").symlink_to(target)

    with pytest.raises(ReplicaSyncError, match="securely open"):
        with client._exclusive_sync_lock():
            pytest.fail("A symlink lock file must not be followed")

    assert target.read_text() == "not a lock"


def test_sync_lock_refuses_non_regular_lock_file(tmp_path):
    store = FakeStore(ready=True)
    store.database_path = str(tmp_path / "replica.db")
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )
    lock_path = tmp_path / "replica.db.sync.lock"
    os.mkfifo(lock_path)

    with pytest.raises(ReplicaSyncError, match="not a regular file"):
        with client._exclusive_sync_lock():
            pytest.fail("A FIFO lock file must be rejected")


def test_sync_lock_refuses_hard_link_alias_without_changing_target_permissions(tmp_path):
    store = FakeStore(ready=True)
    store.database_path = str(tmp_path / "replica.db")
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )
    target = tmp_path / "unrelated-file"
    target.write_text("unrelated data")
    target.chmod(0o644)
    lock_path = tmp_path / "replica.db.sync.lock"
    lock_path.hardlink_to(target)

    with pytest.raises(ReplicaSyncError, match="hard-linked aliases"):
        with client._exclusive_sync_lock():
            pytest.fail("A hard-linked lock file must be rejected")

    assert target.read_text() == "unrelated data"
    assert stat.S_IMODE(target.stat().st_mode) == 0o644
    assert target.stat().st_nlink == 2


@pytest.mark.parametrize("failure_point", ["fstat", "fchmod", "flock"])
def test_sync_lock_acquisition_errors_are_sanitized(tmp_path, monkeypatch, failure_point):
    store = FakeStore(ready=True)
    store.database_path = str(tmp_path / "replica.db")
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )

    def fail(*args, **kwargs):
        raise OSError("private filesystem diagnostic")

    if failure_point == "fstat":
        monkeypatch.setattr(sync_client, "_fstat", fail)
    elif failure_point == "fchmod":
        monkeypatch.setattr(sync_client.os, "fchmod", fail)
    else:
        monkeypatch.setattr(sync_client.fcntl, "flock", fail)

    with pytest.raises(ReplicaSyncError, match="Could not acquire") as error:
        with client._exclusive_sync_lock():
            pytest.fail("Lock acquisition should have failed")

    assert "private filesystem diagnostic" not in str(error.value)


def test_sync_lock_cleanup_errors_do_not_mask_sync_failure(tmp_path, monkeypatch):
    store = FakeStore(ready=True)
    store.database_path = str(tmp_path / "replica.db")
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )
    original_flock = sync_client.fcntl.flock
    original_close = os.close

    def fail_unlock(descriptor, operation):
        if operation == sync_client.fcntl.LOCK_UN:
            raise OSError("private unlock diagnostic")
        return original_flock(descriptor, operation)

    def close_then_fail(descriptor):
        original_close(descriptor)
        raise OSError("private close diagnostic")

    monkeypatch.setattr(sync_client.fcntl, "flock", fail_unlock)
    monkeypatch.setattr(sync_client.os, "close", close_then_fail)

    with pytest.raises(RuntimeError, match="primary sync failure"):
        with client._exclusive_sync_lock():
            raise RuntimeError("primary sync failure")


def test_sync_lock_releases_after_sync_exception(tmp_path):
    store = FakeStore(ready=True)
    store.database_path = str(tmp_path / "replica.db")
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )

    with pytest.raises(RuntimeError, match="simulated"):
        with client._exclusive_sync_lock():
            raise RuntimeError("simulated sync failure")

    with client._exclusive_sync_lock():
        pass


def test_empty_snapshot_bootstrap_acknowledges_only_after_local_install():
    store = FakeStore()
    transport = FakeTransport()
    result = GMReplicaSyncClient(store=store, transport=transport, company_id=COMPANY).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_applied_revision"] == 5
    assert result["last_acknowledged_revision"] == 5
    assert result["has_more_deltas"] is False
    assert store.operations.index("install_snapshot") < store.operations.index(
        "mark_snapshot_acknowledged"
    )
    assert transport.operations.index("create_snapshot") < transport.operations.index(
        "acknowledge_snapshot"
    )


def test_lost_snapshot_ack_response_retries_without_reinstalling_snapshot():
    store = FakeStore()
    transport = FakeTransport()

    class LostSnapshotAcknowledgementTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.fail_snapshot_ack_once = True

        def acknowledge_snapshot(self, snapshot_id, *, item_count, manifest_sha256):
            self.operations.append("acknowledge_snapshot")
            if self.fail_snapshot_ack_once:
                self.fail_snapshot_ack_once = False
                raise RuntimeError("simulated lost snapshot acknowledgement response")
            return {
                "snapshot_id": snapshot_id,
                "acknowledged": True,
                "snapshot_required": False,
            }

    transport = LostSnapshotAcknowledgementTransport()
    client = GMReplicaSyncClient(store=store, transport=transport, company_id=COMPANY)

    with pytest.raises(RuntimeError, match="lost snapshot acknowledgement"):
        client.sync_once()

    metadata = store.metadata()
    assert metadata["state"] == "awaiting_snapshot_ack"
    assert metadata["last_applied_company_revision"] == 5
    assert metadata["last_acknowledged_company_revision"] == 0

    result = client.sync_once()

    assert result["last_applied_revision"] == 5
    assert result["last_acknowledged_revision"] == 5
    assert store.operations.count("install_snapshot") == 1
    assert store.operations.count("mark_snapshot_acknowledged") == 1
    assert transport.operations.count("create_snapshot") == 1
    assert transport.operations.count("acknowledge_snapshot") == 2


def test_snapshot_download_resumes_from_durable_received_page_offsets():
    class RestartedReceivingStore(FakeStore):
        def list_receiving_snapshots(self):
            return [{
                "snapshot_id": SNAPSHOT,
                "received_page_offsets": [0],
            }]

    store = RestartedReceivingStore()
    store.manifests[SNAPSHOT] = {
        "company_id": COMPANY,
        "device_id": DEVICE,
        "snapshot_revision": 5,
        "item_count": 501,
        "manifest_sha256": DIGEST,
        "page_size": 500,
        "status": "receiving",
    }

    class ResumingTransport(FakeTransport):
        def get_snapshot_page(self, snapshot_id, *, offset):
            self.operations.append(("get_snapshot_page", offset))
            assert snapshot_id == SNAPSHOT
            return {
                "snapshot_id": SNAPSHOT,
                "snapshot_revision": 5,
                "item_count": 501,
                "manifest_sha256": DIGEST,
                "offset": offset,
                "page_size": 500,
                "next_offset": None,
                "items": [{}],
            }

    transport = ResumingTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert ("get_snapshot_page", 500) in transport.operations
    assert ("get_snapshot_page", 0) not in transport.operations
    assert "create_snapshot" not in transport.operations
    assert store.operations.count("install_snapshot") == 1
    assert store.operations.count("add_page") == 1


def test_delta_acknowledgement_occurs_only_after_local_commit():
    timeline = []
    store = FakeStore(ready=True, operations=timeline)
    transport = FakeTransport(changes=[event()], operations=timeline)
    result = GMReplicaSyncClient(store=store, transport=transport, company_id=COMPANY).sync_once()

    assert result["events_applied"] == 1
    assert result["last_acknowledged_revision"] == 6
    assert timeline.index("apply_delta_batch") < timeline.index(("acknowledge_changes", 6))
    assert timeline.index(("acknowledge_changes", 6)) < timeline.index("mark_acknowledged")


def test_lost_delta_ack_response_is_retried_from_durable_applied_cursor():
    store = FakeStore(ready=True)
    transport = FakeTransport(fail_delta_ack_once=True, changes=[event()])
    client = GMReplicaSyncClient(store=store, transport=transport, company_id=COMPANY)

    with pytest.raises(RuntimeError, match="lost acknowledgement"):
        client.sync_once()
    assert store.metadata()["last_applied_company_revision"] == 6
    assert store.metadata()["last_acknowledged_company_revision"] == 5

    result = client.sync_once()
    assert result["last_acknowledged_revision"] == 6
    assert transport.operations.count(("acknowledge_changes", 6)) == 2
    assert store.operations.count("apply_delta_batch") == 1


def test_delta_feed_rejects_cursor_or_final_revision_mismatch():
    store = FakeStore(ready=True)

    class BadTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            return {
                "device_id": DEVICE,
                "after_revision": after_revision + 1, "through_revision": after_revision,
                "has_more": False, "changes": [],
            }

    with pytest.raises(ReplicaSyncError, match="cursor"):
        GMReplicaSyncClient(store=store, transport=BadTransport(), company_id=COMPANY).sync_once()


@pytest.mark.parametrize("delta_batch_size", [0, 501, True, 1.5, "2", None])
def test_delta_batch_size_requires_bounded_non_boolean_integer(delta_batch_size):
    with pytest.raises(ValueError, match="integer between 1 and 500"):
        GMReplicaSyncClient(
            store=FakeStore(), transport=FakeTransport(),
            company_id=COMPANY, delta_batch_size=delta_batch_size,
        )


@pytest.mark.parametrize("max_delta_batches", [0, 101, True, 1.5, "2", None])
def test_max_delta_batches_requires_bounded_non_boolean_integer(max_delta_batches):
    store = FakeStore(ready=True)
    transport = FakeTransport()
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(ValueError, match="integer between 1 and 100"):
        client.sync_once(max_delta_batches=max_delta_batches)

    assert transport.operations == []
    assert store.operations == []



def test_delta_acknowledgement_must_confirm_exact_device_and_revision():
    store = FakeStore(ready=True)

    class IncorrectAcknowledgementTransport(FakeTransport):
        def acknowledge_changes(self, *, through_revision):
            self.operations.append(("acknowledge_changes", through_revision))
            return {
                "device_id": "77777777-7777-4777-8777-777777777777",
                "last_delivered_revision": through_revision,
                "last_acknowledged_revision": through_revision - 1,
            }

    client = GMReplicaSyncClient(
        store=store,
        transport=IncorrectAcknowledgementTransport(changes=[event()]),
        company_id=COMPANY,
    )

    with pytest.raises(ReplicaSyncError, match="does not confirm"):
        client.sync_once()

    assert store.metadata()["last_applied_company_revision"] == 6
    assert store.metadata()["last_acknowledged_company_revision"] == 5
    assert "mark_acknowledged" not in store.operations


@pytest.mark.parametrize("delivered_revision", [True, None, 5])
def test_delta_acknowledgement_rejects_invalid_delivered_revision(delivered_revision):
    store = FakeStore(ready=True)

    class InvalidDeliveredRevisionTransport(FakeTransport):
        def acknowledge_changes(self, *, through_revision):
            return {
                "device_id": DEVICE,
                "last_delivered_revision": delivered_revision,
                "last_acknowledged_revision": through_revision,
            }

    client = GMReplicaSyncClient(
        store=store,
        transport=InvalidDeliveredRevisionTransport(changes=[event()]),
        company_id=COMPANY,
    )

    with pytest.raises(ReplicaSyncError, match="last delivered revision|does not confirm"):
        client.sync_once()

    assert store.metadata()["last_applied_company_revision"] == 6
    assert store.metadata()["last_acknowledged_company_revision"] == 5
    assert "mark_acknowledged" not in store.operations


def test_delta_feed_must_identify_the_registered_device():
    store = FakeStore(ready=True)

    class WrongDeviceTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            return {
                "device_id": "77777777-7777-4777-8777-777777777777",
                "after_revision": after_revision,
                "through_revision": after_revision,
                "has_more": False,
                "changes": [],
            }

    with pytest.raises(ReplicaSyncError, match="different device"):
        GMReplicaSyncClient(
            store=store,
            transport=WrongDeviceTransport(),
            company_id=COMPANY,
        ).sync_once()



def test_stale_restored_replica_rebuilds_from_snapshot_after_pull_cursor_conflict():
    store = FakeStore(ready=True)

    class StaleCursorTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.conflict_once = True

        def create_snapshot(self):
            result = super().create_snapshot()
            result["snapshot_revision"] = 8
            return result

        def pull_changes(self, *, after_revision, limit):
            if self.conflict_once:
                self.conflict_once = False
                raise SyncHTTPError(409, "request rejected")
            return super().pull_changes(after_revision=after_revision, limit=limit)

    transport = StaleCursorTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_applied_revision"] == 8
    assert result["last_acknowledged_revision"] == 8
    assert transport.operations.count("create_snapshot") == 1
    assert ("pull_changes", 8) in transport.operations
    assert store.operations.count("install_snapshot") == 1


@pytest.mark.parametrize("status_code", [409, 422])
def test_stale_restored_replica_rebuilds_when_server_rejects_old_pending_ack(status_code):
    store = FakeStore(ready=True)
    # Simulate a durable local delta commit whose server acknowledgement was
    # not completed before this backup was restored.
    store._revision = 6
    store._metadata["last_applied_company_revision"] = 6
    store._metadata["last_acknowledged_company_revision"] = 5

    class StaleAcknowledgementTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.conflict_once = True

        def create_snapshot(self):
            result = super().create_snapshot()
            result["snapshot_revision"] = 8
            return result

        def acknowledge_changes(self, *, through_revision):
            self.operations.append(("acknowledge_changes", through_revision))
            if self.conflict_once:
                self.conflict_once = False
                raise SyncHTTPError(status_code, "request rejected")
            return super().acknowledge_changes(through_revision=through_revision)

    transport = StaleAcknowledgementTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_applied_revision"] == 8
    assert result["last_acknowledged_revision"] == 8
    assert ("acknowledge_changes", 6) in transport.operations
    assert ("pull_changes", 8) in transport.operations
    assert "mark_acknowledged" not in store.operations


def test_delta_feed_rejects_boolean_after_revision_even_when_equal_to_cursor():
    store = FakeStore(ready=True)
    store._revision = 1
    store._acknowledged = 1
    store._metadata["last_applied_company_revision"] = 1
    store._metadata["last_acknowledged_company_revision"] = 1

    class BooleanCursorTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            return {
                "device_id": DEVICE,
                "after_revision": True,
                "through_revision": 1,
                "has_more": False,
                "changes": [],
            }

    with pytest.raises(ReplicaSyncError, match="invalid after revision"):
        GMReplicaSyncClient(
            store=store,
            transport=BooleanCursorTransport(),
            company_id=COMPANY,
        ).sync_once()


def test_repeated_server_cursor_conflict_fails_closed_after_one_replacement_snapshot():
    store = FakeStore(ready=True)

    class PersistentlyStaleTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.pull_attempts = 0

        def create_snapshot(self):
            result = super().create_snapshot()
            result["snapshot_revision"] = 8
            return result

        def pull_changes(self, *, after_revision, limit):
            self.pull_attempts += 1
            self.operations.append(("pull_changes", after_revision))
            raise SyncHTTPError(409, "request rejected")

    transport = PersistentlyStaleTransport()
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(ReplicaSyncError, match="still conflicts"):
        client.sync_once()

    assert transport.pull_attempts == 2
    assert transport.operations.count("create_snapshot") == 1
    assert store.operations.count("install_snapshot") == 1
    assert store.metadata()["last_applied_company_revision"] == 8
    assert store.metadata()["last_acknowledged_company_revision"] == 8


@pytest.mark.parametrize(
    "conflict_path", ["pull", "pending_ack", "snapshot_ack"]
)
def test_older_replacement_snapshot_stops_before_staging_or_local_rollback(conflict_path):
    store = FakeStore(ready=conflict_path != "snapshot_ack")
    if conflict_path == "pending_ack":
        store._revision = 6
        store._metadata["last_applied_company_revision"] = 6
        store._metadata["last_acknowledged_company_revision"] = 5

    class OlderSnapshotTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.snapshot_attempts = 0

        def create_snapshot(self):
            result = super().create_snapshot()
            self.snapshot_attempts += 1
            if conflict_path != "snapshot_ack" or self.snapshot_attempts > 1:
                result["snapshot_revision"] = 4
            return result

        def acknowledge_snapshot(self, snapshot_id, *, item_count, manifest_sha256):
            self.operations.append("acknowledge_snapshot")
            if conflict_path == "snapshot_ack" and self.snapshot_attempts == 1:
                raise SyncHTTPError(409, "snapshot no longer accepted")
            return super().acknowledge_snapshot(
                snapshot_id, item_count=item_count, manifest_sha256=manifest_sha256
            )

        def pull_changes(self, *, after_revision, limit):
            self.operations.append(("pull_changes", after_revision))
            if conflict_path == "pull":
                raise SyncHTTPError(409, "cursor conflict")
            return super().pull_changes(after_revision=after_revision, limit=limit)

        def acknowledge_changes(self, *, through_revision):
            self.operations.append(("acknowledge_changes", through_revision))
            if conflict_path == "pending_ack":
                raise SyncHTTPError(422, "revision was not delivered")
            return super().acknowledge_changes(through_revision=through_revision)

    transport = OlderSnapshotTransport()
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(
        ReplicaSyncError,
        match="older than the local committed cursor.*operator recovery",
    ):
        client.sync_once()

    if conflict_path == "snapshot_ack":
        # The first baseline is installed but never activated. The older
        # replacement is rejected before it can create another stage.
        assert store.operations.count("begin_snapshot") == 1
        assert store.operations.count("install_snapshot") == 1
        assert store.metadata()["state"] == "awaiting_snapshot_ack"
        expected_cursor = 5
    else:
        assert "begin_snapshot" not in store.operations
        assert "install_snapshot" not in store.operations
        expected_cursor = 6 if conflict_path == "pending_ack" else 5
    assert store.metadata()["last_applied_company_revision"] == expected_cursor


def test_empty_delta_batch_cannot_claim_more_events_are_available():
    store = FakeStore(ready=True)

    class InconsistentEmptyFeedTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            return {
                "device_id": DEVICE,
                "after_revision": after_revision,
                "through_revision": after_revision,
                "has_more": True,
                "changes": [],
            }

    with pytest.raises(ReplicaSyncError, match="cannot advertise more events"):
        GMReplicaSyncClient(
            store=store,
            transport=InconsistentEmptyFeedTransport(),
            company_id=COMPANY,
        ).sync_once()

    assert "apply_delta_batch" not in store.operations
    assert store.metadata()["last_applied_company_revision"] == 5


def test_delta_feed_cannot_exceed_requested_batch_size():
    store = FakeStore(ready=True)

    class OversizedFeedTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            self.operations.append(("pull_changes", after_revision))
            # Deliberately ignore the requested limit to simulate a
            # non-conforming or faulty server response.
            changes = [event(6), event(7)]
            return {
                "device_id": DEVICE,
                "after_revision": after_revision,
                "through_revision": changes[-1]["company_revision"],
                "has_more": False,
                "changes": changes,
            }

    transport = OversizedFeedTransport()

    with pytest.raises(ReplicaSyncError, match="exceeds the requested batch size"):
        GMReplicaSyncClient(
            store=store, transport=transport, company_id=COMPANY,
            delta_batch_size=1,
        ).sync_once()

    assert "apply_delta_batch" not in store.operations
    assert store.metadata()["last_applied_company_revision"] == 5

def test_delta_acknowledgement_rejects_boolean_revision_even_when_equal_to_one():
    store = FakeStore(ready=True)
    store._revision = 1
    store._acknowledged = 0
    store._metadata["last_applied_company_revision"] = 1
    store._metadata["last_acknowledged_company_revision"] = 0

    class BooleanAcknowledgementTransport(FakeTransport):
        def acknowledge_changes(self, *, through_revision):
            return {
                "device_id": DEVICE,
                "last_delivered_revision": through_revision,
                "last_acknowledged_revision": True,
            }

    with pytest.raises(ReplicaSyncError, match="invalid last acknowledged revision"):
        GMReplicaSyncClient(
            store=store,
            transport=BooleanAcknowledgementTransport(),
            company_id=COMPANY,
        ).sync_once()

    assert store.metadata()["last_acknowledged_company_revision"] == 0


def test_delta_feed_rejects_boolean_final_event_revision():
    store = FakeStore(ready=True)
    store._revision = 1
    store._acknowledged = 1
    store._metadata["last_applied_company_revision"] = 1
    store._metadata["last_acknowledged_company_revision"] = 1

    class BooleanEventRevisionTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            item = event(1)
            item["company_revision"] = True
            return {
                "device_id": DEVICE,
                "after_revision": after_revision,
                "through_revision": 1,
                "has_more": False,
                "changes": [item],
            }

    with pytest.raises(ReplicaSyncError, match="invalid event 0 company revision"):
        GMReplicaSyncClient(
            store=store,
            transport=BooleanEventRevisionTransport(),
            company_id=COMPANY,
        ).sync_once()

    assert "apply_delta_batch" not in store.operations


def test_snapshot_create_rejects_non_object_manifest_response():
    store = FakeStore()
    transport = FakeTransport()
    transport.create_snapshot = lambda: []
    client = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    )

    with pytest.raises(ReplicaSyncError, match="not an object"):
        client.sync_once()

    assert store.metadata() is None
    assert "begin_snapshot" not in store.operations


def test_snapshot_page_rejects_boolean_page_size():
    store = FakeStore()
    client = GMReplicaSyncClient(
        store=store, transport=FakeTransport(), company_id=COMPANY
    )

    class BooleanPageSizeTransport(FakeTransport):
        def get_snapshot_page(self, snapshot_id, *, offset):
            return {
                "snapshot_id": snapshot_id,
                "snapshot_revision": 1,
                "item_count": 1,
                "manifest_sha256": DIGEST,
                "offset": offset,
                "next_offset": None,
                "page_size": True,
                "items": [{}],
            }

    client.transport = BooleanPageSizeTransport()
    manifest = {
        "company_id": COMPANY,
        "device_id": DEVICE,
        "snapshot_revision": 1,
        "item_count": 1,
        "manifest_sha256": DIGEST,
        "page_size": 1,
        "status": "receiving",
    }

    with pytest.raises(ReplicaSyncError, match="invalid snapshot page size"):
        client._download_snapshot_pages(SNAPSHOT, manifest, [])

    assert "add_page" not in store.operations

@pytest.mark.parametrize(
    "revisions",
    [
        [6, 6],
        [7, 6],
        [5, 6],
        [6, 8],
        [True, 6],
    ],
)
def test_delta_feed_rejects_non_contiguous_or_pre_cursor_event_revisions(revisions):
    store = FakeStore(ready=True)
    changes = [event(revision) for revision in revisions]

    class InvalidRevisionOrderTransport(FakeTransport):
        def pull_changes(self, *, after_revision, limit):
            return {
                "device_id": DEVICE,
                "after_revision": after_revision,
                "through_revision": changes[-1]["company_revision"],
                "has_more": False,
                "changes": changes,
            }

    with pytest.raises(ReplicaSyncError, match="event revisions|invalid event 0 company revision"):
        GMReplicaSyncClient(
            store=store,
            transport=InvalidRevisionOrderTransport(),
            company_id=COMPANY,
        ).sync_once()

    assert "apply_delta_batch" not in store.operations
    assert store.metadata()["last_applied_company_revision"] == 5


@pytest.mark.parametrize("status_code", [404, 409, 410])
def test_unavailable_installed_snapshot_is_replaced_after_acknowledgement_conflict(status_code):
    store = FakeStore()

    class ExpiredSnapshotAcknowledgementTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.fail_once = True

        def acknowledge_snapshot(self, snapshot_id, *, item_count, manifest_sha256):
            self.operations.append("acknowledge_snapshot")
            if self.fail_once:
                self.fail_once = False
                raise SyncHTTPError(status_code, "request rejected")
            return {
                "snapshot_id": snapshot_id,
                "acknowledged": True,
                "snapshot_required": False,
            }

    transport = ExpiredSnapshotAcknowledgementTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_applied_revision"] == 5
    assert result["last_acknowledged_revision"] == 5
    assert store.metadata()["state"] == "ready"
    assert transport.operations.count("create_snapshot") == 2
    assert store.operations.count("install_snapshot") == 2
    assert transport.operations.count("acknowledge_snapshot") == 2
    assert store.operations.count("mark_snapshot_acknowledged") == 1


def test_snapshot_page_entitlement_invalidation_restarts_transfer_once():
    class ReceivingStageStore(FakeStore):
        def list_receiving_snapshots(self):
            return [
                {"snapshot_id": snapshot_id, "received_page_offsets": []}
                for snapshot_id, manifest in self.manifests.items()
                if manifest["status"] == "receiving"
            ]

        def abort_snapshot(self, snapshot_id):
            self.operations.append("abort_snapshot")
            manifest = self.manifests.get(snapshot_id)
            if manifest is None or manifest["status"] != "receiving":
                return False
            del self.manifests[snapshot_id]
            return True

    class EntitlementChangingTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.page_attempts = 0

        def create_snapshot(self):
            self.operations.append("create_snapshot")
            return {
                "snapshot_id": SNAPSHOT, "device_id": DEVICE, "company_id": COMPANY,
                "snapshot_revision": 5, "item_count": 1,
                "manifest_sha256": DIGEST, "page_size": 500,
            }

        def get_snapshot_page(self, snapshot_id, *, offset):
            self.operations.append(("get_snapshot_page", offset))
            self.page_attempts += 1
            if self.page_attempts == 1:
                return {
                    "invalidated": True,
                    "reason": "entitlement_changed",
                    "snapshot_id": snapshot_id,
                }
            return {
                "snapshot_id": snapshot_id,
                "snapshot_revision": 5,
                "item_count": 1,
                "manifest_sha256": DIGEST,
                "offset": offset,
                "page_size": 500,
                "next_offset": None,
                "items": [{}],
            }

    store = ReceivingStageStore()
    transport = EntitlementChangingTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_acknowledged_revision"] == 5
    assert transport.operations.count("create_snapshot") == 2
    assert transport.page_attempts == 2
    assert store.operations.count("abort_snapshot") == 1
    assert store.operations.count("install_snapshot") == 1


@pytest.mark.parametrize("status_code", [404, 409, 410])
def test_fresh_snapshot_page_http_expiry_restarts_transfer_once(status_code):
    class ReceivingStageStore(FakeStore):
        def list_receiving_snapshots(self):
            return [
                {"snapshot_id": snapshot_id, "received_page_offsets": []}
                for snapshot_id, manifest in self.manifests.items()
                if manifest["status"] == "receiving"
            ]

        def abort_snapshot(self, snapshot_id):
            self.operations.append("abort_snapshot")
            manifest = self.manifests.get(snapshot_id)
            if manifest is None or manifest["status"] != "receiving":
                return False
            del self.manifests[snapshot_id]
            return True

    class ExpiringPageTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.page_attempts = 0

        def create_snapshot(self):
            self.operations.append("create_snapshot")
            return {
                "snapshot_id": SNAPSHOT, "device_id": DEVICE, "company_id": COMPANY,
                "snapshot_revision": 5, "item_count": 1,
                "manifest_sha256": DIGEST, "page_size": 500,
            }

        def get_snapshot_page(self, snapshot_id, *, offset):
            self.operations.append(("get_snapshot_page", offset))
            self.page_attempts += 1
            if self.page_attempts == 1:
                raise SyncHTTPError(status_code, "snapshot expired")
            return {
                "snapshot_id": snapshot_id,
                "snapshot_revision": 5,
                "item_count": 1,
                "manifest_sha256": DIGEST,
                "offset": offset,
                "page_size": 500,
                "next_offset": None,
                "items": [{}],
            }

    store = ReceivingStageStore()
    transport = ExpiringPageTransport()
    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["snapshot_installed"] is True
    assert result["last_acknowledged_revision"] == 5
    assert transport.operations.count("create_snapshot") == 2
    assert transport.page_attempts == 2
    assert store.operations.count("abort_snapshot") == 1
    assert store.operations.count("install_snapshot") == 1


def test_snapshot_creation_conflict_does_not_abort_existing_receiving_stage():
    class ExistingStageStore(FakeStore):
        def list_receiving_snapshots(self):
            return [{
                "snapshot_id": SNAPSHOT,
                "received_page_offsets": [0],
            }]

    class CreationConflictTransport(FakeTransport):
        def create_snapshot(self):
            self.operations.append("create_snapshot")
            raise SyncHTTPError(409, "snapshot creation rejected")

    store = ExistingStageStore()
    store.manifests[SNAPSHOT] = {
        "company_id": COMPANY,
        "device_id": DEVICE,
        "snapshot_revision": 5,
        "item_count": 1,
        "manifest_sha256": DIGEST,
        "page_size": 500,
        "status": "receiving",
    }
    client = GMReplicaSyncClient(
        store=store, transport=CreationConflictTransport(), company_id=COMPANY
    )

    with pytest.raises(SyncHTTPError) as exc_info:
        client._create_snapshot_with_recovery()

    assert exc_info.value.status_code == 409
    assert store.manifests[SNAPSHOT]["status"] == "receiving"
    assert "abort_snapshot" not in store.operations


def test_snapshot_page_invalidation_aborts_only_the_snapshot_that_failed():
    stale_snapshot_id = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"

    class MultipleStageStore(FakeStore):
        def list_receiving_snapshots(self):
            return [
                {"snapshot_id": snapshot_id, "received_page_offsets": []}
                for snapshot_id, manifest in self.manifests.items()
                if manifest["status"] == "receiving"
            ]

        def abort_snapshot(self, snapshot_id):
            self.operations.append(("abort_snapshot", snapshot_id))
            manifest = self.manifests.get(snapshot_id)
            if manifest is None or manifest["status"] != "receiving":
                return False
            del self.manifests[snapshot_id]
            return True

    class InvalidatingTransport(FakeTransport):
        def __init__(self):
            super().__init__()
            self.page_attempts = 0

        def create_snapshot(self):
            self.operations.append("create_snapshot")
            return {
                "snapshot_id": SNAPSHOT, "device_id": DEVICE, "company_id": COMPANY,
                "snapshot_revision": 5, "item_count": 1,
                "manifest_sha256": DIGEST, "page_size": 500,
            }

        def get_snapshot_page(self, snapshot_id, *, offset):
            self.operations.append(("get_snapshot_page", offset))
            self.page_attempts += 1
            if self.page_attempts == 1:
                raise SyncHTTPError(410, "snapshot expired")
            return {
                "snapshot_id": snapshot_id,
                "snapshot_revision": 5,
                "item_count": 1,
                "manifest_sha256": DIGEST,
                "offset": offset,
                "page_size": 500,
                "next_offset": None,
                "items": [{}],
            }

    store = MultipleStageStore()
    store.manifests[stale_snapshot_id] = {
        "company_id": COMPANY,
        "device_id": DEVICE,
        "snapshot_revision": 4,
        "item_count": 1,
        "manifest_sha256": DIGEST,
        "page_size": 500,
        "status": "receiving",
    }
    client = GMReplicaSyncClient(
        store=store, transport=InvalidatingTransport(), company_id=COMPANY
    )

    client._create_snapshot_with_recovery()

    assert store.manifests[stale_snapshot_id]["status"] == "receiving"
    assert store.operations.count(("abort_snapshot", SNAPSHOT)) == 1
    assert ("abort_snapshot", stale_snapshot_id) not in store.operations



def test_sync_reports_more_server_deltas_when_batch_limit_is_reached():
    store = FakeStore(ready=True)
    transport = FakeTransport(changes=[event(6), event(7)])
    client = GMReplicaSyncClient(
        store=store,
        transport=transport,
        company_id=COMPANY,
        delta_batch_size=1,
    )

    result = client.sync_once(max_delta_batches=1)

    assert result["delta_batches"] == 1
    assert result["events_applied"] == 1
    assert result["last_acknowledged_revision"] == 6
    assert result["has_more_deltas"] is True
    assert result["has_pending_deltas"] is False


def test_ready_replica_discards_abandoned_receiving_snapshot_before_delta_pull():
    store = FakeStore(ready=True)
    store.receiving_snapshots = [{
        "snapshot_id": "77777777-7777-4777-8777-777777777777",
        "company_id": COMPANY,
        "device_id": DEVICE,
    }]
    transport = FakeTransport()

    result = GMReplicaSyncClient(
        store=store, transport=transport, company_id=COMPANY
    ).sync_once()

    assert result["last_acknowledged_revision"] == 5
    assert store.receiving_snapshots == []
    assert store.operations == [
        ("abort_snapshot", "77777777-7777-4777-8777-777777777777")
    ]
    assert transport.operations[0] == ("pull_changes", 5)


def test_ready_replica_preserves_abandoned_stage_with_wrong_identity():
    store = FakeStore(ready=True)
    store.receiving_snapshots = [{
        "snapshot_id": "77777777-7777-4777-8777-777777777777",
        "company_id": "88888888-8888-4888-8888-888888888888",
        "device_id": DEVICE,
    }]
    transport = FakeTransport()

    with pytest.raises(ReplicaSyncError, match="different company or device"):
        GMReplicaSyncClient(
            store=store, transport=transport, company_id=COMPANY
        ).sync_once()

    assert len(store.receiving_snapshots) == 1
    assert not store.operations
    assert not transport.operations


def test_sync_response_integer_rejects_values_outside_sqlite_range():
    assert sync_client._require_int(2**63 - 1, "revision") == 2**63 - 1
    with pytest.raises(ReplicaSyncError, match="invalid revision"):
        sync_client._require_int(2**63, "revision")
