import multiprocessing
import os
import stat
import uuid

import pytest

from camp_replica.locking import (
    ReplicaBootstrapLock,
    ReplicaInitializationLock,
    ReplicaLockError,
    ReplicaLockTimeout,
    ReplicaLockUnavailable,
)


def _hold_lock_in_child(directory, installation_id, ready, release):
    with ReplicaInitializationLock(
        directory, installation_id, timeout=5.0, poll_interval=0.01
    ):
        ready.set()
        release.wait(15.0)


def test_lock_creates_private_directory_and_empty_lock_file(tmp_path):
    installation_id = str(uuid.uuid4())
    lock_directory = tmp_path / "private" / "replica-locks"

    with ReplicaInitializationLock(lock_directory, installation_id) as lock:
        assert lock.locked is True
        assert lock.path.exists()
        assert lock.path.stat().st_size == 0
        assert stat.S_IMODE(lock_directory.stat().st_mode) == 0o700
        assert stat.S_IMODE(lock.path.stat().st_mode) == 0o600

    assert lock.locked is False
    assert lock.path.exists()


def test_existing_directory_permissions_are_tightened(tmp_path):
    installation_id = str(uuid.uuid4())
    lock_directory = tmp_path / "replica-locks"
    lock_directory.mkdir(mode=0o755)
    os.chmod(lock_directory, 0o755)

    with ReplicaInitializationLock(lock_directory, installation_id):
        assert stat.S_IMODE(lock_directory.stat().st_mode) == 0o700


def test_lock_is_scoped_to_one_installation(tmp_path):
    first = ReplicaInitializationLock(tmp_path / "locks", str(uuid.uuid4()))
    second = ReplicaInitializationLock(tmp_path / "locks", str(uuid.uuid4()))

    with first:
        with second:
            assert first.locked is True
            assert second.locked is True
            assert first.path != second.path


def test_bootstrap_lock_serializes_installation_record_creation(tmp_path):
    directory = tmp_path / "locks"
    bootstrap = ReplicaBootstrapLock(directory, timeout=1.0)
    contender = ReplicaBootstrapLock(directory, timeout=0.05, poll_interval=0.01)

    with bootstrap:
        assert bootstrap.path.name == "replica-bootstrap.lock"
        assert bootstrap.locked is True
        with pytest.raises(ReplicaLockTimeout):
            contender.acquire()

        # The bootstrap lock and UUID-scoped lock are separate. A caller can
        # hold both in the documented order while creating the install record.
        with ReplicaInitializationLock(directory, str(uuid.uuid4())) as install_lock:
            assert install_lock.locked is True


def test_second_process_times_out_and_lock_is_released_after_process_exit(tmp_path):
    installation_id = str(uuid.uuid4())
    context = multiprocessing.get_context("spawn")
    ready = context.Event()
    release = context.Event()
    child = context.Process(
        target=_hold_lock_in_child,
        args=(str(tmp_path / "locks"), installation_id, ready, release),
    )
    child.start()
    try:
        assert ready.wait(10.0), "child process did not acquire the replica lock"
        contender = ReplicaInitializationLock(
            tmp_path / "locks",
            installation_id,
            timeout=0.15,
            poll_interval=0.01,
        )
        with pytest.raises(ReplicaLockTimeout):
            contender.acquire()
    finally:
        if child.is_alive():
            child.terminate()
        child.join(10.0)

    assert child.exitcode is not None
    with ReplicaInitializationLock(
        tmp_path / "locks", installation_id, timeout=1.0
    ) as recovered:
        assert recovered.locked is True


def test_symlink_lock_file_is_rejected(tmp_path):
    installation_id = str(uuid.uuid4())
    lock_directory = tmp_path / "locks"
    lock_directory.mkdir()
    target = tmp_path / "target"
    target.write_text("not a lock file")
    lock_path = lock_directory / f"replica-{installation_id}.lock"
    lock_path.symlink_to(target)

    with pytest.raises(ReplicaLockUnavailable):
        ReplicaInitializationLock(lock_directory, installation_id).acquire()


@pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO support")
def test_fifo_lock_path_is_rejected_without_blocking(tmp_path):
    installation_id = str(uuid.uuid4())
    lock_directory = tmp_path / "locks"
    lock_directory.mkdir()
    lock_path = lock_directory / f"replica-{installation_id}.lock"
    os.mkfifo(lock_path, 0o600)

    with pytest.raises(ReplicaLockUnavailable, match="not a regular file"):
        ReplicaInitializationLock(lock_directory, installation_id).acquire()


def test_reacquiring_same_lock_object_is_rejected(tmp_path):
    installation_id = str(uuid.uuid4())
    lock = ReplicaInitializationLock(tmp_path / "locks", installation_id)

    with lock:
        with pytest.raises(ReplicaLockError, match="already acquired"):
            lock.acquire()


@pytest.mark.parametrize("installation_id", ["not-a-uuid", str(uuid.uuid4()).upper()])
def test_noncanonical_installation_id_is_rejected(tmp_path, installation_id):
    with pytest.raises(ValueError, match="canonical UUID"):
        ReplicaInitializationLock(tmp_path / "locks", installation_id)


@pytest.mark.parametrize("timeout", [-1, float("inf"), float("nan"), True, "1"])
def test_invalid_timeout_is_rejected(tmp_path, timeout):
    with pytest.raises(ValueError, match="timeout"):
        ReplicaInitializationLock(
            tmp_path / "locks", str(uuid.uuid4()), timeout=timeout
        )


def test_empty_lock_directory_is_rejected():
    with pytest.raises(ValueError, match="must not be empty"):
        ReplicaInitializationLock("", str(uuid.uuid4()))


def test_relative_lock_directory_is_rejected():
    with pytest.raises(ValueError, match="absolute path"):
        ReplicaInitializationLock("relative/locks", str(uuid.uuid4()))
