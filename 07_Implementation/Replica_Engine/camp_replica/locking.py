"""Per-installation process locks for local GM replica lifecycle operations.

Lock files contain no secret material. They are intentionally retained after
release: unlinking a lock file can let two processes lock different inodes.
The operating system releases flock locks automatically if a process exits or
crashes.
"""
from __future__ import annotations

import errno
import math
import os
import stat
import time
from pathlib import Path
from uuid import UUID


class ReplicaLockError(RuntimeError):
    """Base class for replica process-lock failures."""


class ReplicaLockUnavailable(ReplicaLockError):
    """The lock directory or lock file cannot be used safely."""


class ReplicaLockTimeout(ReplicaLockError):
    """Another process held the installation lock beyond the timeout."""


def _canonical_installation_id(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Installation ID must be a canonical UUID.")
    try:
        parsed = str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Installation ID must be a canonical UUID.") from exc
    if parsed != value:
        raise ValueError("Installation ID must be a canonical UUID.")
    return parsed


def _duration(value: float | None, *, name: str, allow_none: bool = False) -> float | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite non-negative number.")
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name} must be a finite non-negative number.")
    return result


class ReplicaInitializationLock:
    """Exclusive POSIX flock scoped to one replica installation.

    The directory is created with mode 0700 and tightened to that mode if it
    already exists. The lock file is opened with O_NOFOLLOW where available,
    checked to be a regular file owned by the current user, and restricted to
    mode 0600. It is never unlinked after release.
    """

    def __init__(
        self,
        directory: str | os.PathLike[str],
        installation_id: str,
        *,
        timeout: float | None = 30.0,
        poll_interval: float = 0.05,
    ) -> None:
        self.installation_id = _canonical_installation_id(installation_id)
        raw_directory = os.fspath(directory)
        if not isinstance(raw_directory, str) or not raw_directory:
            raise ValueError("Lock directory must not be empty.")
        self.directory = Path(raw_directory)
        self.timeout = _duration(timeout, name="timeout", allow_none=True)
        self.poll_interval = _duration(poll_interval, name="poll_interval")
        if self.poll_interval == 0:
            raise ValueError("poll_interval must be greater than zero.")
        self.path = self.directory / f"replica-{self.installation_id}.lock"
        self._fd: int | None = None

    @property
    def locked(self) -> bool:
        return self._fd is not None

    def _prepare_directory(self) -> None:
        try:
            self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            directory_stat = self.directory.stat(follow_symlinks=False)
            if not stat.S_ISDIR(directory_stat.st_mode):
                raise ReplicaLockUnavailable(
                    "The replica lock location is not a directory."
                )
            if directory_stat.st_uid != os.getuid():
                raise ReplicaLockUnavailable(
                    "The replica lock directory is not owned by the current user."
                )
            if stat.S_IMODE(directory_stat.st_mode) & 0o077:
                os.chmod(self.directory, 0o700)
        except ReplicaLockUnavailable:
            raise
        except OSError as exc:
            raise ReplicaLockUnavailable(
                "The replica lock directory could not be prepared securely."
            ) from exc

    def acquire(self) -> "ReplicaInitializationLock":
        if self._fd is not None:
            raise ReplicaLockError("This lock object is already acquired.")

        try:
            import fcntl
        except ImportError as exc:
            raise ReplicaLockUnavailable(
                "Replica process locking requires POSIX flock support."
            ) from exc

        self._prepare_directory()
        flags = os.O_CREAT | os.O_RDWR
        flags |= getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)

        try:
            fd = os.open(self.path, flags, 0o600)
        except OSError as exc:
            raise ReplicaLockUnavailable(
                "The replica lock file could not be opened safely."
            ) from exc

        try:
            file_stat = os.fstat(fd)
            if not stat.S_ISREG(file_stat.st_mode):
                raise ReplicaLockUnavailable(
                    "The replica lock path is not a regular file."
                )
            if file_stat.st_uid != os.getuid() or file_stat.st_nlink != 1:
                raise ReplicaLockUnavailable(
                    "The replica lock file ownership or link count is unsafe."
                )
            if stat.S_IMODE(file_stat.st_mode) & 0o077:
                try:
                    os.fchmod(fd, 0o600)
                except OSError as exc:
                    raise ReplicaLockUnavailable(
                        "The replica lock file permissions could not be secured."
                    ) from exc

            deadline = (
                None if self.timeout is None else time.monotonic() + self.timeout
            )
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self._fd = fd
                    return self
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EAGAIN):
                        raise ReplicaLockUnavailable(
                            "The replica installation lock could not be acquired."
                        ) from exc

                    if deadline is not None:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise ReplicaLockTimeout(
                                "Another process is using this replica installation."
                            )
                        time.sleep(min(self.poll_interval, remaining))
                    else:
                        time.sleep(self.poll_interval)
        except Exception:
            os.close(fd)
            raise

    def release(self) -> None:
        fd = self._fd
        if fd is None:
            return
        self._fd = None
        try:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def __enter__(self) -> "ReplicaInitializationLock":
        return self.acquire()

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.release()
