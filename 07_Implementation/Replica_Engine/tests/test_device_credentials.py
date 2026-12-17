import multiprocessing
import stat
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

import camp_replica.key_store as key_store
from camp_replica.device_credentials import (
    DeviceCredentialError,
    DeviceCredentialStore,
    SERVICE_NAME,
)


DEVICE = str(uuid.uuid4())


def _hold_device_credential_lock(lock_path, acquired, release):
    with key_store._exclusive_key_lock(Path(lock_path)):
        acquired.set()
        release.wait(timeout=30)


def _acquire_device_credential_lock(lock_path, acquired):
    with key_store._exclusive_key_lock(Path(lock_path)):
        acquired.set()


class FakeKeyring:
    __module__ = "keyring.backends.SecretService"
    __qualname__ = "Keyring"
    priority = 5

    def __init__(self, *, persist=True):
        self.values = {}
        self.persist = persist

    def get_password(self, service, account):
        return self.values.get((service, account))

    def set_password(self, service, account, password):
        if self.persist:
            self.values[(service, account)] = password

    def delete_password(self, service, account):
        self.values.pop((service, account), None)


@pytest.fixture(autouse=True)
def _provide_test_secret_service_class(monkeypatch):
    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=FakeKeyring)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)


def _use_test_backend(monkeypatch, backend_type):
    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=backend_type)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)


def test_initial_credential_is_stored_and_loaded_from_os_store(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(
        backend, lock_path=tmp_path / "device-credential.lock"
    )

    store.store_credential(DEVICE, "ssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssss")
    assert store.load_credential(DEVICE) == "ssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssss"
    assert backend.values[(SERVICE_NAME, DEVICE)] == "ssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssssss"
    assert stat.S_IMODE(
        (tmp_path / "device-credential.lock").stat().st_mode
    ) == 0o600


def test_initial_store_does_not_overwrite_existing_credential(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    store.store_credential(DEVICE, "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo")

    with pytest.raises(DeviceCredentialError, match="explicit rotation"):
        store.store_credential(DEVICE, "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr")

    assert store.load_credential(DEVICE) == "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"


def test_initial_store_allows_exact_retry_without_overwriting(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    credential = "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"

    store.store_credential(DEVICE, credential)
    store.store_credential(DEVICE, credential)

    assert store.load_credential(DEVICE) == credential
    assert backend.values[(SERVICE_NAME, DEVICE)] == credential


def test_initial_store_recovers_when_keyring_write_succeeds_but_readback_fails(
    tmp_path, monkeypatch
):
    class ReadbackFailureKeyring(FakeKeyring):
        def __init__(self):
            super().__init__()
            self.fail_next_read = False

        def set_password(self, service, account, password):
            super().set_password(service, account, password)
            self.fail_next_read = True

        def get_password(self, service, account):
            if self.fail_next_read:
                self.fail_next_read = False
                raise RuntimeError("temporary keyring read failure")
            return super().get_password(service, account)

    # The production validator accepts only exact approved backend classes.
    # Make this test double the exact class returned by the patched backend import.
    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=ReadbackFailureKeyring)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)
    backend = ReadbackFailureKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    credential = "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"

    with pytest.raises(DeviceCredentialError, match="Could not read"):
        store.store_credential(DEVICE, credential)

    # The original write reached the keyring. Repeating the same value is
    # accepted without overwriting or weakening the explicit-rotation rule.
    store.store_credential(DEVICE, credential)
    assert store.load_credential(DEVICE) == credential


def test_initial_store_rejects_different_credential_after_partial_success(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    original = "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"
    replacement = "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr"

    store.store_credential(DEVICE, original)
    with pytest.raises(DeviceCredentialError, match="explicit rotation"):
        store.store_credential(DEVICE, replacement)

    assert store.load_credential(DEVICE) == original


def test_rotation_requires_existing_credential_and_verifies_replacement(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="not stored"):
        store.rotate_credential(DEVICE, "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr")

    store.store_credential(DEVICE, "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo")
    store.rotate_credential(DEVICE, "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr")
    assert store.load_credential(DEVICE) == "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr"


def test_failed_persistence_does_not_report_success(tmp_path):
    backend = FakeKeyring(persist=False)
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="did not persist"):
        store.store_credential(DEVICE, "tttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttt")


def test_delete_removes_credential_and_is_idempotent(tmp_path):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    store.store_credential(DEVICE, "tttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttt")

    store.delete_credential(DEVICE)
    store.delete_credential(DEVICE)

    with pytest.raises(DeviceCredentialError, match="No registered"):
        store.load_credential(DEVICE)
    assert (SERVICE_NAME, DEVICE) not in backend.values


@pytest.mark.parametrize(
    "credential",
    [
        "",
        "short",
        "contains whitespace",
        "line\nbreak",
        "header\rvalue",
        "non-ascii-£",
        "x" * 129,
    ],
)
def test_invalid_credentials_are_rejected_before_storage(tmp_path, credential):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="invalid"):
        store.store_credential(DEVICE, credential)

    assert backend.values == {}


