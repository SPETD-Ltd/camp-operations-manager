import json
import os
import stat
import uuid

import pytest

from camp_replica.installation_record import (
    InstallationRecordError,
    InstallationRecordIntegrityError,
    InstallationRecordStore,
)
from camp_replica.locking import ReplicaBootstrapLock


def _valid_record(installation_id=None):
    return {
        "format_version": 1,
        "installation_id": installation_id or str(uuid.uuid4()),
        "key_version": 1,
        "state": "initializing",
        "created_at": "2026-12-13T00:00:00+00:00",
        "updated_at": "2026-12-13T00:00:00+00:00",
    }


def _write_raw_record(path, raw):
    path.write_text(raw, encoding="utf-8")
    os.chmod(path, 0o600)


def test_missing_record_returns_none_under_bootstrap_lock(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with ReplicaBootstrapLock(tmp_path) as lock:
        assert store.read(lock) is None


def test_relative_record_directory_is_rejected():
    with pytest.raises(ValueError, match="absolute path"):
        InstallationRecordStore("relative/app-data")


def test_create_initializing_record_is_atomic_private_and_idempotent(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with ReplicaBootstrapLock(tmp_path) as lock:
        created = store.create_initializing_if_absent(lock)
        repeated = store.create_initializing_if_absent(lock)

        assert created == repeated
        assert created.state == "initializing"
        assert created.key_version == 1
        assert len(created.installation_id) == 36
        assert store.path.exists()
        assert stat.S_IMODE(store.path.stat().st_mode) == 0o600
        persisted = json.loads(store.path.read_text(encoding="utf-8"))
        assert set(persisted) == {
            "format_version", "installation_id", "key_version",
            "state", "created_at", "updated_at",
        }
        assert "key" not in persisted
        assert store.read(lock) == created


def test_mark_ready_is_atomic_and_idempotent(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with ReplicaBootstrapLock(tmp_path) as lock:
        initial = store.create_initializing_if_absent(lock)
        ready = store.mark_ready(
            lock,
            installation_id=initial.installation_id,
            key_version=initial.key_version,
        )
        repeated = store.mark_ready(
            lock,
            installation_id=initial.installation_id,
            key_version=initial.key_version,
        )

        assert ready.state == "ready"
        assert ready.installation_id == initial.installation_id
        assert ready.key_version == initial.key_version
        assert ready.created_at == initial.created_at
        assert repeated == ready
        assert store.read(lock) == ready


def test_operations_require_matching_held_bootstrap_lock(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with pytest.raises(InstallationRecordError, match="bootstrap lock must be held"):
        store.read(None)

    other_directory = tmp_path / "other"
    with ReplicaBootstrapLock(other_directory) as wrong_lock:
        with pytest.raises(InstallationRecordError, match="different application-data"):
            store.create_initializing_if_absent(wrong_lock)


def test_mark_ready_rejects_wrong_installation_or_key_version(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with ReplicaBootstrapLock(tmp_path) as lock:
        record = store.create_initializing_if_absent(lock)
        with pytest.raises(InstallationRecordIntegrityError, match="identity"):
            store.mark_ready(
                lock,
                installation_id=str(uuid.uuid4()),
                key_version=record.key_version,
            )
        with pytest.raises(InstallationRecordIntegrityError, match="key version"):
            store.mark_ready(
                lock,
                installation_id=record.installation_id,
                key_version=record.key_version + 1,
            )


def test_mark_ready_requires_existing_record(tmp_path):
    store = InstallationRecordStore(tmp_path)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match="before its record"):
            store.mark_ready(
                lock,
                installation_id=str(uuid.uuid4()),
                key_version=1,
            )


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d.update(format_version=2), "format version"),
        (lambda d: d.update(installation_id="not-a-uuid"), "installation UUID"),
        (lambda d: d.update(key_version=True), "key version"),
        (lambda d: d.update(key_version=0), "key version"),
        (lambda d: d.update(state="complete"), "state"),
        (lambda d: d.update(created_at="2026-12-13T00:00:00"), "timezone"),
        (lambda d: d.update(updated_at="2025-12-13T00:00:00+00:00"), "precedes"),
        (lambda d: d.update(unexpected=True), "fields"),
    ],
)
def test_malformed_record_fields_fail_closed(tmp_path, mutate, message):
    store = InstallationRecordStore(tmp_path)
    data = _valid_record()
    mutate(data)
    _write_raw_record(store.path, json.dumps(data))

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match=message):
            store.read(lock)


def test_duplicate_json_fields_are_rejected(tmp_path):
    store = InstallationRecordStore(tmp_path)
    installation_id = str(uuid.uuid4())
    raw = (
        '{"format_version":1,"format_version":1,'
        f'"installation_id":"{installation_id}",'
        '"key_version":1,"state":"initializing",'
        '"created_at":"2026-12-13T00:00:00+00:00",'
        '"updated_at":"2026-12-13T00:00:00+00:00"}'
    )
    _write_raw_record(store.path, raw)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match="valid UTF-8 JSON"):
            store.read(lock)


def test_symlink_installation_record_is_rejected(tmp_path):
    store = InstallationRecordStore(tmp_path)
    target = tmp_path / "target.json"
    target.write_text(json.dumps(_valid_record()), encoding="utf-8")
    store.path.symlink_to(target)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match="symbolic link"):
            store.read(lock)


@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO support")
def test_fifo_at_record_path_is_rejected_without_blocking(tmp_path):
    store = InstallationRecordStore(tmp_path)
    os.mkfifo(store.path, 0o600)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match="not a regular file"):
            store.read(lock)


def test_read_tightens_permissive_record_permissions(tmp_path):
    store = InstallationRecordStore(tmp_path)
    _write_raw_record(store.path, json.dumps(_valid_record()))
    os.chmod(store.path, 0o644)

    with ReplicaBootstrapLock(tmp_path) as lock:
        assert store.read(lock) is not None
        assert stat.S_IMODE(store.path.stat().st_mode) == 0o600


def test_failed_atomic_replace_does_not_leave_partial_record(tmp_path, monkeypatch):
    store = InstallationRecordStore(tmp_path)

    def fail_link(_source, _destination, *, follow_symlinks):
        raise OSError("simulated atomic create failure")

    monkeypatch.setattr("camp_replica.installation_record.os.link", fail_link)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordError, match="written atomically"):
            store.create_initializing_if_absent(lock)
        assert store.read(lock) is None
        assert not list(tmp_path.glob(".replica-installation.json.*.tmp"))

def test_create_only_record_does_not_overwrite_a_concurrent_creator(tmp_path, monkeypatch):
    store = InstallationRecordStore(tmp_path)
    real_link = os.link
    competitor_payload = b"another process created this record"

    def competing_create(source, destination, *, follow_symlinks):
        with open(destination, "wb") as competitor:
            competitor.write(competitor_payload)
        os.chmod(destination, 0o600)
        return real_link(source, destination, follow_symlinks=follow_symlinks)

    monkeypatch.setattr("camp_replica.installation_record.os.link", competing_create)

    with ReplicaBootstrapLock(tmp_path) as lock:
        with pytest.raises(InstallationRecordIntegrityError, match="appeared during first-run"):
            store.create_initializing_if_absent(lock)
        assert store.path.read_bytes() == competitor_payload
        assert not list(tmp_path.glob(".replica-installation.json.*.tmp"))

