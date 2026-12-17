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
    assert original[:16] == b"SQLite format 3\\x00"
    # Page one's b-tree header starts immediately after the 100-byte database
    # header. An invalid page type makes the schema page structurally corrupt.
    corrupted = bytearray(original)
    corrupted[100] = 0x7F
    database_path.write_bytes(corrupted)
    damaged_bytes = database_path.read_bytes()

    damaged_connection = sqlite3.connect(database_path, isolation_level=None)
    integrity = damaged_connection.execute("PRAGMA integrity_check").fetchall()
    assert integrity
    assert any("malformed" in str(row[0]).casefold() for row in integrity)

    with pytest.raises(sqlite3.DatabaseError):
        ReplicaStore.from_connection_for_tests(
            damaged_connection, supported_schemas=SCHEMAS
        )

    damaged_connection.close()
    # Opening a damaged store must not silently replace or rewrite its bytes.
    assert database_path.read_bytes() == damaged_bytes
