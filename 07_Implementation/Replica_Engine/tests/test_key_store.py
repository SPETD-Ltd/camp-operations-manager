import multiprocessing
import os
import stat
import threading
from pathlib import Path
import uuid
from types import SimpleNamespace

import pytest

import camp_replica.key_store as key_store
from camp_replica.key_store import (
    OSKeyStore,
    OSKeyStoreError,
    SERVICE_NAME,
    validate_system_backend,
)


DEVICE = str(uuid.uuid4())


def _hold_key_lock_in_process(lock_path, acquired, release):
    with key_store._exclusive_key_lock(Path(lock_path)):
        acquired.set()
        release.wait(timeout=30)


def _acquire_key_lock_in_process(lock_path, acquired):
    with key_store._exclusive_key_lock(Path(lock_path)):
        acquired.set()


class FakeKeyring:
    # The test import hook treats this class as the pinned SecretService class.
    __module__ = "keyring.backends.SecretService"
    __qualname__ = "Keyring"
    priority = 5

    def __init__(self, *, persist=True):
        self.values = {}
        self.persist = persist
        self.fail_reads = False

    def get_password(self, service, account):
        if self.fail_reads:
            raise RuntimeError("private backend diagnostic")
        return self.values.get((service, account))

    def set_password(self, service, account, password):
        if self.persist:
            self.values[(service, account)] = password


@pytest.fixture(autouse=True)
def _provide_test_secret_service_class(monkeypatch):
    # Keep key-store unit tests independent of an actual desktop D-Bus session.
    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=FakeKeyring)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)


def test_key_lock_is_released_when_process_terminates(tmp_path):
    context = multiprocessing.get_context("spawn")
    lock_path = str(tmp_path / "replica.key.lock")
    owner_acquired = context.Event()
    owner_release = context.Event()
    owner = context.Process(
        target=_hold_key_lock_in_process,
        args=(lock_path, owner_acquired, owner_release),
    )

    owner.start()
    try:
        assert owner_acquired.wait(timeout=10), "child process did not acquire key lock"
        owner.terminate()
        owner.join(timeout=5)
        assert not owner.is_alive(), "terminated key-lock owner did not exit"

        waiter_acquired = context.Event()
        waiter = context.Process(
            target=_acquire_key_lock_in_process,
            args=(lock_path, waiter_acquired),
        )
        waiter.start()
        waiter.join(timeout=10)
        if waiter.is_alive():
            waiter.terminate()
            waiter.join(timeout=5)
        assert not waiter.is_alive(), "key lock remained blocked after owner termination"
        assert waiter.exitcode == 0
        assert waiter_acquired.is_set()

        backend = FakeKeyring()
        store = OSKeyStore(backend, lock_path=lock_path)
        key = store.load_or_create_key(DEVICE)
        assert len(key) == 32
        assert backend.values[(SERVICE_NAME, DEVICE)] == key.hex()
    finally:
        if owner.is_alive():
            owner.terminate()
            owner.join(timeout=5)


def test_load_or_create_persists_and_returns_a_256_bit_key(tmp_path):
    backend = FakeKeyring()
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")

    key = store.load_or_create_key(DEVICE)

    assert isinstance(key, bytes)
    assert len(key) == 32
    assert backend.values[(SERVICE_NAME, DEVICE)] == key.hex()
    assert store.load_key(DEVICE) == key
    assert stat.S_IMODE((tmp_path / "replica.key.lock").stat().st_mode) == 0o600


def test_load_key_never_creates_a_replacement(tmp_path):
    store = OSKeyStore(FakeKeyring(), lock_path=tmp_path / "replica.key.lock")

    with pytest.raises(OSKeyStoreError, match="No replica encryption key exists"):
        store.load_key(DEVICE)


def test_existing_key_is_reused_without_rotation(tmp_path):
    backend = FakeKeyring()
    original = bytes(range(32))
    backend.values[(SERVICE_NAME, DEVICE)] = original.hex()
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")

    assert store.load_or_create_key(DEVICE) == original
    assert backend.values[(SERVICE_NAME, DEVICE)] == original.hex()


@pytest.mark.parametrize("value", ["not-hex", "00" * 31, "00" * 33, ""])
def test_malformed_stored_key_fails_closed(tmp_path, value):
    backend = FakeKeyring()
    backend.values[(SERVICE_NAME, DEVICE)] = value
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")

    with pytest.raises(OSKeyStoreError, match="Stored replica encryption key is invalid"):
        store.load_or_create_key(DEVICE)


def test_keyring_read_failure_is_sanitized(tmp_path):
    backend = FakeKeyring()
    backend.fail_reads = True
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")

    with pytest.raises(OSKeyStoreError) as error:
        store.load_or_create_key(DEVICE)

    assert "private backend diagnostic" not in str(error.value)


def test_keyring_write_must_be_read_back_exactly(tmp_path):
    backend = FakeKeyring(persist=False)
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")

    with pytest.raises(OSKeyStoreError, match="did not persist"):
        store.load_or_create_key(DEVICE)


