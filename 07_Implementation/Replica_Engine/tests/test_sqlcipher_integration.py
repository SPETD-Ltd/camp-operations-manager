import os
import stat

from sqlcipher3 import dbapi2 as sqlcipher

import pytest

from camp_replica import EncryptionUnavailable, ReplicaIntegrityError, ReplicaStore
import camp_replica.store as store_module
import camp_replica.initialization_marker as marker_module
from camp_replica.initialization_marker import prepare_initialization_marker


SCHEMAS = {"employee": {1}}
INSTALLATION_ID = "00000000-0000-4000-8000-000000000123"
OTHER_INSTALLATION_ID = "00000000-0000-4000-8000-000000000456"


def test_encrypted_open_rejects_invalid_key_before_creating_database(tmp_path):
    path = tmp_path / "replica.db"

    with pytest.raises(EncryptionUnavailable, match="32 random bytes"):
        ReplicaStore.open_encrypted(
            path,
            key=b"too-short",
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert not path.exists()


def test_encrypted_open_rejects_invalid_installation_id_before_creating_database(tmp_path):
    path = tmp_path / "replica.db"

    with pytest.raises(ReplicaIntegrityError, match="installation UUID"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(range(32)),
            installation_id="not-a-uuid",
            supported_schemas=SCHEMAS,
        )

    assert not path.exists()


def test_encrypted_database_persists_as_ciphertext_and_rejects_wrong_key(tmp_path):
    path = tmp_path / "replica.db"
    key = bytes(range(32))
    wrong_key = bytes(reversed(range(32)))
    marker = "SPETD-LOCAL-REPLICA-ENCRYPTION-PROBE"

    store = ReplicaStore.open_encrypted(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )
    try:
        assert store.installation_id == INSTALLATION_ID
        assert store.key_version == 1
        if os.name == "posix":
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
            assert stat.S_IMODE(tmp_path.stat().st_mode) == 0o700

        cipher_version = store._db.execute("PRAGMA cipher_version").fetchone()
        assert cipher_version and cipher_version[0]
        journal_mode = store._db.execute("PRAGMA journal_mode").fetchone()
        assert journal_mode and journal_mode[0].lower() == "wal"

        identity = store._db.execute(
            "SELECT installation_id, key_version FROM replica_installation WHERE singleton = 1"
        ).fetchone()
        assert identity == (INSTALLATION_ID, 1)

        store._db.execute("CREATE TABLE encryption_probe (secret TEXT NOT NULL)")
        store._db.execute(
            "INSERT INTO encryption_probe (secret) VALUES (?)",
            (marker,),
        )

        wal_path = path.with_name(path.name + "-wal")
        assert wal_path.exists()
        wal_bytes = wal_path.read_bytes()
        assert wal_bytes
        assert marker.encode("utf-8") not in wal_bytes
    finally:
        store.close()

    encrypted_bytes = path.read_bytes()
    assert not encrypted_bytes.startswith(b"SQLite format 3\x00")
    assert marker.encode("utf-8") not in encrypted_bytes

    if os.name == "posix":
        os.chmod(path, 0o644)
    reopened = ReplicaStore.open_encrypted(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )
    try:
        assert reopened.encrypted is True
        assert reopened.installation_id == INSTALLATION_ID
        if os.name == "posix":
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert reopened._db.execute(
            "SELECT secret FROM encryption_probe"
        ).fetchone()[0] == marker
    finally:
        reopened.close()

    with pytest.raises(ReplicaIntegrityError, match="identity or key version"):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=OTHER_INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    with pytest.raises(ReplicaIntegrityError, match="identity or key version"):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=INSTALLATION_ID,
            key_version=2,
            supported_schemas=SCHEMAS,
        )

    with pytest.raises(sqlcipher.DatabaseError):
        ReplicaStore.open_encrypted(
            path,
            key=wrong_key,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )


def test_existing_encrypted_database_without_identity_fails_closed(tmp_path):
    path = tmp_path / "legacy.db"
    key = bytes(range(32))
    connection = sqlcipher.connect(str(path), isolation_level=None)
    try:
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        connection.execute("CREATE TABLE legacy_data (value TEXT NOT NULL)")
        connection.execute("INSERT INTO legacy_data VALUES ('existing data')")
    finally:
        connection.close()

    with pytest.raises(ReplicaIntegrityError, match="no installation identity metadata"):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )


