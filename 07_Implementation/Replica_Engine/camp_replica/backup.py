"""Verified SQLCipher backups for an already-open local GM replica.

The database backup is encrypted with the existing installation key. This
module deliberately does not export or escrow that key. Recovery-key custody
and restore remain separate, explicitly approved release gates.
"""
from __future__ import annotations

import errno
import hashlib
import hmac
import json
import os
import re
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

from .backup_fs import AnchoredBackupDirectory, BackupFilesystemError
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


@dataclass(frozen=True, slots=True)
class BackupDirectoryInventory:
    """Read-only classification of backup artifacts; never deletes or repairs."""

    manifest_consistent_pairs: tuple[tuple[str, str], ...]
    orphan_databases: tuple[str, ...]
    orphan_manifests: tuple[str, ...]
    temporary_artifacts: tuple[str, ...]
    invalid_pairs: tuple[tuple[str, str, str], ...]
    unexpected_entries: tuple[str, ...]


def inspect_encrypted_backup_directory(
    destination_directory: str | os.PathLike[str],
    *,
    source_directory: str | os.PathLike[str],
) -> BackupDirectoryInventory:
    """Inspect backup artifacts through a directory descriptor.

    This is deliberately read-only. A manifest-consistent pair has matching
    filenames, bounded/private metadata and a database size/digest matching
    the manifest. It is not a substitute for SQLCipher authentication during
    restore, and no orphan or temporary artifact is automatically deleted.
    """
    destination = Path(os.fspath(destination_directory))
    source = Path(os.fspath(source_directory))
    if not destination.is_absolute() or not source.is_absolute():
        raise ValueError("Backup inventory paths must be absolute.")

    database_pattern = re.compile(r"replica-([0-9a-f]{32})\.sqlcipher\Z")
    manifest_pattern = re.compile(
        r"replica-([0-9a-f]{32})\.manifest\.json\Z"
    )
    temporary_pattern = re.compile(
        r"\.([0-9a-f]{32})\.(database|manifest)\.tmp(?:-(wal|shm|journal))?\Z"
    )
    database_sidecar_pattern = re.compile(
        r"replica-[0-9a-f]{32}\.sqlcipher-(?:wal|shm|journal)\Z"
    )

    try:
        with AnchoredBackupDirectory(
            destination, source, restrict_permissions=False
        ) as anchored:
            names = anchored.list_names()
            databases: dict[str, str] = {}
            manifests: dict[str, str] = {}
            temporary: list[str] = []
            temporary_aliases: dict[tuple[str, str], str] = {}
            unexpected: list[str] = []

            for name in names:
                database_match = database_pattern.fullmatch(name)
                manifest_match = manifest_pattern.fullmatch(name)
                temporary_match = temporary_pattern.fullmatch(name)
                if database_match:
                    databases[database_match.group(1)] = name
                elif manifest_match:
                    manifests[manifest_match.group(1)] = name
                elif temporary_match or database_sidecar_pattern.fullmatch(name):
                    temporary.append(name)
                    if temporary_match and temporary_match.group(3) is None:
                        alias_key = (temporary_match.group(1), temporary_match.group(2))
                        if alias_key in temporary_aliases:
                            unexpected.append(name)
                        else:
                            temporary_aliases[alias_key] = name
                else:
                    unexpected.append(name)

            consistent: list[tuple[str, str]] = []
            orphan_databases: list[str] = []
            orphan_manifests: list[str] = []
            invalid: list[tuple[str, str, str]] = []

            required_fields = {
                "format_version",
                "backup_filename",
                "installation_id",
                "key_version",
                "created_at",
                "database_size",
                "database_sha256",
                "last_applied_company_revision",
                "last_acknowledged_company_revision",
                "replica_state",
            }

            for backup_id in sorted(set(databases) | set(manifests)):
                database_name = databases.get(backup_id)
                manifest_name = manifests.get(backup_id)
                if database_name is None:
                    assert manifest_name is not None
                    orphan_manifests.append(manifest_name)
                    continue
                if manifest_name is None:
                    try:
                        anchored.sha256(
                            database_name,
                            link_alias=temporary_aliases.get((backup_id, "database")),
                        )
                    except (BackupFilesystemError, OSError) as exc:
                        invalid.append((database_name, "", str(exc)))
                    else:
                        orphan_databases.append(database_name)
                    continue

                try:
                    size, digest = anchored.sha256(
                        database_name,
                        link_alias=temporary_aliases.get((backup_id, "database")),
                    )
                    payload = anchored.read_bytes(
                        manifest_name,
                        link_alias=temporary_aliases.get((backup_id, "manifest")),
                    )
                    manifest = json.loads(payload.decode("utf-8"))
                    if not isinstance(manifest, dict) or set(manifest) != required_fields:
                        raise ValueError("manifest fields do not match the version-1 contract")
                    if type(manifest["format_version"]) is not int or manifest["format_version"] != 1:
                        raise ValueError("unsupported manifest format version")
                    if manifest["backup_filename"] != database_name:
                        raise ValueError("manifest names a different database artifact")
                    try:
                        installation_id = str(uuid.UUID(manifest["installation_id"]))
                    except (ValueError, TypeError, AttributeError) as exc:
                        raise ValueError("manifest installation ID is invalid") from exc
                    if installation_id != manifest["installation_id"]:
                        raise ValueError("manifest installation ID is not canonical")
                    if type(manifest["key_version"]) is not int or manifest["key_version"] < 1:
                        raise ValueError("manifest key version is invalid")
                    if not isinstance(manifest["created_at"], str) or not manifest["created_at"]:
                        raise ValueError("manifest creation timestamp is invalid")
                    if type(manifest["database_size"]) is not int or manifest["database_size"] != size:
                        raise ValueError("manifest database size does not match")
                    if (
                        not isinstance(manifest["database_sha256"], str)
                        or re.fullmatch(r"[0-9a-f]{64}", manifest["database_sha256"]) is None
                        or manifest["database_sha256"] != digest
                    ):
                        raise ValueError("manifest database digest does not match")
                    for field in (
                        "last_applied_company_revision",
                        "last_acknowledged_company_revision",
                    ):
                        value = manifest[field]
                        if value is not None and (type(value) is not int or value < 0):
                            raise ValueError(f"manifest {field} is invalid")
                    if manifest["replica_state"] is not None and not isinstance(
                        manifest["replica_state"], str
                    ):
                        raise ValueError("manifest replica state is invalid")
                    consistent.append((database_name, manifest_name))
                except (BackupFilesystemError, OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
                    invalid.append((database_name, manifest_name, str(exc)))

            return BackupDirectoryInventory(
                manifest_consistent_pairs=tuple(consistent),
                orphan_databases=tuple(orphan_databases),
                orphan_manifests=tuple(orphan_manifests),
                temporary_artifacts=tuple(sorted(temporary)),
                invalid_pairs=tuple(invalid),
                unexpected_entries=tuple(sorted(unexpected)),
            )
    except BackupFilesystemError as exc:
        raise ReplicaBackupError(str(exc)) from exc
    except OSError as exc:
        raise ReplicaBackupError(
            "The backup directory could not be inspected safely."
        ) from exc


def _verify_source_file_identity(
    path: Path, expected_identity: tuple[int, int], *, during_backup: bool = False
) -> None:
    message = (
        "The source replica database path changed during backup."
        if during_backup
        else "The source replica database path changed after it was opened."
    )
    try:
        current = os.stat(path, follow_symlinks=False)
    except OSError as exc:
        raise ReplicaBackupError(message) from exc
    if (
        not stat.S_ISREG(current.st_mode)
        or (current.st_dev, current.st_ino) != expected_identity
    ):
        raise ReplicaBackupError(message)
    if os.name == "posix" and (
        current.st_uid != os.getuid()
        or current.st_nlink != 1
        or stat.S_IMODE(current.st_mode) & 0o077
    ):
        raise ReplicaBackupError("The source replica database file is no longer private.")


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
    expected_key_check = getattr(store, "_backup_key_check", None)
    supplied_key_check = hashlib.sha256(
        b"camp-replica-backup-key-check-v1\0" + key
    ).digest()
    if (
        not isinstance(expected_key_check, bytes)
        or not hmac.compare_digest(expected_key_check, supplied_key_check)
    ):
        raise ReplicaBackupError(
            "The supplied backup key does not match the key used to open this replica."
        )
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

    backup_id = uuid.uuid4().hex
    backup_name = f"replica-{backup_id}.sqlcipher"
    manifest_name = f"replica-{backup_id}.manifest.json"
    temporary_database_name = f".{backup_id}.database.tmp"
    temporary_manifest_name = f".{backup_id}.manifest.tmp"

    connection: Any | None = None
    anchored: AnchoredBackupDirectory | None = None
    temporary_database_created = False
    temporary_manifest_created = False
    try:
        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError as exc:
            raise EncryptionUnavailable("SQLCipher is required to create encrypted backups.") from exc

        # The directory descriptor is the capability for every artifact
        # operation. The SQLCipher adapter addresses children through that
        # descriptor, never through the caller's mutable destination pathname.
        anchored = AnchoredBackupDirectory(destination, source_directory)
        reserve_flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
        reserve_flags |= getattr(os, "O_CLOEXEC", 0)
        reserve_fd = anchored.open_file(
            temporary_database_name, reserve_flags, 0o600
        )
        os.close(reserve_fd)
        temporary_database_created = True

        # The live ReplicaStore connection is the authenticated source.
        # The path identity check detects persistent source-path replacement;
        # the online backup itself reads from the already-open SQLCipher handle.
        expected_file_identity = store._database_file_identity
        if expected_file_identity is None:
            raise ReplicaBackupError("The source replica file identity is unavailable.")
        _verify_source_file_identity(source_path, expected_file_identity)

        connection = sqlcipher.connect(
            anchored.sqlcipher_path(temporary_database_name),
            isolation_level=None,
        )
        connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        cipher_version = connection.execute("PRAGMA cipher_version").fetchone()
        if not cipher_version or not cipher_version[0]:
            raise EncryptionUnavailable(
                "The backup connection does not expose SQLCipher encryption."
            )

        # SQLite's online backup API includes committed WAL content.
        # A raw file copy is never used.
        store._db.backup(connection)
        _verify_source_file_identity(
            source_path, expected_file_identity, during_backup=True
        )

        backup_journal_mode = connection.execute(
            "PRAGMA journal_mode = DELETE"
        ).fetchone()
        if (
            not backup_journal_mode
            or str(backup_journal_mode[0]).casefold() != "delete"
        ):
            raise ReplicaBackupError(
                "The encrypted backup could not be finalized as a standalone database."
            )
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise ReplicaIntegrityError(
                "The encrypted backup failed its database integrity check."
            )
        identity = connection.execute(
            "SELECT singleton, installation_id, key_version FROM replica_installation"
        ).fetchall()
        if identity != [(1, store.installation_id, store.key_version)]:
            raise ReplicaIntegrityError(
                "The encrypted backup installation identity does not match."
            )

        source_metadata = store.metadata()
        backup_metadata = connection.execute(
            "SELECT company_id, device_id, active_snapshot_id, manifest_sha256, "
            "last_applied_company_revision, last_acknowledged_company_revision, state "
            "FROM replica_metadata WHERE singleton = 1"
        ).fetchone()
        if source_metadata is None:
            if backup_metadata is not None:
                raise ReplicaIntegrityError(
                    "Backup metadata unexpectedly differs from the source."
                )
        elif backup_metadata != tuple(source_metadata.values()):
            raise ReplicaIntegrityError(
                "Backup cursors or snapshot metadata do not match the source."
            )

        connection.close()
        connection = None

        # Persist the database before exposing its final name. Publication
        # uses link+unlink so an existing final name is never overwritten.
        anchored.fsync_file(temporary_database_name)
        anchored.verify_path_identity()
        anchored.publish_no_replace(temporary_database_name, backup_name)
        temporary_database_created = False
        anchored.fsync_directory()

        # Reopen the persisted artifact through the same anchored directory
        # capability, not through a mutable absolute pathname.
        verification = sqlcipher.connect(
            anchored.sqlcipher_path(backup_name),
            isolation_level=None,
        )
        try:
            verification.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            verify_cipher = verification.execute(
                "PRAGMA cipher_version"
            ).fetchone()
            if not verify_cipher or not verify_cipher[0]:
                raise EncryptionUnavailable(
                    "The persisted backup does not expose SQLCipher encryption."
                )
            if verification.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ReplicaIntegrityError(
                    "The persisted encrypted backup failed integrity verification."
                )
            verify_identity = verification.execute(
                "SELECT singleton, installation_id, key_version FROM replica_installation"
            ).fetchall()
            if verify_identity != [(1, store.installation_id, store.key_version)]:
                raise ReplicaIntegrityError(
                    "The persisted backup identity does not match the source."
                )
            verify_metadata = verification.execute(
                "SELECT company_id, device_id, active_snapshot_id, manifest_sha256, "
                "last_applied_company_revision, last_acknowledged_company_revision, state "
                "FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            if source_metadata is None:
                if verify_metadata is not None:
                    raise ReplicaIntegrityError(
                        "Persisted backup metadata unexpectedly differs from the source."
                    )
            elif verify_metadata != tuple(source_metadata.values()):
                raise ReplicaIntegrityError(
                    "Persisted backup cursors or snapshot metadata do not match the source."
                )
        finally:
            verification.close()

        size, digest = anchored.sha256(backup_name)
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
                source_metadata["last_applied_company_revision"]
                if source_metadata else None
            ),
            last_acknowledged_company_revision=(
                source_metadata["last_acknowledged_company_revision"]
                if source_metadata else None
            ),
            replica_state=source_metadata["state"] if source_metadata else None,
        )

        # The database is already durable. The manifest is published last,
        # then the directory is synchronized again. A crash between these
        # steps leaves a detectable orphan, never a manifest for absent data.
        anchored.write_exclusive(
            temporary_manifest_name, manifest.to_json_bytes()
        )
        temporary_manifest_created = True
        anchored.verify_path_identity()
        anchored.publish_no_replace(temporary_manifest_name, manifest_name)
        temporary_manifest_created = False
        anchored.fsync_directory()
        return manifest
    except (ReplicaBackupError, EncryptionUnavailable, ReplicaIntegrityError):
        raise
    except BackupFilesystemError as exc:
        raise ReplicaBackupError(str(exc)) from exc
    except OSError as exc:
        raise ReplicaBackupError(
            "A descriptor-anchored backup filesystem operation failed."
        ) from exc
    except Exception as exc:
        raise ReplicaBackupError(
            "The encrypted backup could not be created and verified safely."
        ) from exc
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
        # Cleanup uses the exact descriptor opened for publication. It never
        # reopens the mutable destination pathname. Final database/manifest
        # names are preserved for orphan reconciliation after any failure.
        if anchored is not None:
            try:
                if temporary_database_created:
                    anchored.unlink(temporary_database_name, missing_ok=True)
                if temporary_manifest_created:
                    anchored.unlink(temporary_manifest_name, missing_ok=True)
                anchored.fsync_directory()
            except (BackupFilesystemError, OSError, ReplicaBackupError):
                pass
            finally:
                anchored.close()
