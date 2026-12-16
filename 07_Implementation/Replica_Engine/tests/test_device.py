""""Device-aware encrypted replica opening and key lifecycle tests."""

import stat
import threading

import pytest

from camp_replica import EncryptionUnavailable, OSKeyStoreError
from camp_replica.device import open_device_replica


DEVICE = "6d9e7e5b-9f72-4a3b-8b1a-7c0a8f0f4d21"
SCHEMAS = {"employee": {1}}


class FakeKeyStore:
    def __init__(self, key=None):
        self.key = key
        self.create_calls = 0
        self.load_calls = 0

    def load_or_create_key(self, device_id):
        self.create_calls += 1
        if self.key is None:
            self.key = bytes(range(32))
        return self.key

    def load_key(self, device_id):
        self.load_calls += 1
        if self.key is None:
            raise OSKeyStoreError("No replica encryption key exists")
        return self.key


def test_new_database_provisions_key_and_opens_encrypted_store(tmp_path):
    database = tmp_path / "replica.db"
    keys = FakeKeyStore()

    store = open_device_replica(
        database,
        device_id=DEVICE,
        supported_schemas=SCHEMAS,
        key_store=keys,
    )
    try:
        assert store.encrypted is True
        cipher_version = store._db.execute("PRAGMA cipher_version").fetchone()
        assert cipher_version and cipher_version[0]
    finally:
        store.close()

    assert keys.create_calls == 1
    assert keys.load_calls == 0
    assert stat.S_IMODE(database.stat().st_mode) == 0o600
    assert stat.S_IMODE((tmp_path / "replica.db.open.lock").stat().st_mode) == 0o600


def test_existing_database_uses_load_only_and_reopens(tmp_path):
    database = tmp_path / "replica.db"
    keys = FakeKeyStore()
    first = open_device_replica(
        database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
    )
    first.close()

    second = open_device_replica(
        database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
    )
    try:
        assert second.encrypted is True
    finally:
        second.close()

    assert keys.create_calls == 1
    assert keys.load_calls == 1


def test_existing_database_with_missing_key_fails_without_provisioning(tmp_path):
    database = tmp_path / "replica.db"
    first = open_device_replica(
        database,
        device_id=DEVICE,
        supported_schemas=SCHEMAS,
        key_store=FakeKeyStore(bytes(range(32))),
    )
    first.close()
    before = database.read_bytes()
    missing_keys = FakeKeyStore()

    with pytest.raises(OSKeyStoreError, match="No replica encryption key"):
        open_device_replica(
            database,
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=missing_keys,
        )

    assert missing_keys.load_calls == 1
    assert missing_keys.create_calls == 0
    assert database.read_bytes() == before


def test_existing_database_with_wrong_key_fails_closed(tmp_path):
    database = tmp_path / "replica.db"
    first = open_device_replica(
        database,
        device_id=DEVICE,
        supported_schemas=SCHEMAS,
        key_store=FakeKeyStore(bytes(range(32))),
    )
    first.close()
    before = database.read_bytes()

    with pytest.raises(EncryptionUnavailable, match="Could not unlock"):
        open_device_replica(
            database,
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=FakeKeyStore(bytes(reversed(range(32)))),
        )

    assert database.read_bytes() == before


def test_database_symlink_is_rejected_before_key_access(tmp_path):
    target = tmp_path / "target.db"
    target.write_bytes(b"do not modify")
    database = tmp_path / "replica.db"
    database.symlink_to(target)
    keys = FakeKeyStore()

    with pytest.raises(EncryptionUnavailable, match="regular file"):
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )

    assert keys.create_calls == 0
    assert keys.load_calls == 0
    assert target.read_bytes() == b"do not modify"


def test_open_lock_symlink_is_rejected(tmp_path):
    target = tmp_path / "target"
    target.write_text("do not modify")
    lock = tmp_path / "replica.db.open.lock"
    lock.symlink_to(target)
    keys = FakeKeyStore()

    with pytest.raises(EncryptionUnavailable, match="opening lock"):
        open_device_replica(
            tmp_path / "replica.db",
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=keys,
        )

    assert keys.create_calls == 0
    assert target.read_text() == "do not modify"


def test_concurrent_first_open_provisions_one_key_and_shares_one_database(tmp_path):
    database = tmp_path / "replica.db"
    keys = FakeKeyStore()
    start = threading.Barrier(3)
    encrypted_results = []
    failures = []

    def open_replica():
        try:
            start.wait()
            store = open_device_replica(
                database,
                device_id=DEVICE,
                supported_schemas=SCHEMAS,
                key_store=keys,
            )
            try:
                encrypted_results.append(store.encrypted)
            finally:
                # SQLite connections must be closed by their creating thread.
                store.close()
        except Exception as exc:
            failures.append(exc)

    threads = [threading.Thread(target=open_replica) for _ in range(2)]
    for thread in threads:
        thread.start()
    start.wait()
    for thread in threads:
        thread.join(timeout=5)

    assert all(not thread.is_alive() for thread in threads)
    assert failures == []
    assert encrypted_results == [True, True]
    assert keys.create_calls == 1
    assert keys.load_calls == 1