def test_concurrent_first_run_creates_one_shared_key(tmp_path):
    backend = FakeKeyring()
    lock_path = tmp_path / "replica.key.lock"
    stores = [
        OSKeyStore(backend, lock_path=lock_path),
        OSKeyStore(backend, lock_path=lock_path),
    ]
    start = threading.Barrier(3)
    results = []
    failures = []

    def provision(store):
        try:
            start.wait()
            results.append(store.load_or_create_key(DEVICE))
        except Exception as exc:
            failures.append(exc)

    threads = [threading.Thread(target=provision, args=(store,)) for store in stores]
    for thread in threads:
        thread.start()
    start.wait()
    for thread in threads:
        thread.join(timeout=3)

    assert all(not thread.is_alive() for thread in threads)
    assert failures == []
    assert len(results) == 2
    assert results[0] == results[1]
    assert len(backend.values) == 1


def test_key_lock_refuses_a_hard_link_without_changing_target(tmp_path):
    target = tmp_path / "target"
    target.write_text("do not modify")
    target.chmod(0o644)
    lock_path = tmp_path / "replica.key.lock"
    lock_path.hardlink_to(target)
    store = OSKeyStore(FakeKeyring(), lock_path=lock_path)
    original_mode = stat.S_IMODE(target.stat().st_mode)

    with pytest.raises(OSKeyStoreError, match="hard-linked aliases"):
        store.load_or_create_key(DEVICE)

    assert target.read_text() == "do not modify"
    assert stat.S_IMODE(target.stat().st_mode) == original_mode
    assert not store._backend.values


def test_key_lock_descriptor_inspection_failure_is_sanitized(tmp_path, monkeypatch):
    lock_path = tmp_path / "replica.key.lock"
    store = OSKeyStore(FakeKeyring(), lock_path=lock_path)

    def fail_fstat(descriptor):
        raise OSError("private descriptor diagnostic")

    monkeypatch.setattr(key_store, "_fstat", fail_fstat)
    with pytest.raises(OSKeyStoreError, match="Could not acquire") as error:
        store.load_or_create_key(DEVICE)

    assert "private descriptor diagnostic" not in str(error.value)
    assert not store._backend.values


def test_key_lock_refuses_a_fifo_without_blocking(tmp_path):
    lock_path = tmp_path / "replica.key.lock"
    os.mkfifo(lock_path)
    store = OSKeyStore(FakeKeyring(), lock_path=lock_path)

    with pytest.raises(OSKeyStoreError, match="not a regular file"):
        store.load_or_create_key(DEVICE)

    assert not store._backend.values


def test_key_lock_refuses_a_symlink(tmp_path):
    target = tmp_path / "target"
    target.write_text("do not modify")
    lock_path = tmp_path / "replica.key.lock"
    lock_path.symlink_to(target)
    store = OSKeyStore(FakeKeyring(), lock_path=lock_path)

    with pytest.raises(OSKeyStoreError, match="coordination lock"):
        store.load_or_create_key(DEVICE)

    assert target.read_text() == "do not modify"


@pytest.mark.parametrize(
    ("platform_name", "module", "class_name", "accepted"),
    [
        ("Darwin", "keyring.backends.macOS", "Keyring", True),
        ("Linux", "keyring.backends.SecretService", "Keyring", True),
        ("Linux", "keyring.backends.libsecret", "Keyring", True),
        ("Linux", "keyring.backends.kwallet", "DBusKeyring", True),
        ("Linux", "keyring.backends.null", "Keyring", False),
        ("Linux", "keyrings.alt.file", "PlaintextKeyring", False),
        ("Windows", "keyring.backends.Windows", "WinVaultKeyring", False),
    ],
)
def test_system_backend_allowlist(
    monkeypatch, platform_name, module, class_name, accepted
):
    backend_type = type(class_name, (), {"priority": 5})
    modules = {module: SimpleNamespace(**{class_name: backend_type})}

    def import_backend(module_name):
        if module_name not in modules:
            raise ImportError(module_name)
        return modules[module_name]

    monkeypatch.setattr(key_store, "import_module", import_backend)
    backend = backend_type()

    if accepted:
        assert validate_system_backend(backend, platform_name=platform_name) is backend
    else:
        with pytest.raises(OSKeyStoreError, match="approved"):
            validate_system_backend(backend, platform_name=platform_name)


def test_backend_with_spoofed_module_and_class_names_is_rejected(monkeypatch):
    trusted_type = type("Keyring", (), {"priority": 5})
    impostor_type = type(
        "Keyring",
        (),
        {
            "__module__": "keyring.backends.SecretService",
            "__qualname__": "Keyring",
            "priority": 5,
        },
    )
    monkeypatch.setattr(
        key_store,
        "import_module",
        lambda name: SimpleNamespace(Keyring=trusted_type),
    )

    with pytest.raises(OSKeyStoreError, match="approved"):
        validate_system_backend(impostor_type(), platform_name="Linux")