@pytest.mark.parametrize("device_id", ["not-a-uuid", DEVICE.upper()])
def test_noncanonical_device_identity_is_rejected(tmp_path, device_id):
    store = DeviceCredentialStore(
        FakeKeyring(), lock_path=tmp_path / "credential.lock"
    )

    with pytest.raises(DeviceCredentialError, match="identity"):
        store.store_credential(device_id, "tttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttt")


def test_rotation_write_failure_preserves_existing_credential(tmp_path, monkeypatch):
    class WriteFailureKeyring(FakeKeyring):
        def set_password(self, service, account, password):
            raise RuntimeError("private keyring write diagnostic")

    _use_test_backend(monkeypatch, WriteFailureKeyring)
    backend = WriteFailureKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    original = "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"
    replacement = "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr"
    backend.values[(SERVICE_NAME, DEVICE)] = original

    with pytest.raises(DeviceCredentialError, match="Could not save") as error:
        store.rotate_credential(DEVICE, replacement)

    assert "private" not in str(error.value)
    assert store.load_credential(DEVICE) == original


def test_rotation_readback_failure_can_be_retried_with_exact_proposal(tmp_path, monkeypatch):
    class ReadbackFailureKeyring(FakeKeyring):
        def __init__(self):
            super().__init__()
            self.fail_next_read = False
            self.fail_once = True

        def set_password(self, service, account, password):
            super().set_password(service, account, password)
            if self.fail_once:
                self.fail_next_read = True
                self.fail_once = False

        def get_password(self, service, account):
            if self.fail_next_read:
                self.fail_next_read = False
                raise RuntimeError("private keyring read diagnostic")
            return super().get_password(service, account)

    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=ReadbackFailureKeyring)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)
    backend = ReadbackFailureKeyring()
    original = "oooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooooo"
    replacement = "rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr"
    backend.values[(SERVICE_NAME, DEVICE)] = original
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="Could not read"):
        store.rotate_credential(DEVICE, replacement)

    store.rotate_credential(DEVICE, replacement)
    assert store.load_credential(DEVICE) == replacement


def test_delete_backend_failure_is_sanitized_and_preserves_credential(tmp_path, monkeypatch):
    class DeleteFailureKeyring(FakeKeyring):
        def delete_password(self, service, account):
            raise RuntimeError("private keyring deletion diagnostic")

    _use_test_backend(monkeypatch, DeleteFailureKeyring)
    backend = DeleteFailureKeyring()
    credential = "tttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttt"
    backend.values[(SERVICE_NAME, DEVICE)] = credential
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="Could not remove") as error:
        store.delete_credential(DEVICE)

    assert "private" not in str(error.value)
    assert store.load_credential(DEVICE) == credential


