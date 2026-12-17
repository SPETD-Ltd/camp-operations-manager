import sqlite3

import pytest

from camp_replica import ReplicaStore

SCHEMAS = {"employee": {1}}


def test_store_open_fails_closed_on_corrupted_database_page(tmp_path):
    database_path = tmp_path / "corrupted-replica.sqlite"
    connection = sqlite3.connect(database_path, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(
        connection, supported_schemas=SCHEMAS
    )
    store.close()

    original = database_path.read_bytes()
    assert original[:16] == bytes.fromhex("53514c69746520666f726d6174203300")

    # Page one's b-tree header starts immediately after the 100-byte database
    # header. An invalid page type makes the schema page structurally corrupt.
    corrupted = bytearray(original)
    corrupted[100] = 0x7F
    database_path.write_bytes(corrupted)
    damaged_bytes = database_path.read_bytes()

    # SQLite versions may report this corruption either as a diagnostic row
    # or by raising DatabaseError while running integrity_check.
    integrity_connection = sqlite3.connect(database_path, isolation_level=None)
    try:
        try:
            integrity = integrity_connection.execute(
                "PRAGMA integrity_check"
            ).fetchall()
        except sqlite3.DatabaseError:
            integrity_detected = True
        else:
            integrity_detected = bool(integrity) and integrity != [("ok",)]
        assert integrity_detected
    finally:
        integrity_connection.close()

    damaged_connection = sqlite3.connect(database_path, isolation_level=None)
    try:
        with pytest.raises(sqlite3.DatabaseError):
            ReplicaStore.from_connection_for_tests(
                damaged_connection, supported_schemas=SCHEMAS
            )
    finally:
        damaged_connection.close()

    # Opening a damaged store must not silently replace or rewrite its bytes.
    assert database_path.read_bytes() == damaged_bytes