def test_preexisting_empty_encrypted_database_without_identity_fails_closed(tmp_path):
    path = tmp_path / "empty-existing.db"
    key = bytes(range(32))
    connection = sqlcipher.connect(str(path), isolation_level=None)
    try:
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        connection.execute("CREATE TABLE temporary_probe (value TEXT NOT NULL)")
        connection.execute("DROP TABLE temporary_probe")
    finally:
        connection.close()

    assert path.exists()
    with pytest.raises(ReplicaIntegrityError, match="no installation identity metadata"):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert not path.with_name(path.name + ".initializing").exists()
    verification = sqlcipher.connect(str(path), isolation_level=None)
    try:
        verification.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        assert verification.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall() == []
    finally:
        verification.close()


def test_empty_identity_table_only_can_resume_interrupted_first_run(tmp_path):
    path = tmp_path / "interrupted-first-run.db"
    key = bytes(range(32))
    connection = sqlcipher.connect(str(path), isolation_level=None)
    try:
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        connection.execute(
            "CREATE TABLE replica_installation ("
            "singleton INTEGER PRIMARY KEY CHECK (singleton = 1), "
            "installation_id TEXT NOT NULL, "
            "key_version INTEGER NOT NULL CHECK (key_version > 0))"
        )
    finally:
        connection.close()

    store = ReplicaStore.open_encrypted(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )
    try:
        assert store.installation_id == INSTALLATION_ID
        assert store._db.execute(
            "SELECT singleton, installation_id, key_version FROM replica_installation"
        ).fetchall() == [(1, INSTALLATION_ID, 1)]
    finally:
        store.close()


@pytest.mark.parametrize("insert_data", [False, True])
def test_empty_identity_table_does_not_authorize_binding_other_existing_tables(
    tmp_path, insert_data
):
    path = tmp_path / "unidentified.db"
    key = bytes(range(32))
    connection = sqlcipher.connect(str(path), isolation_level=None)
    try:
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        connection.execute(
            "CREATE TABLE replica_installation ("
            "singleton INTEGER PRIMARY KEY CHECK (singleton = 1), "
            "installation_id TEXT NOT NULL, "
            "key_version INTEGER NOT NULL CHECK (key_version > 0))"
        )
        connection.execute(
            "CREATE TABLE unrecognized_metadata (value TEXT NOT NULL)"
        )
        if insert_data:
            connection.execute(
                "INSERT INTO unrecognized_metadata VALUES ('existing data')"
            )
    finally:
        connection.close()

    with pytest.raises(
        ReplicaIntegrityError,
        match="contains tables but no installation identity record",
    ):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    # The failed open must not silently attach a new installation identity.
    verification = sqlcipher.connect(str(path), isolation_level=None)
    try:
        verification.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        assert verification.execute(
            "SELECT singleton, installation_id, key_version FROM replica_installation"
        ).fetchall() == []
    finally:
        verification.close()


