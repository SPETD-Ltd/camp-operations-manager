"""SQLCipher encrypted replica backup integration tests."""

import os
import sqlite3
import stat
import uuid
from pathlib import Path

import pytest

from camp_replica import (
    EncryptionUnavailable,
    ReplicaBackupError,
    ReplicaStore,
    create_encrypted_backup,
)


SCHEMAS = {"employee": {1}}
BACKUP_KEY = bytes(range(32))
PLAINTEXT_MARKER = "BACKUP-MUST-REMAIN-ENCRYPTED-8c6d2f"


def _read_catalog(path):
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(path), isolation_level=None)
    try:
        connection.execute(f'PRAGMA key = "x\'{BACKUP_KEY.hex()}\'"')
        return connection.execute(
            """
            SELECT format_version, backup_id, created_at_utc, local_schema_version,
                   company_id, device_id, active_snapshot_id
            FROM replica_backup_catalog WHERE singleton = 1
            """
        ).fetchone()
    finally:
        connection.close()


def _encrypted_store(path):
    return ReplicaStore.open_encrypted(
        path,
        key=BACKUP_KEY,
        supported_schemas=SCHEMAS,
    )


def test_encrypted_backup_is_consistent_private_and_reopenable(tmp_path):
    database = tmp_path / "replica.db"
    backup = tmp_path / "backups" / "replica-20261217.db"
    backup.parent.mkdir()
    entity_id = str(uuid.uuid4())
    payload = (
        '{"id":"' + entity_id + '","private_marker":"' + PLAINTEXT_MARKER + '"}'
    )
    store = _encrypted_store(database)
    try:
        store._db.execute(
            """
            INSERT INTO replica_entities (
                entity_type, entity_id, schema_version, entity_revision,
                payload_json, is_tombstone
            ) VALUES (?, ?, ?, ?, ?, 0)
            """,
            ("employee", entity_id, 1, 1, payload),
        )

        # The production store uses WAL mode. Keep committed content in the
        # WAL and prove the online backup captures it without a checkpoint.
        wal_path = Path(f"{database}-wal")
        assert wal_path.is_file()
        assert wal_path.stat().st_size > 32

        result = create_encrypted_backup(store, backup, key=BACKUP_KEY)

        assert result == backup
        assert stat.S_IMODE(backup.stat().st_mode) == 0o600
        backup_bytes = backup.read_bytes()
        assert not backup_bytes.startswith(b"SQLite format 3\x00")
        assert PLAINTEXT_MARKER.encode("ascii") not in backup_bytes
        catalog = _read_catalog(backup)
        assert catalog[0] == 1
        assert str(uuid.UUID(catalog[1])) == catalog[1]
        assert catalog[2].endswith("+00:00")
        assert catalog[3] == 2
        assert catalog[4:7] == (None, None, None)
        assert list(backup.parent.iterdir()) == [backup]

        # Backup metadata belongs only to the copied image. The live replica
        # remains open, unchanged, and free of backup-catalog state.
        assert store._db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'replica_backup_catalog'"
        ).fetchone() is None
        assert store._db.execute(
            "SELECT payload_json FROM replica_entities WHERE entity_type = ? AND entity_id = ?",
            ("employee", entity_id),
        ).fetchone() == (payload,)

        with pytest.raises(
            EncryptionUnavailable,
            match="Could not unlock the encrypted replica database",
        ):
            ReplicaStore.open_encrypted(
                backup,
                key=bytes(reversed(range(32))),
                supported_schemas=SCHEMAS,
            )

        restored = ReplicaStore.open_encrypted(
            backup,
            key=BACKUP_KEY,
            supported_schemas=SCHEMAS,
        )
        try:
            row = restored._db.execute(
                """
                SELECT schema_version, entity_revision, payload_json, is_tombstone
                FROM replica_entities
                WHERE entity_type = ? AND entity_id = ?
                """,
                ("employee", entity_id),
            ).fetchone()
            assert row == (1, 1, payload, 0)
        finally:
            restored.close()
    finally:
        store.close()