def test_delete_readback_failure_is_reported_and_retry_is_safe(tmp_path, monkeypatch):
    class DeleteFailureReadbackKeyring(FakeKeyring):
        def __init__(self):
            super().__init__()
            self.fail_next_read = False

        def delete_password(self, service, account):
            super().delete_password(service, account)
            self.fail_next_read = True

        def get_password(self, service, account):
            if self.fail_next_read:
                self.fail_next_read = False
                raise RuntimeError("private keyring read diagnostic")
            return super().get_password(service, account)

    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=DeleteFailureReadbackKeyring)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)
    backend = DeleteFailureReadbackKeyring()
    credential = "tttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttttt"
    backend.values[(SERVICE_NAME, DEVICE)] = credential
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="Could not read"):
        store.delete_credential(DEVICE)

    store.delete_credential(DEVICE)
    assert (SERVICE_NAME, DEVICE) not in backend.values


def test_device_credential_lock_is_released_when_process_terminates(tmp_path):
    context = multiprocessing.get_context("spawn")
    lock_path = str(tmp_path / "device-credential.lock")
    owner_acquired = context.Event()
    owner_release = context.Event()
    owner = context.Process(
        target=_hold_device_credential_lock,
        args=(lock_path, owner_acquired, owner_release),
    )

    try:
        owner.start()
        assert owner_acquired.wait(timeout=10), (
            "lock owner did not acquire credential lock"
        )
        owner.terminate()
        owner.join(timeout=5)
        assert not owner.is_alive(), "terminated lock owner did not exit"

        waiter_acquired = context.Event()
        waiter = context.Process(
            target=_acquire_device_credential_lock,
            args=(lock_path, waiter_acquired),
        )
        try:
            waiter.start()
            waiter.join(timeout=10)
            if waiter.is_alive():
                waiter.terminate()
                waiter.join(timeout=5)
            assert waiter.exitcode == 0, (
                "waiting process could not acquire released credential lock"
            )
            assert waiter_acquired.is_set()

            # Exercise the vault itself after lock recovery, not merely the
            # low-level lock helper.
            backend = FakeKeyring()
            store = DeviceCredentialStore(backend, lock_path=lock_path)
            credential = "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
            store.store_credential(DEVICE, credential)
            assert store.load_credential(DEVICE) == credential
        finally:
            if waiter.is_alive():
                waiter.terminate()
                waiter.join(timeout=5)
    finally:
        if owner.is_alive():
            owner.terminate()
            owner.join(timeout=5)



def test_load_sanitizes_keyring_read_failure(tmp_path, monkeypatch):
    class ReadFailureKeyring(FakeKeyring):
        def get_password(self, service, account):
            raise RuntimeError("private keyring read diagnostic")

    _use_test_backend(monkeypatch, ReadFailureKeyring)
    store = DeviceCredentialStore(
        ReadFailureKeyring(), lock_path=tmp_path / "credential.lock"
    )

    with pytest.raises(DeviceCredentialError, match="Could not read") as error:
        store.load_credential(DEVICE)

    assert "private" not in str(error.value)
    assert "diagnostic" not in str(error.value)


def test_load_rejects_malformed_credential_already_in_keyring(tmp_path):
    backend = FakeKeyring()
    malformed = "bad stored token"
    backend.values[(SERVICE_NAME, DEVICE)] = malformed
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")

    with pytest.raises(DeviceCredentialError, match="Stored device credential is invalid") as error:
        store.load_credential(DEVICE)

    assert malformed not in str(error.value)
    assert backend.values[(SERVICE_NAME, DEVICE)] == malformed


@pytest.mark.parametrize("length", [32, 128])
def test_credential_length_boundaries_are_accepted(tmp_path, length):
    backend = FakeKeyring()
    store = DeviceCredentialStore(backend, lock_path=tmp_path / "credential.lock")
    credential = "x" * length

    store.store_credential(DEVICE, credential)

    assert store.load_credential(DEVICE) == credential
    assert backend.values[(SERVICE_NAME, DEVICE)] == credential
