"""Real SQLCipher integration checks for encrypted replica files."""

import sqlite3
import uuid

import pytest

from camp_replica import EncryptionUnavailable, ReplicaStore


SCHEMAS = {"employee": {1}}
PLAINTEXT_MARKER = "REPLICA-CIPHERTEXT-INTEGRATION-SECRET-7f1d9c"


def test_sqlcipher_file_is_encrypted_rejects_wrong_key_and_reopens(tmp_path):
    database_path = tmp_path / "replica.db"
    correct_key = bytes(range(32))
    wrong_key = bytes(reversed(range(32)))
    entity_id = str(uuid.uuid4())
    payload = (
        '{"id":"' + entity_id + '","private_marker":"' + PLAINTEXT_MARKER + '"}'
    )

    store = ReplicaStore.open_encrypted(
        database_path,
        key=correct_key,
        supported_schemas=SCHEMAS,
    )
    cipher_version = store._db.execute("PRAGMA cipher_version").fetchone()
    assert cipher_version and cipher_version[0]

    store._db.execute(
        """
        INSERT INTO replica_entities (
            entity_type, entity_id, schema_version, entity_revision,
            payload_json, is_tombstone
        ) VALUES (?, ?, ?, ?, ?, 0)
        """,
        ("employee", entity_id, 1, 1, payload),
    )
    store.close()

    # SQLCipher files must not have SQLite's plaintext header or expose a
    # known plaintext value in the database, WAL, or shared-memory sidecars.
    assert database_path.exists()
    database_bytes = database_path.read_bytes()
    assert not database_bytes.startswith(b"SQLite format 3\x00")

    sidecar_bytes = b"".join(
        path.read_bytes()
        for path in tmp_path.glob("replica.db*")
        if path.is_file()
    )
    assert PLAINTEXT_MARKER.encode("ascii") not in sidecar_bytes

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not unlock the encrypted replica database",
    ):
        ReplicaStore.open_encrypted(
            database_path,
            key=wrong_key,
            supported_schemas=SCHEMAS,
        )

    reopened = ReplicaStore.open_encrypted(
        database_path,
        key=correct_key,
        supported_schemas=SCHEMAS,
    )
    try:
        row = reopened._db.execute(
            """
            SELECT schema_version, entity_revision, payload_json, is_tombstone
            FROM replica_entities
            WHERE entity_type = ? AND entity_id = ?
            """,
            ("employee", entity_id),
        ).fetchone()
        assert row == (1, 1, payload, 0)
    finally:
        reopened.close()


def test_sqlcipher_open_fails_closed_on_ciphertext_corruption(tmp_path):
    database_path = tmp_path / "corrupted-replica.db"
    key = bytes(range(32))

    store = ReplicaStore.open_encrypted(
        database_path,
        key=key,
        supported_schemas=SCHEMAS,
    )
    store._db.execute(
        """
        INSERT INTO replica_entities (
            entity_type, entity_id, schema_version, entity_revision,
            payload_json, is_tombstone
        ) VALUES (?, ?, ?, ?, ?, 0)
        """,
        ("employee", str(uuid.uuid4()), 1, 1, '{"id":"ciphertext-corruption-probe"}'),
    )
    store.close()

    original = database_path.read_bytes()
    assert len(original) > 128
    assert not original.startswith(b"SQLite format 3\x00")

    # SQLCipher reserves the first 16 bytes for the database salt. Damage a
    # ciphertext byte in page one so authentication must fail on the next open.
    corrupted = bytearray(original)
    corrupted[64] ^= 0x01
    database_path.write_bytes(corrupted)
    damaged_bytes = database_path.read_bytes()

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not unlock the encrypted replica database",
    ):
        ReplicaStore.open_encrypted(
            database_path,
            key=key,
            supported_schemas=SCHEMAS,
        )

    assert database_path.read_bytes() == damaged_bytes


def test_sqlcipher_open_rejects_existing_plaintext_database_without_conversion(tmp_path):
    database_path = tmp_path / "legacy-plaintext.db"
    plaintext_marker = "PLAINTEXT-REPLICA-MUST-NEVER-BE-ACCEPTED"
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            "CREATE TABLE legacy_private_data (value TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO legacy_private_data (value) VALUES (?)",
            (plaintext_marker,),
        )
        connection.commit()
    finally:
        connection.close()

    original = database_path.read_bytes()
    assert original.startswith(b"SQLite format 3\\x00")
    assert plaintext_marker.encode("ascii") in original

    with pytest.raises(
        EncryptionUnavailable,
        match="Could not unlock the encrypted replica database",
    ):
        ReplicaStore.open_encrypted(
            database_path,
            key=bytes(range(32)),
            supported_schemas=SCHEMAS,
        )

    # A production open must neither accept nor silently convert an existing
    # plaintext database. Recovery/migration requires a separate explicit flow.
    assert database_path.read_bytes() == original
