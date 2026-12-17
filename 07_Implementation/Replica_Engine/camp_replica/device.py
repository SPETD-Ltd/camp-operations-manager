"""Safe device-aware opening of an encrypted local replica.

First-run key creation is permitted only when the database path does not
already exist. Existing databases always require an already-stored key.
"""
from __future__ import annotations

import fcntl
import os
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .key_store import OSKeyStore, OSKeyStoreError
from .store import EncryptionUnavailable, ReplicaStore

_fstat = os.fstat


@contextmanager
def _exclusive_open_lock(path: Path) -> Iterator[None]:
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_NONBLOCK"):
        flags |= os.O_NONBLOCK
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError:
        raise EncryptionUnavailable(
            "Could not securely acquire the replica opening lock."
        ) from None

    locked = False
    try:
        try:
            metadata = _fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise EncryptionUnavailable(
                    "The replica opening lock must be a regular file."
                )
            if metadata.st_nlink != 1:
                raise EncryptionUnavailable(
                    "The replica opening lock must not have hard-linked aliases."
                )
            os.fchmod(descriptor, 0o600)
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            locked = True
        except EncryptionUnavailable:
            raise
        except OSError:
            raise EncryptionUnavailable(
                "Could not securely acquire the replica opening lock."
            ) from None
        yield
    finally:
        # Releasing an opening lock is cleanup. Never let an unlock or
        # close error replace the replica-opening operation's real result.
        if locked:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            except OSError:
                pass
        try:
            os.close(descriptor)
        except OSError:
            pass


def open_device_replica(
    path: str | os.PathLike[str],
    *,
    device_id: str,
    supported_schemas: dict[str, set[int] | frozenset[int]],
    key_store: Any | None = None,
) -> ReplicaStore:
    """Open a device's encrypted replica without silently replacing its key.

    A missing database permits first-run key provisioning. If the database
    already exists, only load_key is used. A missing OS key then fails closed
    and leaves the existing database untouched.

    key_store is injectable for tests; production callers should omit it so
    the approved native operating-system credential store is selected.
    """
    database_path = Path(path)
    try:
        database_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise EncryptionUnavailable(
            "Could not prepare the replica database directory."
        ) from None

    open_lock = database_path.with_name(database_path.name + ".open.lock")
    with _exclusive_open_lock(open_lock):
        try:
            metadata = database_path.lstat()
        except FileNotFoundError:
            database_exists = False
        except OSError:
            raise EncryptionUnavailable(
                "Could not inspect the replica database path safely."
            ) from None
        else:
            if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
                raise EncryptionUnavailable(
                    "The replica database path must be a regular file, not a symlink."
                )
            database_exists = True

        active_key_store = key_store if key_store is not None else OSKeyStore.from_system(
            lock_path=database_path.with_name(database_path.name + ".key.lock")
        )
        try:
            if database_exists:
                key = active_key_store.load_key(device_id)
            else:
                key = active_key_store.load_or_create_key(device_id)
        except OSKeyStoreError:
            raise
        except Exception:
            raise OSKeyStoreError(
                "Could not obtain the replica encryption key securely."
            ) from None

        return ReplicaStore.open_encrypted(
            database_path,
            key=key,
            supported_schemas=supported_schemas,
        )