@pytest.mark.skipif(os.name != "posix", reason="POSIX private directory permissions")
def test_encrypted_database_rejects_group_or_world_accessible_parent(tmp_path):
    public_directory = tmp_path / "public"
    public_directory.mkdir(mode=0o755)
    os.chmod(public_directory, 0o755)

    with pytest.raises(EncryptionUnavailable, match="private"):
        ReplicaStore.open_encrypted(
            public_directory / "replica.db",
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert not (public_directory / "replica.db").exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX hard-link metadata")
def test_encrypted_database_rejects_hard_linked_database_file(tmp_path):
    path = tmp_path / "replica.db"
    path.write_bytes(b"")
    os.chmod(path, 0o600)
    os.link(path, tmp_path / "replica-alias.db")

    with pytest.raises(EncryptionUnavailable, match="link count"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )


@pytest.mark.skipif(os.name == "nt", reason="Windows symlink privileges vary by runner")
def test_encrypted_database_path_rejects_symlinks(tmp_path):
    target = tmp_path / "target.db"
    target.write_bytes(b"untouched target")
    path = tmp_path / "replica.db"
    path.symlink_to(target)

    with pytest.raises(EncryptionUnavailable, match="securely"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert target.read_bytes() == b"untouched target"

@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO support")
def test_encrypted_database_path_rejects_fifo_without_blocking(tmp_path):
    path = tmp_path / "replica.db"
    os.mkfifo(path, 0o600)

    with pytest.raises(EncryptionUnavailable, match="not a regular file"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )


@pytest.mark.skipif(os.name != "posix", reason="POSIX file identity checks")
def test_encrypted_open_rejects_database_path_replacement_before_sqlcipher_use(
    tmp_path, monkeypatch
):
    path = tmp_path / "replica.db"
    validated_path = tmp_path / "validated-inode.db"
    real_connect = sqlcipher.connect
    replacement = b"replacement database path"

    def replace_path_then_connect(database_path, *args, **kwargs):
        path.rename(validated_path)
        path.write_bytes(replacement)
        os.chmod(path, 0o600)
        return real_connect(database_path, *args, **kwargs)

    monkeypatch.setattr(sqlcipher, "connect", replace_path_then_connect)

    with pytest.raises(EncryptionUnavailable, match="changed during secure open"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert path.read_bytes() == replacement

def test_initialization_marker_uses_hkdf_derived_authentication_key():
    key = bytes(range(32))
    derived = marker_module._marker_authentication_key(key)

    # RFC 5869 HKDF-SHA256 with this protocol's fixed salt and info values.
    assert derived.hex() == (
        "637c1c64e7a9414c7862ebf540deea0eedebc4ec7406e1c7c7f47b09002dd710"
    )
    assert derived != key
    assert len(derived) == 32


def test_authenticated_marker_resumes_crash_after_database_file_creation(tmp_path):
    path = tmp_path / "interrupted-first-run.db"
    key = bytes(range(32))
    assert prepare_initialization_marker(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        key_version=1,
    ) is True
    path.touch(mode=0o600)

    store = ReplicaStore.open_encrypted(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )
    try:
        assert store._db.execute(
            "SELECT singleton, installation_id, key_version FROM replica_installation"
        ).fetchall() == [(1, INSTALLATION_ID, 1)]
        assert not path.with_name(path.name + ".initializing").exists()
    finally:
        store.close()


def test_authenticated_marker_cannot_be_reused_with_another_key(tmp_path):
    path = tmp_path / "interrupted-first-run.db"
    key = bytes(range(32))
    assert prepare_initialization_marker(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        key_version=1,
    ) is True
    path.touch(mode=0o600)

    with pytest.raises(ReplicaIntegrityError, match="marker could not be authenticated safely"):
        ReplicaStore.open_encrypted(
            path,
            key=bytes(reversed(range(32))),
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )
    assert path.with_name(path.name + ".initializing").exists()

def test_authenticated_marker_is_bound_to_installation_uuid(tmp_path):
    path = tmp_path / "interrupted-first-run.db"
    key = bytes(range(32))
    prepare_initialization_marker(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        key_version=1,
    )
    path.touch(mode=0o600)

    with pytest.raises(ReplicaIntegrityError, match="marker could not be authenticated safely"):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=OTHER_INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

def test_marker_cleanup_failure_is_typed_and_next_open_can_resume(tmp_path, monkeypatch):
    path = tmp_path / "replica.db"
    key = bytes(range(32))

    def fail_marker_removal(database_path):
        raise OSError("simulated directory fsync failure")

    monkeypatch.setattr(store_module, "remove_initialization_marker", fail_marker_removal)
    with pytest.raises(
        ReplicaIntegrityError,
        match="marker could not be removed durably",
    ):
        ReplicaStore.open_encrypted(
            path,
            key=key,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )

    assert path.exists()
    assert path.with_name(path.name + ".initializing").exists()

    monkeypatch.undo()
    store = ReplicaStore.open_encrypted(
        path,
        key=key,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )
    try:
        assert store.installation_id == INSTALLATION_ID
        assert not path.with_name(path.name + ".initializing").exists()
    finally:
        store.close()

def test_partial_marker_write_never_publishes_incomplete_authority_file(
    tmp_path, monkeypatch
):
    path = tmp_path / "replica.db"

    def fail_write(fd, payload):
        raise OSError("simulated marker write interruption")

    monkeypatch.setattr(marker_module.os, "write", fail_write)
    with pytest.raises(OSError, match="simulated marker write interruption"):
        prepare_initialization_marker(
            path,
            key=bytes(range(32)),
            installation_id=INSTALLATION_ID,
            key_version=1,
        )

    marker = path.with_name(path.name + ".initializing")
    assert not marker.exists()
    assert not list(tmp_path.glob(marker.name + ".*.tmp"))

    monkeypatch.undo()
    assert prepare_initialization_marker(
        path,
        key=bytes(range(32)),
        installation_id=INSTALLATION_ID,
        key_version=1,
    ) is True
    assert marker.is_file()

