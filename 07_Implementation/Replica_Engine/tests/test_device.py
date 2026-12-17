"""Device-aware encrypted replica opening and key lifecycle tests."""

import multiprocessing
import stat
from pathlib import Path

import pytest

from camp_replica import EncryptionUnavailable, OSKeyStoreError
from camp_replica.device import _exclusive_open_lock, open_device_replica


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


class SharedProcessKeyStore:
    """File-independent key-store fake with state shared by spawned processes."""

    def __init__(self, values, calls, lock):
        self.values = values
        self.calls = calls
        self.lock = lock

    def load_or_create_key(self, device_id):
        with self.lock:
            self.calls.append("create")
            if device_id not in self.values:
                self.values[device_id] = bytes(range(32)).hex()
            return bytes.fromhex(self.values[device_id])

    def load_key(self, device_id):
        with self.lock:
            self.calls.append("load")
            value = self.values.get(device_id)
            if value is None:
                raise OSKeyStoreError("No replica encryption key exists")
            return bytes.fromhex(value)


def _open_replica_in_process(database, values, calls, key_lock, start, results):
    try:
        start.wait(timeout=10)
        keys = SharedProcessKeyStore(values, calls, key_lock)
        store = open_device_replica(
            database,
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=keys,
        )
        try:
            results.put(("ok", store.encrypted))
        finally:
            store.close()
    except Exception as exc:
        results.put(("error", type(exc).__name__, str(exc)))


def _hold_open_lock_in_process(lock_path, acquired, release):
    with _exclusive_open_lock(Path(lock_path)):
        acquired.set()
        release.wait(timeout=30)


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


def test_concurrent_first_open_across_processes_provisions_one_key(tmp_path):
    context = multiprocessing.get_context("spawn")
    database = str(tmp_path / "replica.db")

    with context.Manager() as manager:
        values = manager.dict()
        calls = manager.list()
        key_lock = manager.Lock()
        start = context.Barrier(3)
        results = context.Queue()
        processes = [
            context.Process(
                target=_open_replica_in_process,
                args=(database, values, calls, key_lock, start, results),
            )
            for _ in range(2)
        ]

        for process in processes:
            process.start()
        start.wait(timeout=10)

        for process in processes:
            process.join(timeout=20)

        still_running = [process for process in processes if process.is_alive()]
        for process in still_running:
            process.terminate()
            process.join(timeout=5)

        assert not still_running, "concurrent replica opens did not finish"
        assert [process.exitcode for process in processes] == [0, 0]
        outcomes = [results.get(timeout=5) for _ in processes]
        assert outcomes == [("ok", True), ("ok", True)]
        assert list(calls).count("create") == 1
        assert list(calls).count("load") == 1
        assert len(values) == 1
        assert DEVICE in values


def test_open_lock_is_released_when_process_terminates(tmp_path):
    context = multiprocessing.get_context("spawn")
    lock_path = str(tmp_path / "replica.db.open.lock")
    acquired = context.Event()
    release = context.Event()
    process = context.Process(
        target=_hold_open_lock_in_process,
        args=(lock_path, acquired, release),
    )

    process.start()
    try:
        assert acquired.wait(timeout=10), "child process did not acquire opening lock"
        process.terminate()
        process.join(timeout=5)
        assert not process.is_alive(), "terminated lock owner did not exit"

        keys = FakeKeyStore()
        store = open_device_replica(
            tmp_path / "replica.db",
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=keys,
        )
        try:
            assert store.encrypted is True
        finally:
            store.close()

        assert keys.create_calls == 1
        assert keys.load_calls == 0
    finally:
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)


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


def test_open_lock_hard_link_is_rejected_without_changing_target(tmp_path):
    target = tmp_path / "target"
    target.write_text("do not modify")
    target.chmod(0o644)
    lock = tmp_path / "replica.db.open.lock"
    lock.hardlink_to(target)
    original_mode = stat.S_IMODE(target.stat().st_mode)
    keys = FakeKeyStore()

    with pytest.raises(EncryptionUnavailable, match="hard-linked aliases"):
        open_device_replica(
            tmp_path / "replica.db",
            device_id=DEVICE,
            supported_schemas=SCHEMAS,
            key_store=keys,
        )

    assert target.read_text() == "do not modify"
    assert stat.S_IMODE(target.stat().st_mode) == original_mode
    assert keys.create_calls == 0
    assert keys.load_calls == 0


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