@pytest.mark.parametrize(
    "priority",
    [0, -1, float("nan"), float("inf"), float("-inf"), True, None, "5"],
)
def test_system_backend_with_invalid_priority_is_rejected(monkeypatch, priority):
    backend_type = type("Keyring", (), {"priority": priority})
    monkeypatch.setattr(
        key_store,
        "import_module",
        lambda name: SimpleNamespace(Keyring=backend_type),
    )

    with pytest.raises(OSKeyStoreError, match="not secure or available"):
        validate_system_backend(backend_type(), platform_name="Darwin")


def test_device_id_must_be_canonical_uuid(tmp_path):
    store = OSKeyStore(FakeKeyring(), lock_path=tmp_path / "replica.key.lock")

    with pytest.raises(OSKeyStoreError, match="device identity"):
        store.load_or_create_key(DEVICE.upper())


def test_lock_release_failure_does_not_mask_credential_store_error(tmp_path, monkeypatch):
    backend = FakeKeyring()
    backend.fail_reads = True
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")
    original_flock = key_store.fcntl.flock

    def fail_unlock(descriptor, operation):
        if operation == key_store.fcntl.LOCK_UN:
            raise OSError("simulated lock release failure")
        return original_flock(descriptor, operation)

    monkeypatch.setattr(key_store.fcntl, "flock", fail_unlock)
    with pytest.raises(OSKeyStoreError, match="Could not read the replica encryption key"):
        store.load_or_create_key(DEVICE)


def test_lock_context_preserves_oserror_from_credential_operation(tmp_path, monkeypatch):
    store = OSKeyStore(FakeKeyring(), lock_path=tmp_path / "replica.key.lock")

    def fail_read(account):
        raise OSError("simulated credential operation failure")

    monkeypatch.setattr(store, "_read", fail_read)
    with pytest.raises(OSError, match="simulated credential operation failure"):
        store.load_key(DEVICE)


def test_lock_close_failure_does_not_mask_credential_store_error(tmp_path, monkeypatch):
    backend = FakeKeyring()
    backend.fail_reads = True
    store = OSKeyStore(backend, lock_path=tmp_path / "replica.key.lock")
    original_flock = key_store.fcntl.flock
    original_close = key_store.os.close
    lock_descriptor = None
    close_error_reported = False

    def record_lock(descriptor, operation):
        nonlocal lock_descriptor
        result = original_flock(descriptor, operation)
        if operation == key_store.fcntl.LOCK_EX:
            lock_descriptor = descriptor
        return result

    def close_then_report_error(descriptor):
        nonlocal close_error_reported
        original_close(descriptor)
        if descriptor == lock_descriptor:
            close_error_reported = True
            raise OSError("simulated lock descriptor close failure")

    monkeypatch.setattr(key_store.fcntl, "flock", record_lock)
    monkeypatch.setattr(key_store.os, "close", close_then_report_error)
    with pytest.raises(OSKeyStoreError, match="Could not read the replica encryption key"):
        store.load_or_create_key(DEVICE)
    assert close_error_reported


def test_key_lock_parent_directory_failure_is_sanitized(tmp_path, monkeypatch):
    lock_path = tmp_path / "missing" / "nested" / "replica.key.lock"
    store = OSKeyStore(FakeKeyring(), lock_path=lock_path)
    original_mkdir = Path.mkdir

    def fail_target_directory(path, *args, **kwargs):
        if path == lock_path.parent:
            raise OSError("private filesystem diagnostic")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", fail_target_directory)
    with pytest.raises(
        OSKeyStoreError,
        match="Could not securely prepare the replica key coordination lock directory",
    ) as error:
        store.load_key(DEVICE)

    assert "private filesystem diagnostic" not in str(error.value)
    assert not lock_path.parent.exists()


@pytest.mark.parametrize("failure_point", ["fstat", "fchmod", "flock"])
def test_key_lock_acquisition_os_errors_are_sanitized_before_backend_access(
    tmp_path, monkeypatch, failure_point
):
    store_backend = FakeKeyring()
    store = OSKeyStore(store_backend, lock_path=tmp_path / "replica.key.lock")

    if failure_point == "fstat":
        lock_path = tmp_path / "replica.key.lock"
        original_open = key_store.os.open
        original_fstat = key_store.os.fstat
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

        import os
        monkeypatch.setattr(key_store.os, "open", record_lock_open)
        monkeypatch.setattr(key_store.os, "fstat", fail_lock_fstat)
    elif failure_point == "fchmod":
        def fail_fchmod(descriptor, mode):
            raise OSError("private permission diagnostic")
        monkeypatch.setattr(key_store.os, "fchmod", fail_fchmod)
    else:
        def fail_flock(descriptor, operation):
            raise OSError("private flock diagnostic")
        monkeypatch.setattr(key_store.fcntl, "flock", fail_flock)

    with pytest.raises(OSKeyStoreError, match="Could not acquire the replica key coordination lock") as error:
        store.load_or_create_key(DEVICE)

    assert "private" not in str(error.value)
    assert store_backend.values == {}
