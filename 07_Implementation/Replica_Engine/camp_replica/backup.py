"""Consistent encrypted backups for an open SQLCipher replica."""

from __future__ import annotations

import os
import stat
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .store import EncryptionUnavailable, ReplicaError, ReplicaStore


class ReplicaBackupError(ReplicaError):
    """A replica backup could not be created and verified safely."""


def _remove_published_file(path: Path) -> None:
    """Remove an unconfirmed publication and best-effort sync its directory."""
    try:
        path.unlink()
    except FileNotFoundError:
        return
    except OSError:
        return

    try:
        descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError:
        # Preserve the original publication error. Cleanup is best-effort when
        # the filesystem also refuses the rollback directory sync.
        pass


def create_encrypted_backup(
    store: ReplicaStore,
    destination: str | os.PathLike[str],
    *,
    key: bytes,
) -> Path:
    """Create a consistent SQLCipher backup and publish it without overwriting.

    SQLite's online-backup API captures a consistent database image, including
    committed WAL content. The destination is built in its own directory,
    verified before publication, and linked into place atomically. The caller
    supplies a 32-byte backup key; production callers must obtain it from the
    approved OS credential store, never from a plaintext configuration file.
    """
    if not isinstance(store, ReplicaStore) or not store.encrypted:
        raise ReplicaBackupError("Only an open encrypted replica can be backed up.")
    if store.database_path is None:
        raise ReplicaBackupError("An on-disk replica is required for backup.")
    if not isinstance(key, bytes) or len(key) != 32:
        raise ReplicaBackupError("The backup encryption key must be 32 bytes.")

    requested = Path(destination)
    if not requested.name or requested.name in {".", ".."}:
        raise ReplicaBackupError("The backup destination is invalid.")

    temporary_path: Path | None = None
    published_path: Path | None = None
    target: Any | None = None
    try:
        parent = requested.parent.resolve(strict=True)
        if not parent.is_dir():
            raise ReplicaBackupError("The backup destination directory is invalid.")
        final_path = parent / requested.name
        source_path = Path(store.database_path).resolve(strict=True)
        if final_path.resolve(strict=False) == source_path:
            raise ReplicaBackupError("A backup cannot replace the live replica database.")
        try:
            final_path.lstat()
        except FileNotFoundError:
            pass
        else:
            raise ReplicaBackupError("The backup destination already exists.")

        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{requested.name}.",
            suffix=".backup-tmp",
            dir=parent,
        )
        temporary_path = Path(temporary_name)
        try:
            os.fchmod(descriptor, 0o600)
        finally:
            os.close(descriptor)

        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError:
            raise EncryptionUnavailable(
                "SQLCipher is not installed. Refusing to create an unencrypted backup."
            ) from None

        target = sqlcipher.connect(str(temporary_path), isolation_level=None)
        target.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        cipher_version = target.execute("PRAGMA cipher_version").fetchone()
        if not cipher_version or not cipher_version[0]:
            raise ReplicaBackupError("The backup connection does not provide SQLCipher.")

        store._db.backup(target, pages=256, sleep=0.05)

        # Keep catalog identity and format metadata inside the encrypted image.
        local_schema_version = target.execute("PRAGMA user_version").fetchone()[0]
        source_metadata = target.execute(
            """
            SELECT company_id, device_id, active_snapshot_id, manifest_sha256,
                   last_applied_company_revision, last_acknowledged_company_revision, state
            FROM replica_metadata WHERE singleton = 1
            """
        ).fetchone()
        target.execute(
            """
            CREATE TABLE IF NOT EXISTS replica_backup_catalog (
                singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                format_version INTEGER NOT NULL CHECK (format_version = 1),
                backup_id TEXT NOT NULL UNIQUE,
                created_at_utc TEXT NOT NULL,
                local_schema_version INTEGER NOT NULL CHECK (local_schema_version > 0),
                company_id TEXT,
                device_id TEXT,
                active_snapshot_id TEXT,
                manifest_sha256 TEXT,
                last_applied_company_revision INTEGER,
                last_acknowledged_company_revision INTEGER,
                replica_state TEXT
            )
            """
        )
        target.execute("DELETE FROM replica_backup_catalog")
        target.execute(
            """
            INSERT INTO replica_backup_catalog (
                singleton, format_version, backup_id, created_at_utc,
                local_schema_version, company_id, device_id, active_snapshot_id,
                manifest_sha256, last_applied_company_revision,
                last_acknowledged_company_revision, replica_state
            ) VALUES (1, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                local_schema_version,
                *(source_metadata or (None,) * 7),
            ),
        )
        integrity = target.execute("PRAGMA integrity_check").fetchall()
        if integrity != [("ok",)]:
            raise ReplicaBackupError("The encrypted backup failed its integrity check.")
        if target.execute("PRAGMA foreign_key_check").fetchall():
            raise ReplicaBackupError("The encrypted backup contains foreign-key violations.")
        target.close()
        target = None

        # Ensure the complete backup reaches the filesystem before publication.
        file_descriptor = os.open(
            temporary_path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            if not stat.S_ISREG(os.fstat(file_descriptor).st_mode):
                raise ReplicaBackupError("The temporary backup is not a regular file.")
            os.fsync(file_descriptor)
        finally:
            os.close(file_descriptor)

        # A hard link publishes the verified file atomically and never replaces
        # a destination created concurrently by another process.
        os.link(temporary_path, final_path, follow_symlinks=False)
        published_path = final_path
        temporary_path.unlink()
        temporary_path = None

        directory_descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
        published_path = None
        return final_path
    except ReplicaBackupError:
        if published_path is not None:
            _remove_published_file(published_path)
        raise
    except FileExistsError:
        if published_path is not None:
            _remove_published_file(published_path)
        raise ReplicaBackupError("The backup destination already exists.") from None
    except Exception:
        if published_path is not None:
            _remove_published_file(published_path)
        raise ReplicaBackupError(
            "Could not create and verify the encrypted replica backup."
        ) from None
    finally:
        if target is not None:
            try:
                target.close()
            except Exception:
                pass
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                # Preserve the primary backup result if temporary cleanup fails.
                pass
