"""Process-level regression tests for replica synchronisation locks."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time


COMPANY = "11111111-1111-4111-8111-111111111111"


def _wait_for_file(path: Path, process: subprocess.Popen, *, timeout: float = 8.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return
        if process.poll() is not None:
            stdout, stderr = process.communicate()
            raise AssertionError(
                f"Lock-holder process exited early ({process.returncode}). "
                f"stdout={stdout!r}, stderr={stderr!r}"
            )
        time.sleep(0.01)
    raise AssertionError(f"Timed out waiting for child-process marker: {path.name}")


def test_sync_file_lock_is_released_when_lock_owner_process_terminates(tmp_path):
    database = tmp_path / "replica.sqlite"
    first_locked = tmp_path / "first-locked"
    second_attempting = tmp_path / "second-attempting"
    second_locked = tmp_path / "second-locked"

    common = """
from pathlib import Path
from types import SimpleNamespace
import sys
from camp_replica.sync_client import GMReplicaSyncClient

database = sys.argv[1]
client = GMReplicaSyncClient(
    store=SimpleNamespace(database_path=database),
    transport=object(),
    company_id=%r,
)
""" % COMPANY

    first_code = common + """
import time
marker = Path(sys.argv[2])
with client._exclusive_sync_lock():
    marker.write_text("locked", encoding="utf-8")
    while True:
        time.sleep(1)
"""
    second_code = common + """
attempting = Path(sys.argv[2])
acquired = Path(sys.argv[3])
attempting.write_text("attempting", encoding="utf-8")
with client._exclusive_sync_lock():
    acquired.write_text("locked", encoding="utf-8")
"""

    environment = os.environ.copy()
    first = subprocess.Popen(
        [sys.executable, "-c", first_code, str(database), str(first_locked)],
        cwd=Path.cwd(),
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    second = None
    try:
        _wait_for_file(first_locked, first)
        second = subprocess.Popen(
            [
                sys.executable,
                "-c",
                second_code,
                str(database),
                str(second_attempting),
                str(second_locked),
            ],
            cwd=Path.cwd(),
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        _wait_for_file(second_attempting, second)
        time.sleep(0.15)
        assert not second_locked.exists(), (
            "A second process entered the sync critical section while the "
            "first process still held the file lock."
        )
        assert second.poll() is None

        first.terminate()
        first.wait(timeout=5)
        _wait_for_file(second_locked, second)
        second.wait(timeout=5)
        assert second.returncode == 0
    finally:
        for process in (first, second):
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=5)
        for process in (first, second):
            if process is not None:
                process.communicate(timeout=5)
