import os
import uuid
from dataclasses import dataclass

import pytest

from camp_replica.initialization_marker import prepare_initialization_marker

from camp_replica import (
    EncryptionUnavailable,
    ReplicaBootstrapper,
    ReplicaIntegrityError,
    ReplicaRecoveryRequired,
    ReplicaStore,
)
class FakeCredentialStoreLocked(RuntimeError):
    pass


class FakeCredentialStoreUnavailable(RuntimeError):
    pass


@dataclass
class FakeRecord:
    installation_id: str
    key_version: int
    state: str


class FakeLock:
    def __init__(self, events, name):
        self.events = events
        self.name = name
        self.locked = False

    def __enter__(self):
        self.locked = True
        self.events.append(f"{self.name}:enter")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.events.append(f"{self.name}:exit")
        self.locked = False


class FakeRecordStore:
    def __init__(self, record=None, events=None):
        self.record = record
        self.events = events if events is not None else []
        self.fail_mark_ready_once = False

    def _require_lock(self, lock):
        assert lock.locked is True

    def read(self, lock):
        self._require_lock(lock)
        self.events.append("record:read")
        return self.record

    def create_initializing_if_absent(self, lock, *, key_version=1):
        self._require_lock(lock)
        self.events.append("record:create")
        if self.record is None:
            self.record = FakeRecord(str(uuid.uuid4()), key_version, "initializing")
        return self.record

    def mark_ready(self, lock, *, installation_id, key_version):
        self._require_lock(lock)
        self.events.append("record:mark-ready")
        if self.fail_mark_ready_once:
            self.fail_mark_ready_once = False
            raise RuntimeError("simulated record update interruption")
        assert self.record is not None
        assert self.record.installation_id == installation_id
        assert self.record.key_version == key_version
        self.record.state = "ready"
        return self.record


class FakeKeyStore:
    def __init__(self, keys=None):
        self.keys = dict(keys or {})
        self.create_count = 0
        self.get_count = 0
        self.locked = False
        self.unavailable = False

    def get_key(self, installation_id, key_version=1):
        self.get_count += 1
        if self.locked:
            raise FakeCredentialStoreLocked("test key store locked")
        if self.unavailable:
            raise FakeCredentialStoreUnavailable("test key store unavailable")
        return self.keys.get((installation_id, key_version))

    def create_key_if_absent(self, installation_id, key_version=1):
        if self.locked:
            raise FakeCredentialStoreLocked("test key store locked")
        if self.unavailable:
            raise FakeCredentialStoreUnavailable("test key store unavailable")
        identity = (installation_id, key_version)
        if identity not in self.keys:
            self.keys[identity] = b"K" * 32
            self.create_count += 1
        return self.keys[identity]


def _build_bootstrapper(tmp_path, *, record=None, keys=None, events=None, record_store=None, key_store=None, store_opener=None):
    events = events if events is not None else []
    record_store = record_store or FakeRecordStore(record, events)
    key_store = key_store or FakeKeyStore(keys)

    def bootstrap_lock_factory(directory, *, timeout):
        return FakeLock(events, "bootstrap")

    def installation_lock_factory(directory, installation_id, *, timeout):
        events.append(f"installation:requested:{installation_id}")
        return FakeLock(events, "installation")

    kwargs = {}
    if store_opener is not None:
        kwargs["store_opener"] = store_opener

    bootstrapper = ReplicaBootstrapper(
        application_data_directory=tmp_path,
        database_path=tmp_path / "replica.db",
        record_store=record_store,
        key_store=key_store,
        bootstrap_lock_factory=bootstrap_lock_factory,
        installation_lock_factory=installation_lock_factory,
        supported_schemas={"employee": {1}},
        **kwargs,
    )
    return bootstrapper, record_store, key_store, events


def _create_encrypted_database(tmp_path, installation_id, key, key_version=1):
    store = ReplicaStore.open_encrypted(
        tmp_path / "replica.db",
        key=key,
        installation_id=installation_id,
        key_version=key_version,
        supported_schemas={"employee": {1}},
    )
    store.close()