def test_plaintext_test_store_cannot_be_backed_up_as_encrypted(tmp_path):
    connection = sqlite3.connect(":memory:")
    store = ReplicaStore.from_connection_for_tests(
        connection,
        supported_schemas=SCHEMAS,
    )
    destination = tmp_path / "backup.db"
    try:
        with pytest.raises(ReplicaBackupError, match="open encrypted replica"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        assert not destination.exists()
    finally:
        store.close()


def test_backup_refuses_existing_destination_without_modifying_it(tmp_path):
    database = tmp_path / "replica.db"
    destination = tmp_path / "existing-backup.db"
    destination.write_bytes(b"preserve this file")
    store = _encrypted_store(database)
    try:
        with pytest.raises(ReplicaBackupError, match="already exists"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        assert destination.read_bytes() == b"preserve this file"
    finally:
        store.close()


def test_backup_refuses_symlink_destination_without_touching_target(tmp_path):
    database = tmp_path / "replica.db"
    target = tmp_path / "important-existing-file.db"
    destination = tmp_path / "backup-link.db"
    target.write_bytes(b"preserve the symlink target")
    destination.symlink_to(target)
    store = _encrypted_store(database)
    try:
        with pytest.raises(ReplicaBackupError, match="already exists"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        assert destination.is_symlink()
        assert target.read_bytes() == b"preserve the symlink target"
        assert list(tmp_path.glob(".*.backup-tmp")) == []
    finally:
        store.close()


def test_backup_publication_does_not_overwrite_concurrent_destination(tmp_path, monkeypatch):
    database = tmp_path / "replica.db"
    destination = tmp_path / "backup.db"
    store = _encrypted_store(database)
    original_link = os.link

    def create_competing_destination(source, target, *, follow_symlinks=True):
        Path(target).write_bytes(b"created by competing publisher")
        return original_link(source, target, follow_symlinks=follow_symlinks)

    monkeypatch.setattr("camp_replica.backup.os.link", create_competing_destination)
    try:
        with pytest.raises(ReplicaBackupError, match="already exists"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        assert destination.read_bytes() == b"created by competing publisher"
        assert list(tmp_path.glob(".*.backup-tmp")) == []
    finally:
        store.close()


def test_backup_refuses_live_database_path(tmp_path):
    database = tmp_path / "replica.db"
    store = _encrypted_store(database)
    try:
        with pytest.raises(ReplicaBackupError, match="live replica"):
            create_encrypted_backup(store, database, key=BACKUP_KEY)
    finally:
        store.close()


def test_backup_removes_published_file_when_directory_fsync_fails(tmp_path, monkeypatch):
    database = tmp_path / "replica.db"
    destination = tmp_path / "backup.db"
    store = _encrypted_store(database)
    original_fsync = os.fsync
    calls = 0

    def fail_directory_fsync(descriptor):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    monkeypatch.setattr("camp_replica.backup.os.fsync", fail_directory_fsync)
    try:
        with pytest.raises(ReplicaBackupError, match="Could not create and verify"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        # The failed publication sync is followed by a rollback directory sync.
        assert calls == 3
        assert not destination.exists()
        assert list(tmp_path.glob(".*.backup-tmp")) == []
    finally:
        store.close()



def test_backup_preserves_cleanup_when_rollback_directory_fsync_also_fails(
    tmp_path, monkeypatch
):
    database = tmp_path / "replica.db"
    destination = tmp_path / "backup.db"
    store = _encrypted_store(database)
    original_fsync = os.fsync
    calls = 0

    def fail_publication_and_rollback_directory_fsync(descriptor):
        nonlocal calls
        calls += 1
        if calls in {2, 3}:
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    monkeypatch.setattr(
        "camp_replica.backup.os.fsync",
        fail_publication_and_rollback_directory_fsync,
    )
    try:
        with pytest.raises(ReplicaBackupError, match="Could not create and verify"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        # A failed best-effort rollback sync must not mask the publication error.
        assert calls == 3
        assert not destination.exists()
        assert list(tmp_path.glob(".*.backup-tmp")) == []
    finally:
        store.close()

def test_backup_of_closed_store_fails_without_publishing_artifact(tmp_path):
    database = tmp_path / "replica.db"
    destination = tmp_path / "backup.db"
    store = _encrypted_store(database)
    store.close()

    with pytest.raises(ReplicaBackupError, match="Could not create and verify"):
        create_encrypted_backup(store, destination, key=BACKUP_KEY)

    assert not destination.exists()
    assert list(tmp_path.glob(".*.backup-tmp")) == []


def test_backup_rejects_foreign_key_violations_without_publishing_artifact(tmp_path):
    database = tmp_path / "replica.db"
    destination = tmp_path / "backup.db"
    store = _encrypted_store(database)
    try:
        store._db.execute("PRAGMA foreign_keys = OFF")
        store._db.execute(
            """
            INSERT INTO snapshot_staging_pages (
                snapshot_id, page_offset, item_count, page_sha256
            ) VALUES (?, 0, 1, ?)
            """,
            ("00000000-0000-4000-8000-000000000001", "a" * 64),
        )

        with pytest.raises(ReplicaBackupError, match="foreign-key violations"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)

        assert not destination.exists()
        assert list(tmp_path.glob(".*.backup-tmp")) == []
        assert store._db.execute(
            "SELECT count(*) FROM snapshot_staging_pages"
        ).fetchone() == (1,)
    finally:
        store.close()


def test_backup_preserves_publication_error_when_rollback_unlink_fails(
    tmp_path, monkeypatch
):
    database = tmp_path / "replica.db"
    destination = tmp_path / "unlink-failed-backup.db"
    store = _encrypted_store(database)
    original_fsync = os.fsync
    original_unlink = Path.unlink

    def fail_publication_fsync(descriptor):
        # The temporary backup is a regular file; the publication directory is not.
        if stat.S_ISDIR(os.fstat(descriptor).st_mode):
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    def fail_published_unlink(path, *args, **kwargs):
        if path == destination:
            raise OSError("simulated rollback unlink failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr("camp_replica.backup.os.fsync", fail_publication_fsync)
    monkeypatch.setattr(Path, "unlink", fail_published_unlink)
    try:
        with pytest.raises(ReplicaBackupError, match="Could not create and verify"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        assert destination.is_file()
        assert list(tmp_path.glob(".*.backup-tmp")) == []
    finally:
        store.close()


def test_backup_preserves_publication_error_when_temporary_unlink_fails(
    tmp_path, monkeypatch
):
    database = tmp_path / "replica.db"
    destination = tmp_path / "temp-cleanup-failed-backup.db"
    store = _encrypted_store(database)
    original_unlink = Path.unlink

    def fail_publication(source, target, *, follow_symlinks=True):
        raise OSError("simulated backup publication failure")

    def fail_temporary_unlink(path, *args, **kwargs):
        if path.name.endswith(".backup-tmp"):
            raise OSError("simulated temporary backup unlink failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr("camp_replica.backup.os.link", fail_publication)
    monkeypatch.setattr(Path, "unlink", fail_temporary_unlink)
    try:
        with pytest.raises(ReplicaBackupError, match="Could not create and verify"):
            create_encrypted_backup(store, destination, key=BACKUP_KEY)
        leftovers = list(tmp_path.glob(".*.backup-tmp"))
        assert len(leftovers) == 1
        assert stat.S_IMODE(leftovers[0].stat().st_mode) == 0o600
        assert not destination.exists()
    finally:
        store.close()
