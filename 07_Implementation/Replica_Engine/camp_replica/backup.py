"""Verified SQLCipher backups for an already-open local GM replica.

The database backup is encrypted with the existing installation key. This
module deliberately does not export or escrow that key. Recovery-key custody
and restore remain separate, explicitly approved release gates.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

try:
    from .locking import ReplicaInitializationLock as _ReplicaInitializationLock
except ImportError:
    # The lock implementation is supplied by the companion lifecycle PR.
    # Until that branch is integrated, validate its concrete lock-file
    # capability and the kernel-held flock below.
    _ReplicaInitializationLock = None

from .store import EncryptionUnavailable, ReplicaIntegrityError, ReplicaStore


class ReplicaBackupError(RuntimeError):
    """A replica backup could not be created and verified safely."""


class InstallationLockLike(Protocol):
    locked: bool
    directory: str | os.PathLike[str]
    installation_id: str
    path: str | os.PathLike[str]
    _fd: int | None


@dataclass(frozen=True, slots=True)
class ReplicaBackupManifest:
    format_version: int
    backup_filename: str
    installation_id: str
    key_version: int
    created_at: str
    database_size: int
    database_sha256: str
    last_applied_company_revision: int | None
    last_acknowledged_company_revision: int | None
    replica_state: str | None

    def as_dict(self) -> dict[str, object]:
        return {
            "format_version": self.format_version,
            "backup_filename": self.backup_filename,
            "installation_id": self.installation_id,
            "key_version": self.key_version,
            "created_at": self.created_at,
            "database_size": self.database_size,
            "database_sha256": self.database_sha256,
            "last_applied_company_revision": self.last_applied_company_revision,
            "last_acknowledged_company_revision": self.last_acknowledged_company_revision,
            "replica_state": self.replica_state,
        }

    def to_json_bytes(self) -> bytes:
        return (
            json.dumps(
                self.as_dict(),
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")


def _prepare_destination(directory: Path, source_directory: Path) -> None:
    try:
        # Never create a missing destination: it may be an unmounted external
        # drive's mount point, in which case writing there would land on the
        # host's internal filesystem instead.
        directory_stat = directory.stat(follow_symlinks=False)
        if not stat.S_ISDIR(directory_stat.st_mode):
            raise ReplicaBackupError("The backup destination is not a real directory.")
        if directory.resolve(strict=True).is_relative_to(source_directory.resolve(strict=True)):
            raise ReplicaBackupError(
                "The backup destination must be outside the live replica application-data directory."
            )
        if os.name == "posix":
            if directory_stat.st_uid != os.getuid():
                raise ReplicaBackupError(
                    "The backup destination is not owned by the current user."
                )
            if stat.S_IMODE(directory_stat.st_mode) & 0o077:
                os.chmod(directory, 0o700)
            checked = directory.stat(follow_symlinks=False)
            if stat.S_IMODE(checked.st_mode) != 0o700:
                raise ReplicaBackupError(
                    "The backup destination could not be restricted to mode 0700."
                )
        elif os.name == "nt":
            if directory.is_symlink():
                raise ReplicaBackupError("The backup destination must not be a symbolic link.")
        else:
            raise ReplicaBackupError("This platform has no supported backup-path adapter.")
    except ReplicaBackupError:
        raise
    except FileNotFoundError as exc:
        raise ReplicaBackupError(
            "The backup destination must already exist; mount the external backup storage first."
        ) from exc
    except OSError as exc:
        raise ReplicaBackupError(
            "The backup destination could not be prepared securely."
        ) from exc


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _fsync_file(path: Path) -> None:
    # Windows requires a writable descriptor for os.fsync/_commit; O_RDWR
    # is also safe for this private backup file on POSIX.
    flags = os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        file_stat = os.fstat(fd)
        if not stat.S_ISREG(file_stat.st_mode):
            raise ReplicaBackupError("The completed backup is not a regular file.")
        if os.name == "posix":
            if file_stat.st_uid != os.getuid() or file_stat.st_nlink != 1:
                raise ReplicaBackupError("The completed backup file ownership or link count is unsafe.")
            if stat.S_IMODE(file_stat.st_mode) & 0o077:
                os.fchmod(fd, 0o600)
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_manifest(path: Path, payload: bytes) -> None:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd: int | None = None
    try:
        fd = os.open(path, flags, 0o600)
        view = memoryview(payload)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError("Short write while persisting backup manifest.")
            view = view[written:]
        os.fsync(fd)
    except OSError as exc:
        raise ReplicaBackupError("The backup manifest could not be written safely.") from exc
    finally:
        if fd is not None:
            os.close(fd)


def create_encrypted_backup(
    store: ReplicaStore,
    *,
    key: bytes,
    destination_directory: str | os.PathLike[str],
    installation_lock: InstallationLockLike,
) -> ReplicaBackupManifest:
    """Create and verify one consistent encrypted backup.

    The caller must hold the installation lock for the entire operation. The
    destination must be a separate backup location, not the live app-data
    directory. The key remains in memory and is never written to the manifest.
    """
    if not isinstance(store, ReplicaStore) or not store.encrypted:
        raise ReplicaBackupError("Only an encrypted production replica can be backed up.")
    if not isinstance(key, bytes) or len(key) != 32:
        raise EncryptionUnavailable("The backup key must be exactly 32 bytes.")
    source_path = store._database_path
    if source_path is None:
        raise ReplicaBackupError("The encrypted replica's source path is unavailable.")
    source_directory = source_path.parent
    try:
        source_directory_stat = source_directory.stat(follow_symlinks=False)
    except OSError as exc:
        raise ReplicaBackupError("The live replica directory could not be inspected safely.") from exc
    if not stat.S_ISDIR(source_directory_stat.st_mode):
        raise ReplicaBackupError("The live replica path is not a real directory.")
    if os.name == "posix" and (
        source_directory_stat.st_uid != os.getuid()
        or stat.S_IMODE(source_directory_stat.st_mode) & 0o077
    ):
        raise ReplicaBackupError("The live replica directory is no longer private.")
    if os.name == "nt" and source_directory.is_symlink():
        raise ReplicaBackupError("The live replica directory must not be a symbolic link.")
    if (
        (_ReplicaInitializationLock is not None
         and not isinstance(installation_lock, _ReplicaInitializationLock))
        or not bool(getattr(installation_lock, "locked", False))
        or os.path.abspath(getattr(installation_lock, "directory", "")) != os.path.abspath(source_directory)
        or getattr(installation_lock, "installation_id", None) != store.installation_id
    ):
        raise ReplicaBackupError(
            "The matching installation lock must be held for the complete backup operation."
        )
    try:
        lock_fd = getattr(installation_lock, "_fd", None)
        lock_path = Path(os.fspath(getattr(installation_lock, "path", "")))
        expected_lock_path = source_directory / f"replica-{store.installation_id}.lock"
        if (
            type(lock_fd) is not int
            or not lock_path.is_absolute()
            or os.path.abspath(lock_path) != os.path.abspath(expected_lock_path)
        ):
            raise ReplicaBackupError(
                "The matching installation lock must be held for the complete backup operation."
            )
        lock_fd_stat = os.fstat(lock_fd)
        lock_path_stat = os.stat(lock_path, follow_symlinks=False)
        if (
            not stat.S_ISREG(lock_fd_stat.st_mode)
            or not stat.S_ISREG(lock_path_stat.st_mode)
            or lock_fd_stat.st_uid != os.getuid()
            or lock_fd_stat.st_nlink != 1
            or stat.S_IMODE(lock_fd_stat.st_mode) & 0o077
            or (lock_fd_stat.st_dev, lock_fd_stat.st_ino)
            != (lock_path_stat.st_dev, lock_path_stat.st_ino)
        ):
            raise ReplicaBackupError(
                "The matching installation lock must be held for the complete backup operation."
            )
        if os.name != "posix":
            raise ReplicaBackupError(
                "Backup creation requires the supported POSIX installation lock."
            )
        import fcntl

        probe_flags = os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
        probe_flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        probe_fd = os.open(lock_path, probe_flags)
        try:
            try:
                fcntl.flock(probe_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK):
                    raise
            else:
                fcntl.flock(probe_fd, fcntl.LOCK_UN)
                raise ReplicaBackupError(
                    "The matching installation lock must be held for the complete backup operation."
                )
        finally:
            os.close(probe_fd)
    except ReplicaBackupError:
        raise
    except OSError as exc:
        raise ReplicaBackupError(
            "The matching installation lock could not be verified safely."
        ) from exc

    destination = Path(os.fspath(destination_directory))
    if not destination.is_absolute():
        raise ValueError("Backup destination directory must be an absolute path.")
    _prepare_destination(destination, source_directory)

    backup_id = uuid.uuid4().hex
    backup_name = f"replica-{backup_id}.sqlcipher"
    manifest_name = f"replica-{backup_id}.manifest.json"
    temporary_database = destination / f".{backup_id}.database.tmp"
    temporary_manifest = destination / f".{backup_id}.manifest.tmp"
    final_database = destination / backup_name
    final_manifest = destination / manifest_name

    connection: Any | None = None
    committed_database = False
    try:
        # Reserve the temporary path with exclusive creation before SQLCipher
        # opens it. The directory is private and the name is unpredictable.
        reserve_flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
        reserve_flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        reserve_fd = os.open(temporary_database, reserve_flags, 0o600)
        os.close(reserve_fd)

        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError as exc:
            raise EncryptionUnavailable("SQLCipher is required to create encrypted backups.") from exc

        # The caller-supplied key must first be proven against the source
        # file. SQLCipher's backup API encrypts the destination using the
        # destination connection's key, so it would otherwise happily create
        # a valid backup under an unrelated key.
        source_fd: int | None = None
        source_check: Any | None = None
        try:
            source_flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
            source_flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            source_fd = os.open(source_path, source_flags)
            source_stat = os.fstat(source_fd)
            if not stat.S_ISREG(source_stat.st_mode):
                raise ReplicaBackupError("The source replica path is not a regular file.")
            if os.name == "posix":
                if source_stat.st_uid != os.getuid() or source_stat.st_nlink != 1:
                    raise ReplicaBackupError("The source replica path ownership or link count is unsafe.")
                if stat.S_IMODE(source_stat.st_mode) & 0o077:
                    raise ReplicaBackupError("The source replica database file is no longer private.")
            expected_file_identity = store._database_file_identity
            if expected_file_identity is None or (
                source_stat.st_dev, source_stat.st_ino
            ) != expected_file_identity:
                raise ReplicaBackupError("The source replica database path changed after it was opened.")

            source_check = sqlcipher.connect(str(source_path), isolation_level=None)
            # Keep the validated descriptor open across SQLCipher's path open
            # and reject a path substitution before issuing SQL statements.
            current_path_stat = os.stat(source_path, follow_symlinks=False)
            if (
                not stat.S_ISREG(current_path_stat.st_mode)
                or (current_path_stat.st_dev, current_path_stat.st_ino)
                != (source_stat.st_dev, source_stat.st_ino)
            ):
                raise ReplicaBackupError("The source replica path changed during backup authentication.")

            source_check.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            source_cipher = source_check.execute("PRAGMA cipher_version").fetchone()
            if not source_cipher or not source_cipher[0]:
                raise EncryptionUnavailable("The source database does not expose SQLCipher encryption.")
            source_identity = source_check.execute(
                "SELECT singleton, installation_id, key_version FROM replica_installation"
            ).fetchall()
            if source_identity != [(1, store.installation_id, store.key_version)]:
                raise ReplicaIntegrityError("The supplied key does not unlock the expected source installation.")
            if source_check.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ReplicaIntegrityError("The source replica failed its integrity check before backup.")
        except Exception as exc:
            if isinstance(exc, (EncryptionUnavailable, ReplicaIntegrityError, ReplicaBackupError)):
                raise
            raise ReplicaBackupError(
                "The supplied key could not authenticate the source encrypted replica."
            ) from exc
        finally:
            if source_check is not None:
                source_check.close()
            if source_fd is not None:
                os.close(source_fd)

        connection = sqlcipher.connect(str(temporary_database), isolation_level=None)
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        cipher_version = connection.execute("PRAGMA cipher_version").fetchone()
        if not cipher_version or not cipher_version[0]:
            raise EncryptionUnavailable("The backup connection does not expose SQLCipher encryption.")

        # SQLite's online backup API reads a transactionally consistent view,
        # including committed WAL content. A raw file copy is never used.
        store._db.backup(connection)
        # Publish a self-contained single-file artifact, not a second WAL
        # database that would require companion -wal/-shm files.
        backup_journal_mode = connection.execute("PRAGMA journal_mode = DELETE").fetchone()
        if not backup_journal_mode or str(backup_journal_mode[0]).casefold() != "delete":
            raise ReplicaBackupError("The encrypted backup could not be finalized as a standalone database.")
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise ReplicaIntegrityError("The encrypted backup failed its database integrity check.")
        identity = connection.execute(
            "SELECT singleton, installation_id, key_version FROM replica_installation"
        ).fetchall()
        if identity != [(1, store.installation_id, store.key_version)]:
            raise ReplicaIntegrityError("The encrypted backup installation identity does not match.")

        source_metadata = store.metadata()
        backup_metadata = connection.execute(
            "SELECT company_id, device_id, active_snapshot_id, manifest_sha256, "
            "last_applied_company_revision, last_acknowledged_company_revision, state "
            "FROM replica_metadata WHERE singleton = 1"
        ).fetchone()
        if source_metadata is None:
            if backup_metadata is not None:
                raise ReplicaIntegrityError("Backup metadata unexpectedly differs from the source.")
        elif backup_metadata != tuple(source_metadata.values()):
            # metadata() returns a stable insertion-ordered dict from the same
            # SELECT column order above.
            raise ReplicaIntegrityError("Backup cursors or snapshot metadata do not match the source.")
        connection.close()
        connection = None

        _fsync_file(temporary_database)
        os.replace(temporary_database, final_database)
        committed_database = True
        _fsync_file(final_database)

        # Reopen the persisted artifact, not merely the still-open destination
        # connection, and verify encryption, integrity and installation identity.
        verification = sqlcipher.connect(str(final_database), isolation_level=None)
        try:
            verification.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            verify_cipher = verification.execute("PRAGMA cipher_version").fetchone()
            if not verify_cipher or not verify_cipher[0]:
                raise EncryptionUnavailable("The persisted backup does not expose SQLCipher encryption.")
            if verification.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ReplicaIntegrityError("The persisted encrypted backup failed integrity verification.")
            verify_identity = verification.execute(
                "SELECT singleton, installation_id, key_version FROM replica_installation"
            ).fetchall()
            if verify_identity != [(1, store.installation_id, store.key_version)]:
                raise ReplicaIntegrityError("The persisted backup identity does not match the source.")
            verify_metadata = verification.execute(
                "SELECT company_id, device_id, active_snapshot_id, manifest_sha256, "
                "last_applied_company_revision, last_acknowledged_company_revision, state "
                "FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            if source_metadata is None:
                if verify_metadata is not None:
                    raise ReplicaIntegrityError("Persisted backup metadata unexpectedly differs from the source.")
            elif verify_metadata != tuple(source_metadata.values()):
                raise ReplicaIntegrityError("Persisted backup cursors or snapshot metadata do not match the source.")
        finally:
            verification.close()

        size = final_database.stat().st_size
        digest = _sha256_file(final_database)
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        manifest = ReplicaBackupManifest(
            format_version=1,
            backup_filename=backup_name,
            installation_id=store.installation_id,
            key_version=store.key_version,
            created_at=created_at,
            database_size=size,
            database_sha256=digest,
            last_applied_company_revision=(
                source_metadata["last_applied_company_revision"] if source_metadata else None
            ),
            last_acknowledged_company_revision=(
                source_metadata["last_acknowledged_company_revision"] if source_metadata else None
            ),
            replica_state=source_metadata["state"] if source_metadata else None,
        )

        _write_manifest(temporary_manifest, manifest.to_json_bytes())
        os.replace(temporary_manifest, final_manifest)

        if os.name == "posix":
            directory_flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
            directory_flags |= getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
            directory_fd = os.open(destination, directory_flags)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        return manifest
    except Exception:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
        if committed_database:
            for completed in (final_database, final_manifest):
                try:
                    completed.unlink()
                except OSError:
                    pass
        raise
    finally:
        for temporary in (temporary_database, temporary_manifest):
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                pass