def test_record_store_must_share_application_data_directory(tmp_path):
    records = FakeRecordStore()
    records.directory = tmp_path / "different-directory"

    with pytest.raises(ValueError, match="same application data directory"):
        _build_bootstrapper(tmp_path, record_store=records)


def test_orphaned_initialization_marker_requires_recovery_without_creating_key(tmp_path):
    marker_path = tmp_path / "replica.db.initializing"
    marker_path.write_bytes(b"orphaned initialization marker")

    bootstrapper, records, keys, _ = _build_bootstrapper(tmp_path)

    with pytest.raises(ReplicaRecoveryRequired, match="marker exists without its installation record"):
        bootstrapper.open_or_initialize()

    assert records.record is None
    assert keys.create_count == 0
    assert (tmp_path / "replica.db.initializing").is_file()
    assert not (tmp_path / "replica.db").exists()


def test_missing_key_with_existing_first_run_marker_never_creates_replacement(tmp_path):
    installation_id = str(uuid.uuid4())
    record = FakeRecord(installation_id, 1, "initializing")
    marker_path = tmp_path / "replica.db.initializing"
    marker_path.write_bytes(b"marker proves original key was already persisted")

    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
    )

    with pytest.raises(
        ReplicaRecoveryRequired,
        match="marker exists but its matching credential-store key is missing",
    ):
        bootstrapper.open_or_initialize()

    assert records.record.state == "initializing"
    assert keys.get_count == 1
    assert keys.create_count == 0
    assert marker_path.is_file()
    assert not (tmp_path / "replica.db").exists()


def test_new_installation_creates_record_key_and_encrypted_database(tmp_path):
    bootstrapper, records, keys, events = _build_bootstrapper(tmp_path)

    store = bootstrapper.open_or_initialize()
    try:
        assert store.encrypted is True
        assert store.installation_id == records.record.installation_id
        assert store.key_version == 1
        assert records.record.state == "ready"
        assert keys.create_count == 1
        assert (tmp_path / "replica.db").exists()
        identity = store._db.execute(
            "SELECT installation_id, key_version FROM replica_installation WHERE singleton = 1"
        ).fetchone()
        assert identity == (records.record.installation_id, 1)
    finally:
        store.close()

    assert events.index("bootstrap:enter") < events.index("installation:enter")
    assert events.index("record:mark-ready") < events.index("installation:exit")
    assert events.index("installation:exit") < events.index("bootstrap:exit")


def test_ready_installation_reopens_without_creating_another_key(tmp_path):
    bootstrapper, records, keys, _ = _build_bootstrapper(tmp_path)

    first = bootstrapper.open_or_initialize()
    first.close()
    second = bootstrapper.open_or_initialize()
    try:
        assert records.record.state == "ready"
        assert keys.create_count == 1
        assert second.installation_id == records.record.installation_id
    finally:
        second.close()


def test_interrupted_first_run_reuses_key_when_database_is_absent(tmp_path):
    installation_id = str(uuid.uuid4())
    record = FakeRecord(installation_id, 1, "initializing")
    key = b"R" * 32
    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        keys={(installation_id, 1): key},
    )

    store = bootstrapper.open_or_initialize()
    try:
        assert store.installation_id == installation_id
        assert records.record.state == "ready"
        assert keys.create_count == 0
    finally:
        store.close()


def test_interrupted_first_run_resumes_existing_database_and_key(tmp_path):
    installation_id = str(uuid.uuid4())
    key = b"D" * 32
    record = FakeRecord(installation_id, 1, "initializing")
    _create_encrypted_database(tmp_path, installation_id, key)

    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        keys={(installation_id, 1): key},
    )

    store = bootstrapper.open_or_initialize()
    try:
        assert store.installation_id == installation_id
        assert records.record.state == "ready"
        assert keys.create_count == 0
    finally:
        store.close()