def test_open_lock_release_failure_does_not_mask_key_store_error(tmp_path, monkeypatch):
    import camp_replica.device as device_module

    database = tmp_path / "replica.db"
    database.write_bytes(b"existing encrypted database")
    before = database.read_bytes()
    keys = FakeKeyStore()
    original_flock = device_module.fcntl.flock

    def fail_unlock(descriptor, operation):
        if operation == device_module.fcntl.LOCK_UN:
            raise OSError("simulated opening-lock release failure")
        return original_flock(descriptor, operation)

    monkeypatch.setattr(device_module.fcntl, "flock", fail_unlock)
    with pytest.raises(OSKeyStoreError, match="No replica encryption key exists"):
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )

    assert keys.load_calls == 1
    assert keys.create_calls == 0
    assert database.read_bytes() == before


def test_open_lock_does_not_relabel_database_open_oserror(tmp_path, monkeypatch):
    import camp_replica.device as device_module

    database = tmp_path / "replica.db"
    database.write_bytes(b"existing encrypted database")
    keys = FakeKeyStore(bytes(range(32)))

    def fail_database_open(*args, **kwargs):
        raise OSError("simulated database open failure")

    monkeypatch.setattr(device_module.ReplicaStore, "open_encrypted", fail_database_open)
    with pytest.raises(OSError, match="simulated database open failure"):
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )


def test_open_lock_close_failure_does_not_mask_key_store_error(tmp_path, monkeypatch):
    import camp_replica.device as device_module

    database = tmp_path / "replica.db"
    database.write_bytes(b"existing encrypted database")
    keys = FakeKeyStore()
    original_flock = device_module.fcntl.flock
    original_close = device_module.os.close
    open_lock_descriptor = None
    close_error_reported = False

    def record_lock(descriptor, operation):
        nonlocal open_lock_descriptor
        result = original_flock(descriptor, operation)
        if operation == device_module.fcntl.LOCK_EX and open_lock_descriptor is None:
            open_lock_descriptor = descriptor
        return result

    def close_then_report_error(descriptor):
        nonlocal close_error_reported
        original_close(descriptor)
        if descriptor == open_lock_descriptor:
            close_error_reported = True
            raise OSError("simulated opening-lock descriptor close failure")

    monkeypatch.setattr(device_module.fcntl, "flock", record_lock)
    monkeypatch.setattr(device_module.os, "close", close_then_report_error)
    with pytest.raises(OSKeyStoreError, match="No replica encryption key exists"):
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )

    assert close_error_reported
    assert keys.load_calls == 1
    assert keys.create_calls == 0
    assert database.read_bytes() == b"existing encrypted database"


@pytest.mark.parametrize("failure_point", ["fstat", "fchmod", "flock"])
def test_open_lock_acquisition_os_errors_are_sanitized_before_key_access(
    tmp_path, monkeypatch, failure_point
):
    import camp_replica.device as device_module

    database = tmp_path / "replica.db"
    keys = FakeKeyStore()

    if failure_point == "fstat":
        import os

        lock_path = database.with_name(database.name + ".open.lock")
        original_open = device_module.os.open
        original_fstat = device_module.os.fstat
        lock_descriptor = None

        def record_lock_open(path, flags, mode=0o777):
            nonlocal lock_descriptor
            descriptor = original_open(path, flags, mode)
            if os.fspath(path) == os.fspath(lock_path):
                lock_descriptor = descriptor
            return descriptor

        def fail_lock_fstat(descriptor):
            if descriptor == lock_descriptor:
                raise OSError("private descriptor diagnostic")
            return original_fstat(descriptor)

        monkeypatch.setattr(device_module.os, "open", record_lock_open)
        monkeypatch.setattr(device_module.os, "fstat", fail_lock_fstat)
    elif failure_point == "fchmod":
        def fail_fchmod(descriptor, mode):
            raise OSError("private permission diagnostic")
        monkeypatch.setattr(device_module.os, "fchmod", fail_fchmod)
    else:
        def fail_flock(descriptor, operation):
            raise OSError("private flock diagnostic")
        monkeypatch.setattr(device_module.fcntl, "flock", fail_flock)

    with pytest.raises(
        EncryptionUnavailable, match="Could not securely acquire the replica opening lock"
    ) as error:
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )

    assert "private" not in str(error.value)
    assert keys.load_calls == 0
    assert keys.create_calls == 0
    assert not database.exists()



def test_database_parent_directory_preparation_failure_is_sanitized_before_key_access(
    tmp_path, monkeypatch
):
    from pathlib import Path

    database = tmp_path / "nested" / "replica.db"
    keys = FakeKeyStore()
    original_mkdir = Path.mkdir

    def fail_database_directory(path, *args, **kwargs):
        if path == database.parent:
            raise OSError("private directory diagnostic")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", fail_database_directory)
    with pytest.raises(
        EncryptionUnavailable, match="Could not prepare the replica database directory"
    ) as error:
        open_device_replica(
            database, device_id=DEVICE, supported_schemas=SCHEMAS, key_store=keys
        )

    assert "private" not in str(error.value)
    assert keys.load_calls == 0
    assert keys.create_calls == 0
    assert not database.parent.exists()
