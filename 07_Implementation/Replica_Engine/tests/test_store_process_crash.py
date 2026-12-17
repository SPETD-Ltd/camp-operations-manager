"""Process-crash recovery tests for local replica transactions."""

from __future__ import annotations

import sqlite3
from pathlib import Path
import subprocess
import sys
import time

from camp_replica import ReplicaStore


SCHEMAS = {"employee": {1}}


def _wait_for_file(path: Path, process: subprocess.Popen, *, timeout: float = 8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return
        if process.poll() is not None:
            stdout, stderr = process.communicate()
            raise AssertionError(
                f"Transaction-holder process exited early ({process.returncode}). "
                f"stdout={stdout!r}, stderr={stderr!r}"
            )
        time.sleep(0.01)
    raise AssertionError(f"Timed out waiting for transaction marker: {path.name}")


def test_process_termination_rolls_back_uncommitted_replica_transaction(tmp_path):
    database = tmp_path / "replica-crash.sqlite"
    transaction_open = tmp_path / "transaction-open"

    connection = sqlite3.connect(database, isolation_level=None)
    store = ReplicaStore.from_connection_for_tests(
        connection,
        supported_schemas=SCHEMAS,
    )
    connection.execute(
        "CREATE TABLE crash_probe (value TEXT PRIMARY KEY)"
    )
    store.close()

    child_code = """
from pathlib import Path
import sqlite3
import sys
import time
from camp_replica import ReplicaStore

database = sys.argv[1]
marker = Path(sys.argv[2])
connection = sqlite3.connect(database, isolation_level=None)
store = ReplicaStore.from_connection_for_tests(
    connection,
    supported_schemas={"employee": {1}},
)
with store._transaction() as db:
    db.execute("INSERT INTO crash_probe (value) VALUES (?)", ("uncommitted",))
    marker.write_text("open", encoding="utf-8")
    while True:
        time.sleep(1)
"""

    process = subprocess.Popen(
        [sys.executable, "-c", child_code, str(database), str(transaction_open)],
        cwd=Path.cwd(),
        env=__import__("os").environ.copy(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _wait_for_file(transaction_open, process)
        process.terminate()
        process.wait(timeout=5)
        assert process.returncode != 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        process.communicate(timeout=5)

    recovered_connection = sqlite3.connect(database, isolation_level=None)
    recovered = ReplicaStore.from_connection_for_tests(
        recovered_connection,
        supported_schemas=SCHEMAS,
    )
    try:
        assert recovered_connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert recovered_connection.execute(
            "SELECT value FROM crash_probe"
        ).fetchall() == []

        with recovered._transaction() as db:
            db.execute(
                "INSERT INTO crash_probe (value) VALUES (?)",
                ("after-recovery",),
            )

        assert recovered_connection.execute(
            "SELECT value FROM crash_probe"
        ).fetchall() == [("after-recovery",)]
    finally:
        recovered.close()
