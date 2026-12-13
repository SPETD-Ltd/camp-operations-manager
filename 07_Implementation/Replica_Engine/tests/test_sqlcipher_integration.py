from sqlcipher3 import dbapi2 as sqlcipher

import pytest

from camp_replica import EncryptionUnavailable, ReplicaStore


SCHEMAS = {"employee": {1}}


def test_encrypted_open_rejects_invalid_key_before_creating_database(tmp_path):
    path = tmp_path / "replica.db"

    with pytest.raises(EncryptionUnavailable, match="32 random bytes"):
        ReplicaStore.open_encrypted(
            path,
            key=b"too-short",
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
        supported_schemas=SCHEMAS,
    )
    try:
        cipher_version = store._db.execute("PRAGMA cipher_version").fetchone()
        assert cipher_version and cipher_version[0]
        journal_mode = store._db.execute("PRAGMA journal_mode").fetchone()
        assert journal_mode and journal_mode[0].lower() == "wal"

        store._db.execute("CREATE TABLE encryption_probe (secret TEXT NOT NULL)")
        store._db.execute(
            "INSERT INTO encryption_probe (secret) VALUES (?)",
            (marker,),
        )

        # WAL mode creates a sidecar while the connection is open. It must
        # carry ciphertext too, not a plaintext copy of recent writes.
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

    reopened = ReplicaStore.open_encrypted(
        path,
        key=key,
        supported_schemas=SCHEMAS,
    )
    try:
        assert reopened.encrypted is True
        assert reopened._db.execute(
            "SELECT secret FROM encryption_probe"
        ).fetchone()[0] == marker
    finally:
        reopened.close()

    with pytest.raises(sqlcipher.DatabaseError):
        ReplicaStore.open_encrypted(
            path,
            key=wrong_key,
            supported_schemas=SCHEMAS,
        )