def test_initializing_record_with_existing_database_never_generates_missing_key(tmp_path):
    installation_id = str(uuid.uuid4())
    record = FakeRecord(installation_id, 1, "initializing")
    (tmp_path / "replica.db").write_bytes(b"")

    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
    )

    with pytest.raises(ReplicaRecoveryRequired, match="replacement key"):
        bootstrapper.open_or_initialize()

    assert records.record.state == "initializing"
    assert keys.create_count == 0


def test_ready_record_without_database_requires_recovery(tmp_path):
    record = FakeRecord(str(uuid.uuid4()), 1, "ready")
    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaRecoveryRequired, match="ready installation"):
        bootstrapper.open_or_initialize()

    assert keys.create_count == 0


def test_database_without_installation_record_requires_recovery(tmp_path):
    (tmp_path / "replica.db").write_bytes(b"existing encrypted data")
    bootstrapper, records, keys, _ = _build_bootstrapper(tmp_path)

    with pytest.raises(ReplicaRecoveryRequired, match="without its installation record"):
        bootstrapper.open_or_initialize()

    assert records.record is None
    assert keys.create_count == 0


def test_ready_database_without_matching_key_requires_recovery(tmp_path):
    installation_id = str(uuid.uuid4())
    key = b"Q" * 32
    record = FakeRecord(installation_id, 1, "ready")
    _create_encrypted_database(tmp_path, installation_id, key)

    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaRecoveryRequired, match="no matching credential-store key"):
        bootstrapper.open_or_initialize()

    assert keys.create_count == 0


@pytest.mark.parametrize(
    "failure_type",
    [FakeCredentialStoreLocked, FakeCredentialStoreUnavailable],
)
def test_credential_store_failure_never_creates_database(tmp_path, failure_type):
    record = FakeRecord(str(uuid.uuid4()), 1, "initializing")
    key_store = FakeKeyStore()
    if failure_type is FakeCredentialStoreLocked:
        key_store.locked = True
    else:
        key_store.unavailable = True
    bootstrapper, records, _, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        key_store=key_store,
    )

    with pytest.raises(failure_type):
        bootstrapper.open_or_initialize()

    assert records.record.state == "initializing"
    assert not (tmp_path / "replica.db").exists()
    assert key_store.create_count == 0


def test_malformed_credential_key_fails_before_database_creation(tmp_path):
    installation_id = str(uuid.uuid4())
    record = FakeRecord(installation_id, 1, "initializing")
    key_store = FakeKeyStore(keys={(installation_id, 1): b"short"})
    bootstrapper, _, _, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        key_store=key_store,
    )

    with pytest.raises(EncryptionUnavailable, match="32-byte SQLCipher key"):
        bootstrapper.open_or_initialize()

    assert not (tmp_path / "replica.db").exists()
    assert key_store.create_count == 0


def test_newly_created_key_must_match_credential_store_read_back(tmp_path):
    installation_id = str(uuid.uuid4())
    record = FakeRecord(installation_id, 1, "initializing")

    class MismatchedCreateKeyStore(FakeKeyStore):
        def create_key_if_absent(self, installation_id, key_version=1):
            self.create_count += 1
            self.keys[(installation_id, key_version)] = b"S" * 32
            return b"T" * 32

    key_store = MismatchedCreateKeyStore()
    bootstrapper, _, _, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        key_store=key_store,
    )

    with pytest.raises(ReplicaIntegrityError, match="could not be verified by read-back"):
        bootstrapper.open_or_initialize()

    assert key_store.create_count == 1
    assert key_store.get_count == 2
    assert not (tmp_path / "replica.db").exists()


@pytest.mark.parametrize("invalid_state", ["complete", [], None, 1])
def test_unknown_or_malformed_installation_state_fails_closed_before_key_lookup(
    tmp_path, invalid_state
):
    record = FakeRecord(str(uuid.uuid4()), 1, invalid_state)
    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaIntegrityError, match="unsupported lifecycle state"):
        bootstrapper.open_or_initialize()

    assert keys.get_count == 0
    assert keys.create_count == 0


