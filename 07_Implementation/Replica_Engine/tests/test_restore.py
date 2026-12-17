"""SQLCipher encrypted backup staging-restore integration tests."""

import hashlib
import json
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
    restore_encrypted_backup_to_staging,
)


SCHEMAS = {"employee": {1}}
BACKUP_KEY = bytes(range(32))
PAYLOAD_MARKER = "RESTORE-STAGING-PAYLOAD-4f8c2a"


def _store(path):
    return ReplicaStore.open_encrypted(
        path, key=BACKUP_KEY, supported_schemas=SCHEMAS
    )


def _source_backup(tmp_path):
    database = tmp_path / "source.db"
    backup = tmp_path / "source-backup.db"
    entity_id = str(uuid.uuid4())
    store = _store(database)
    try:
        payload = '{"id":"' + entity_id + '","marker":"' + PAYLOAD_MARKER + '"}'
        store._db.execute(
            """
            INSERT INTO replica_entities (
                entity_type, entity_id, schema_version, entity_revision,
                payload_json, is_tombstone
            ) VALUES (?, ?, ?, ?, ?, 0)
            """,
            ("employee", entity_id, 1, 7, payload),
        )
        company_id = str(uuid.uuid4())
        device_id = str(uuid.uuid4())
        snapshot_id = str(uuid.uuid4())
        item = {
            "ordinal": 0,
            "entity_type": "employee",
            "schema_version": 1,
            "entity_revision": 7,
            "entity_id": entity_id,
            "payload": json.loads(payload),
        }
        item_json = json.dumps(
            item, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        digest = hashlib.sha256(
            json.dumps([item], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        store._db.execute(
            """
            INSERT INTO snapshot_staging (
                snapshot_id, company_id, device_id, snapshot_revision,
                item_count, manifest_sha256, page_size, status
            ) VALUES (?, ?, ?, 12, 1, ?, 100, 'installed')
            """,
            (snapshot_id, company_id, device_id, digest),
        )
        store._db.execute(
            """
            INSERT INTO replica_metadata (
                singleton, company_id, device_id, active_snapshot_id,
                manifest_sha256, last_applied_company_revision,
                last_acknowledged_company_revision, state
            ) VALUES (1, ?, ?, ?, ?, 12, 12, 'ready')
            """,
            (company_id, device_id, snapshot_id, digest),
        )
        store._db.execute(
            """
            INSERT INTO snapshot_staging_items (
                snapshot_id, ordinal, entity_type, entity_id, schema_version,
                entity_revision, payload_json, item_json
            ) VALUES (?, 0, 'employee', ?, 1, 7, ?, ?)
            """,
            (snapshot_id, entity_id, json.dumps(item["payload"], sort_keys=True, separators=(",", ":")), item_json),
        )
        store._db.execute(
            """
            INSERT INTO snapshot_staging_pages (
                snapshot_id, page_offset, item_count, page_sha256
            ) VALUES (?, 0, 1, ?)
            """,
            (snapshot_id, hashlib.sha256(
                json.dumps([item], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            ).hexdigest()),
        )
        store._db.execute(
            "UPDATE snapshot_staging SET total_bytes = ? WHERE snapshot_id = ?",
            (len(item_json.encode("utf-8")), snapshot_id),
        )
        metadata = store.metadata()
        create_encrypted_backup(store, backup, key=BACKUP_KEY)
        return backup, entity_id, payload, metadata
    finally:
        store.close()


def test_restore_stages_verified_encrypted_copy_without_touching_source(tmp_path):
    backup, entity_id, payload, metadata = _source_backup(tmp_path)
    destination = tmp_path / "staging" / "recovered.db"
    destination.parent.mkdir()
    original_backup = backup.read_bytes()

    result = restore_encrypted_backup_to_staging(
        backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
    )

    assert result == destination
    assert backup.read_bytes() == original_backup
    assert stat.S_IMODE(destination.stat().st_mode) == 0o600
    assert not destination.read_bytes().startswith(b"SQLite format 3\x00")
    assert PAYLOAD_MARKER.encode("ascii") not in destination.read_bytes()
    assert list(destination.parent.iterdir()) == [destination]

    restored = _store(destination)
    try:
        assert restored.metadata() == metadata
        assert restored.get_entity("employee", entity_id)["payload"] == {
            "id": entity_id, "marker": PAYLOAD_MARKER
        }
    finally:
        restored.close()


def test_restore_removes_published_file_when_directory_fsync_fails(tmp_path, monkeypatch):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "fsync-failed-restore.db"
    original_fsync = os.fsync
    calls = 0

    def fail_directory_fsync(descriptor):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    monkeypatch.setattr("camp_replica.restore.os.fsync", fail_directory_fsync)
    with pytest.raises(ReplicaBackupError, match="Could not verify and stage the encrypted replica backup"):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    # The failed publication sync is followed by a rollback directory sync.
    assert calls == 3
    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []



def test_restore_preserves_cleanup_when_rollback_directory_fsync_also_fails(
    tmp_path, monkeypatch
):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "rollback-fsync-failed-restore.db"
    original_fsync = os.fsync
    calls = 0

    def fail_publication_and_rollback_directory_fsync(descriptor):
        nonlocal calls
        calls += 1
        if calls in {2, 3}:
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    monkeypatch.setattr(
        "camp_replica.restore.os.fsync",
        fail_publication_and_rollback_directory_fsync,
    )
    with pytest.raises(
        ReplicaBackupError,
        match="Could not verify and stage the encrypted replica backup",
    ):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    # A failed best-effort rollback sync must not mask the publication error.
    assert calls == 3
    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []

def test_restore_rejects_ciphertext_corruption_without_publishing_output(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / "corrupted-backup.db"
    damaged = bytearray(backup.read_bytes())
    damaged[100] ^= 0x01
    tampered.write_bytes(damaged)
    destination = tmp_path / "corrupted-restore.db"

    with pytest.raises(EncryptionUnavailable, match="Could not unlock the encrypted backup"):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_rejects_wrong_key_without_publishing_output(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "wrong-key-restore.db"

    with pytest.raises(EncryptionUnavailable, match="Could not unlock the encrypted backup"):
        restore_encrypted_backup_to_staging(
            backup,
            destination,
            key=bytes(reversed(range(32))),
            supported_schemas=SCHEMAS,
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_refuses_existing_destination_without_modifying_it(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "existing.db"
    destination.write_bytes(b"keep this existing file")

    with pytest.raises(ReplicaBackupError, match="already exists"):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert destination.read_bytes() == b"keep this existing file"


def test_restore_refuses_symlink_destination_without_touching_target(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    target = tmp_path / "important-existing-file.db"
    destination = tmp_path / "restore-link.db"
    target.write_bytes(b"preserve the restore symlink target")
    destination.symlink_to(target)

    with pytest.raises(ReplicaBackupError, match="already exists"):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert destination.is_symlink()
    assert target.read_bytes() == b"preserve the restore symlink target"
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_publication_does_not_overwrite_concurrent_destination(tmp_path, monkeypatch):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "raced-restore.db"
    original_link = os.link

    def create_competing_destination(source, target, *, follow_symlinks=True):
        Path(target).write_bytes(b"created by competing publisher")
        return original_link(source, target, follow_symlinks=follow_symlinks)

    monkeypatch.setattr("camp_replica.restore.os.link", create_competing_destination)
    with pytest.raises(ReplicaBackupError, match="already exists"):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert destination.read_bytes() == b"created by competing publisher"
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_refuses_plaintext_database(tmp_path):
    plaintext = tmp_path / "plaintext.db"
    connection = sqlite3.connect(plaintext)
    connection.execute("CREATE TABLE not_encrypted (value TEXT)")
    connection.commit()
    connection.close()
    destination = tmp_path / "restored.db"

    with pytest.raises(EncryptionUnavailable, match="Could not unlock the encrypted backup"):
        restore_encrypted_backup_to_staging(
            plaintext, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()


def test_restore_rejects_inconsistent_backup_cursors(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / "tampered.db"
    # Open with the correct key and deliberately create an invalid cursor state.
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f'PRAGMA key = "x\'{BACKUP_KEY.hex()}\'"')
    connection.execute(
        "UPDATE replica_metadata SET last_acknowledged_company_revision = 13"
    )
    connection.execute(
        "UPDATE replica_backup_catalog SET last_acknowledged_company_revision = 13"
    )
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / "invalid-cursor-restore.db"

    with pytest.raises(ReplicaBackupError, match="inconsistent replica cursors"):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()


def test_restore_rejects_symlinked_backup_source(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    symlink = tmp_path / "backup-link.db"
    symlink.symlink_to(backup)
    destination = tmp_path / "symlink-restore.db"

    with pytest.raises(ReplicaBackupError, match="not a symlink"):
        restore_encrypted_backup_to_staging(
            symlink, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()


@pytest.mark.parametrize(
    ("column", "value", "error_match"),
    [
        ("backup_id", "not-a-canonical-uuid", "catalog identity or timestamp"),
        ("created_at_utc", "2026-12-17T10:00:00+11:00", "catalog format or schema metadata"),
        ("local_schema_version", 3, "catalog format or schema metadata"),
        ("company_id", "99999999-9999-4999-8999-999999999999", "does not match replica metadata"),
    ],
)
def test_restore_rejects_invalid_or_inconsistent_backup_catalog(
    tmp_path, column, value, error_match
):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / f"tampered-catalog-{column}.db"
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f'PRAGMA key = "x\'{BACKUP_KEY.hex()}\'"')
    connection.execute(
        f"UPDATE replica_backup_catalog SET {column} = ? WHERE singleton = 1",
        (value,),
    )
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / f"invalid-catalog-{column}.db"

    with pytest.raises(ReplicaBackupError, match=error_match):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_preserves_publication_error_when_rollback_unlink_fails(
    tmp_path, monkeypatch
):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "unlink-failed-restore.db"
    original_unlink = Path.unlink
    original_fsync = os.fsync

    def fail_publication_fsync(descriptor):
        if stat.S_ISDIR(os.fstat(descriptor).st_mode):
            raise OSError("simulated directory fsync failure")
        return original_fsync(descriptor)

    def fail_published_unlink(path, *args, **kwargs):
        if path == destination:
            raise OSError("simulated rollback unlink failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr("camp_replica.restore.os.fsync", fail_publication_fsync)
    monkeypatch.setattr(Path, "unlink", fail_published_unlink)
    with pytest.raises(
        ReplicaBackupError,
        match="Could not verify and stage the encrypted replica backup",
    ):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )
    assert destination.is_file()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_preserves_publication_error_when_temporary_unlink_fails(
    tmp_path, monkeypatch
):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "temp-cleanup-failed-restore.db"
    original_unlink = Path.unlink

    def fail_publication(source, target, *, follow_symlinks=True):
        raise OSError("simulated restore publication failure")

    def fail_temporary_unlink(path, *args, **kwargs):
        if path.name.endswith(".restore-tmp"):
            raise OSError("simulated temporary restore unlink failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr("camp_replica.restore.os.link", fail_publication)
    monkeypatch.setattr(Path, "unlink", fail_temporary_unlink)
    with pytest.raises(
        ReplicaBackupError,
        match="Could not verify and stage the encrypted replica backup",
    ):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    leftovers = list(tmp_path.glob(".*.restore-tmp"))
    assert len(leftovers) == 1
    assert stat.S_IMODE(leftovers[0].stat().st_mode) == 0o600
    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp-wal")) == []


def test_restore_preserves_primary_error_when_temporary_and_sidecar_cleanup_fail(
    tmp_path, monkeypatch
):
    backup, _, _, _ = _source_backup(tmp_path)
    destination = tmp_path / "sidecar-cleanup-failed-restore.db"
    original_unlink = Path.unlink
    publication_attempted = False

    def fail_publication(source, target, *, follow_symlinks=True):
        nonlocal publication_attempted
        publication_attempted = True
        raise OSError("simulated restore publication failure")

    def fail_temporary_and_sidecar_unlink(path, *args, **kwargs):
        if path.name.endswith(".restore-tmp"):
            raise OSError("simulated temporary restore unlink failure")
        if publication_attempted and path.name.endswith(".restore-tmp-wal"):
            path.write_bytes(b"simulated leftover WAL sidecar")
            raise OSError("simulated WAL sidecar unlink failure")
        return original_unlink(path, *args, **kwargs)

    monkeypatch.setattr("camp_replica.restore.os.link", fail_publication)
    monkeypatch.setattr(Path, "unlink", fail_temporary_and_sidecar_unlink)
    with pytest.raises(
        ReplicaBackupError,
        match="Could not verify and stage the encrypted replica backup",
    ):
        restore_encrypted_backup_to_staging(
            backup, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    leftovers = list(tmp_path.glob(".*.restore-tmp"))
    assert len(leftovers) == 1
    assert stat.S_IMODE(leftovers[0].stat().st_mode) == 0o600
    assert not destination.exists()
    sidecars = list(tmp_path.glob(".*.restore-tmp-wal"))
    assert len(sidecars) == 1
    assert sidecars[0].read_bytes() == b"simulated leftover WAL sidecar"


@pytest.mark.parametrize("snapshot_revision", [0, 11.5])
def test_restore_rejects_invalid_active_snapshot_revision_type_or_range(
    tmp_path, snapshot_revision
):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / f"tampered-snapshot-revision-{snapshot_revision}.db"
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f"PRAGMA key = \"x'{BACKUP_KEY.hex()}'\"")
    connection.execute(
        "UPDATE snapshot_staging SET snapshot_revision = ?",
        (snapshot_revision,),
    )
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / "invalid-snapshot-revision-restore.db"

    with pytest.raises(
        ReplicaBackupError, match="inconsistent active snapshot metadata"
    ):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


def test_restore_rejects_non_integer_backup_catalog_format_version(tmp_path):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / "tampered-catalog-format-version.db"
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f"PRAGMA key = \"x'{BACKUP_KEY.hex()}'\"")
    connection.execute("PRAGMA ignore_check_constraints = ON")
    connection.execute(
        "UPDATE replica_backup_catalog SET format_version = 1.5 WHERE singleton = 1"
    )
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / "invalid-catalog-format-restore.db"

    with pytest.raises(
        ReplicaBackupError, match="catalog format or schema metadata is invalid"
    ):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []



@pytest.mark.parametrize(
    "tamper_sql",
    [
        "UPDATE snapshot_staging_pages SET page_sha256 = ?",
        """
        UPDATE snapshot_staging_items
        SET item_json = replace(
            item_json,
            'RESTORE-STAGING-PAYLOAD-4f8c2a',
            'RESTORE-STAGING-PAYLOAD-4f8c2b'
        )
        """,
    ],
)
def test_restore_rejects_tampered_installed_snapshot_contents(
    tmp_path, tamper_sql
):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / "tampered-installed-snapshot.db"
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f"PRAGMA key = \"x'{BACKUP_KEY.hex()}'\"")
    if "page_sha256" in tamper_sql:
        connection.execute(tamper_sql, ("0" * 64,))
    else:
        connection.execute(tamper_sql)
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / "invalid-installed-snapshot-restore.db"

    with pytest.raises(
        ReplicaBackupError, match="installed snapshot contents failed integrity verification"
    ):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []


@pytest.mark.parametrize(
    "column, replacement",
    [
        ("item_json", '"ordinal":true'),
        ("item_json", '"ordinal":0,"ordinal":0'),
        ("payload_json", '"id":"duplicate","id":'),
        ("item_json", " "),
    ],
)
def test_restore_rejects_noncanonical_installed_snapshot_json(
    tmp_path, column, replacement
):
    backup, _, _, _ = _source_backup(tmp_path)
    tampered = tmp_path / f"noncanonical-snapshot-{column}-{abs(hash(replacement))}.db"
    from sqlcipher3 import dbapi2 as sqlcipher

    connection = sqlcipher.connect(str(backup), isolation_level=None)
    connection.execute(f"PRAGMA key = \"x'{BACKUP_KEY.hex()}'\"")
    if replacement == '"ordinal":true':
        connection.execute(
            "UPDATE snapshot_staging_items SET item_json = replace(item_json, ?, ?)",
            ('"ordinal":0', '"ordinal":true'),
        )
    elif replacement == '"ordinal":0,"ordinal":0':
        connection.execute(
            "UPDATE snapshot_staging_items SET item_json = replace(item_json, ?, ?)",
            ('"ordinal":0', replacement),
        )
    elif column == "payload_json":
        connection.execute(
            "UPDATE snapshot_staging_items SET payload_json = replace(payload_json, ?, ?)",
            ('"id":', replacement),
        )
    else:
        connection.execute(
            "UPDATE snapshot_staging_items SET item_json = replace(item_json, ?, ?)",
            ('"ordinal":0', '"ordinal": 0'),
        )
    connection.close()
    tampered.write_bytes(backup.read_bytes())
    destination = tmp_path / "noncanonical-snapshot-restore.db"

    with pytest.raises(
        ReplicaBackupError,
        match="installed snapshot contents failed integrity verification",
    ):
        restore_encrypted_backup_to_staging(
            tampered, destination, key=BACKUP_KEY, supported_schemas=SCHEMAS
        )

    assert not destination.exists()
    assert list(tmp_path.glob(".*.restore-tmp")) == []