def test_database_installation_identity_mismatch_fails_closed(tmp_path):
    record_id = str(uuid.uuid4())
    database_id = str(uuid.uuid4())
    key = b"M" * 32
    record = FakeRecord(record_id, 1, "ready")
    _create_encrypted_database(tmp_path, database_id, key)
    bootstrapper, _, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        keys={(record_id, 1): key},
    )

    with pytest.raises(ReplicaIntegrityError, match="identity or key version"):
        bootstrapper.open_or_initialize()

    assert keys.create_count == 0


def test_database_key_version_mismatch_fails_closed(tmp_path):
    installation_id = str(uuid.uuid4())
    key = b"V" * 32
    record = FakeRecord(installation_id, 1, "ready")
    _create_encrypted_database(tmp_path, installation_id, key, key_version=2)
    bootstrapper, _, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        keys={(installation_id, 1): key},
    )

    with pytest.raises(ReplicaIntegrityError, match="identity or key version"):
        bootstrapper.open_or_initialize()

    assert keys.create_count == 0


def test_ready_installation_with_empty_database_requires_recovery(tmp_path):
    record = FakeRecord(str(uuid.uuid4()), 1, "ready")
    (tmp_path / "replica.db").write_bytes(b"")
    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaRecoveryRequired, match="usable database"):
        bootstrapper.open_or_initialize()

    assert keys.create_count == 0


@pytest.mark.skipif(os.name == "nt", reason="Windows symlink privileges vary by runner")
def test_symlink_database_path_is_rejected_before_key_lookup(tmp_path):
    record = FakeRecord(str(uuid.uuid4()), 1, "initializing")
    target = tmp_path / "target.db"
    target.write_bytes(b"untouched")
    (tmp_path / "replica.db").symlink_to(target)
    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaIntegrityError, match="regular file"):
        bootstrapper.open_or_initialize()

    assert keys.get_count == 0
    assert keys.create_count == 0
    assert target.read_bytes() == b"untouched"


@pytest.mark.skipif(os.name != "posix", reason="POSIX hard-link metadata")
def test_hard_link_database_path_is_rejected_before_key_lookup(tmp_path):
    record = FakeRecord(str(uuid.uuid4()), 1, "initializing")
    database = tmp_path / "replica.db"
    database.write_bytes(b"existing")
    os.link(database, tmp_path / "replica-alias.db")
    bootstrapper, _, keys, _ = _build_bootstrapper(tmp_path, record=record)

    with pytest.raises(ReplicaIntegrityError, match="link count"):
        bootstrapper.open_or_initialize()

    assert keys.get_count == 0
    assert keys.create_count == 0


def test_failed_ready_transition_leaves_resumable_initializing_installation(tmp_path):
    events = []
    records = FakeRecordStore(events=events)
    records.fail_mark_ready_once = True
    keys = FakeKeyStore()
    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record_store=records,
        key_store=keys,
        events=events,
    )

    with pytest.raises(RuntimeError, match="simulated record update interruption"):
        bootstrapper.open_or_initialize()

    assert records.record.state == "initializing"
    assert (tmp_path / "replica.db").exists()
    assert keys.create_count == 1

    resumed = bootstrapper.open_or_initialize()
    try:
        assert records.record.state == "ready"
        assert resumed.installation_id == records.record.installation_id
        assert keys.create_count == 1
    finally:
        resumed.close()

def test_bootstrap_resumes_database_file_created_before_identity_commit(tmp_path):
    installation_id = str(uuid.uuid4())
    key = b"I" * 32
    record = FakeRecord(installation_id, 1, "initializing")
    database_path = tmp_path / "replica.db"

    assert prepare_initialization_marker(
        database_path,
        key=key,
        installation_id=installation_id,
        key_version=1,
    ) is True
    database_path.touch(mode=0o600)

    bootstrapper, records, keys, _ = _build_bootstrapper(
        tmp_path,
        record=record,
        keys={(installation_id, 1): key},
    )

    store = bootstrapper.open_or_initialize()
    try:
        assert store.encrypted is True
        assert store.installation_id == installation_id
        assert records.record.state == "ready"
        assert keys.create_count == 0
        assert not database_path.with_name(database_path.name + ".initializing").exists()
    finally:
        store.close()

