"""Fail-closed staging restore for encrypted local replica backups."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .backup import ReplicaBackupError, _remove_published_file
from .store import (
    EncryptionUnavailable,
    ReplicaStore,
    SNAPSHOT_MAX_BYTES,
    SNAPSHOT_MAX_ITEMS,
    SNAPSHOT_MAX_PAGE_SIZE,
)


_SUPPORTED_LOCAL_SCHEMA_VERSION = 2
_REQUIRED_TABLES = {
    "replica_metadata",
    "snapshot_staging",
    "snapshot_staging_pages",
    "snapshot_staging_items",
    "replica_entities",
    "replica_reference_targets",
    "replica_reference_links",
    "replica_event_journal",
    "replica_backup_catalog",
}


def _remove_sqlite_sidecars(path: Path) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            Path(f"{path}{suffix}").unlink()
        except OSError:
            # Sidecar removal is best-effort and must not mask restore failures.
            pass



def _validate_installed_snapshot(
    connection: Any, snapshot_id: str, expected_manifest_digest: str
) -> None:
    """Recheck the installed snapshot manifest before trusting a restored backup."""
    stage = connection.execute(
        """
        SELECT item_count, page_size, total_bytes
        FROM snapshot_staging WHERE snapshot_id = ?
        """,
        (snapshot_id,),
    ).fetchone()
    if stage is None:
        raise ReplicaBackupError("The backup contains inconsistent active snapshot metadata.")
    item_count, page_size, total_bytes = stage
    if (
        isinstance(item_count, bool)
        or not isinstance(item_count, int)
        or not 0 <= item_count <= SNAPSHOT_MAX_ITEMS
        or isinstance(page_size, bool)
        or not isinstance(page_size, int)
        or not 1 <= page_size <= SNAPSHOT_MAX_PAGE_SIZE
        or isinstance(total_bytes, bool)
        or not isinstance(total_bytes, int)
        or not 0 <= total_bytes <= SNAPSHOT_MAX_BYTES
    ):
        raise ReplicaBackupError("The installed snapshot contains invalid size metadata.")

    pages = connection.execute(
        """
        SELECT page_offset, item_count, page_sha256
        FROM snapshot_staging_pages WHERE snapshot_id = ?
        ORDER BY page_offset
        """,
        (snapshot_id,),
    ).fetchall()
    expected_offsets = list(range(0, item_count, page_size))
    if [row[0] for row in pages] != expected_offsets:
        raise ReplicaBackupError("The installed snapshot page set is incomplete or invalid.")

    rows = connection.execute(
        """
        SELECT ordinal, entity_type, entity_id, schema_version, entity_revision,
               payload_json, item_json
        FROM snapshot_staging_items WHERE snapshot_id = ? ORDER BY ordinal
        """,
        (snapshot_id,),
    ).fetchall()
    if len(rows) != item_count or [row[0] for row in rows] != list(range(item_count)):
        raise ReplicaBackupError("The installed snapshot item set is incomplete or invalid.")

    stored_bytes = sum(len(row[6].encode("utf-8")) for row in rows)
    manifest_bytes = stored_bytes + 2 + max(item_count - 1, 0)
    if stored_bytes != total_bytes or manifest_bytes > SNAPSHOT_MAX_BYTES:
        raise ReplicaBackupError("The installed snapshot byte metadata is inconsistent.")

    items: list[dict[str, Any]] = []
    try:
        for row in rows:
            item = json.loads(row[6])
            payload = json.loads(row[5])
            if not isinstance(item, dict) or not isinstance(payload, dict):
                raise ValueError("Stored snapshot item or payload is not an object.")
            canonical_item = json.dumps(
                item, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False,
            )
            canonical_payload = json.dumps(
                payload, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False,
            )
            if (
                canonical_item != row[6]
                or canonical_payload != row[5]
                or type(item.get("ordinal")) is not int
                or item.get("ordinal") != row[0]
                or item.get("entity_type") != row[1]
                or item.get("entity_id") != row[2]
                or type(item.get("schema_version")) is not int
                or item.get("schema_version") != row[3]
                or type(item.get("entity_revision")) is not int
                or item.get("entity_revision") != row[4]
                or item.get("payload") != payload
            ):
                raise ValueError("Stored snapshot item fields disagree.")
            items.append(item)
        for offset, recorded_count, recorded_digest in pages:
            page_items = items[offset:offset + page_size]
            page_json = json.dumps(
                page_items, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False,
            )
            page_digest = hashlib.sha256(page_json.encode("utf-8")).hexdigest()
            expected_count = min(page_size, item_count - offset)
            if recorded_count != expected_count or recorded_digest != page_digest:
                raise ValueError("Stored snapshot page digest is invalid.")
        manifest_json = json.dumps(
            items, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )
        manifest_digest = hashlib.sha256(manifest_json.encode("utf-8")).hexdigest()
    except (TypeError, ValueError, UnicodeError):
        raise ReplicaBackupError("The installed snapshot contents failed integrity verification.") from None
    if manifest_digest != expected_manifest_digest:
        raise ReplicaBackupError("The installed snapshot manifest digest is inconsistent.")



def _validate_backup_connection(connection: Any) -> dict[str, Any] | None:
    version = connection.execute("PRAGMA user_version").fetchone()
    if version != (_SUPPORTED_LOCAL_SCHEMA_VERSION,):
        raise ReplicaBackupError("The backup uses an unsupported local replica schema.")

    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    if not _REQUIRED_TABLES.issubset(tables):
        raise ReplicaBackupError("The backup is missing required replica tables.")

    catalog_rows = connection.execute(
        """
        SELECT format_version, backup_id, created_at_utc, local_schema_version,
               company_id, device_id, active_snapshot_id, manifest_sha256,
               last_applied_company_revision, last_acknowledged_company_revision,
               replica_state
        FROM replica_backup_catalog WHERE singleton = 1
        """
    ).fetchall()
    if len(catalog_rows) != 1:
        raise ReplicaBackupError("The backup catalog is missing or ambiguous.")
    catalog = catalog_rows[0]
    try:
        backup_id = uuid.UUID(catalog[1])
        created_at = datetime.fromisoformat(catalog[2])
    except (ValueError, TypeError, AttributeError):
        raise ReplicaBackupError("The backup catalog identity or timestamp is invalid.") from None
    if (
        isinstance(catalog[0], bool)
        or not isinstance(catalog[0], int)
        or catalog[0] != 1
        or str(backup_id) != catalog[1]
        or created_at.tzinfo is None
        or created_at.utcoffset() != timedelta(0)
        or created_at.isoformat(timespec="seconds") != catalog[2]
        or isinstance(catalog[3], bool)
        or not isinstance(catalog[3], int)
        or catalog[3] != connection.execute("PRAGMA user_version").fetchone()[0]
        or catalog[3] <= 0
    ):
        raise ReplicaBackupError("The backup catalog format or schema metadata is invalid.")

    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    if integrity != [("ok",)]:
        raise ReplicaBackupError("The encrypted backup failed its integrity check.")
    if connection.execute("PRAGMA foreign_key_check").fetchall():
        raise ReplicaBackupError("The backup contains foreign-key violations.")

    rows = connection.execute(
        """
        SELECT company_id, device_id, active_snapshot_id, manifest_sha256,
               last_applied_company_revision, last_acknowledged_company_revision, state
        FROM replica_metadata WHERE singleton = 1
        """
    ).fetchall()
    if len(rows) > 1:
        raise ReplicaBackupError("The backup contains invalid replica metadata.")
    if tuple(catalog[4:11]) != (rows[0] if rows else (None,) * 7):
        raise ReplicaBackupError("The backup catalog does not match replica metadata.")
    if not rows:
        return None

    keys = (
        "company_id", "device_id", "active_snapshot_id", "manifest_sha256",
        "last_applied_company_revision", "last_acknowledged_company_revision", "state",
    )
    metadata = dict(zip(keys, rows[0]))
    for field in ("company_id", "device_id", "active_snapshot_id"):
        try:
            parsed = uuid.UUID(metadata[field])
        except (ValueError, TypeError, AttributeError):
            raise ReplicaBackupError("The backup contains invalid replica identity metadata.") from None
        if str(parsed) != metadata[field]:
            raise ReplicaBackupError("The backup contains non-canonical replica identity metadata.")
    digest = metadata["manifest_sha256"]
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(character not in "0123456789abcdef" for character in digest)
    ):
        raise ReplicaBackupError("The backup contains an invalid snapshot manifest digest.")

    if (
        not isinstance(metadata["last_applied_company_revision"], int)
        or not isinstance(metadata["last_acknowledged_company_revision"], int)
        or metadata["last_applied_company_revision"] < 0
        or metadata["last_acknowledged_company_revision"] < 0
        or metadata["last_acknowledged_company_revision"]
        > metadata["last_applied_company_revision"]
        or metadata["state"] not in {"awaiting_snapshot_ack", "ready"}
    ):
        raise ReplicaBackupError("The backup contains inconsistent replica cursors.")

    snapshot = connection.execute(
        """
        SELECT company_id, device_id, snapshot_revision, manifest_sha256, status
        FROM snapshot_staging WHERE snapshot_id = ?
        """,
        (metadata["active_snapshot_id"],),
    ).fetchone()
    if (
        snapshot is None
        or snapshot[0] != metadata["company_id"]
        or snapshot[1] != metadata["device_id"]
        or snapshot[3] != metadata["manifest_sha256"]
        or snapshot[4] != "installed"
        or isinstance(snapshot[2], bool)
        or not isinstance(snapshot[2], int)
        or snapshot[2] < 1
        or snapshot[2] > metadata["last_applied_company_revision"]
    ):
        raise ReplicaBackupError("The backup contains inconsistent active snapshot metadata.")
    _validate_installed_snapshot(
        connection, metadata["active_snapshot_id"], metadata["manifest_sha256"]
    )
    return metadata


def restore_encrypted_backup_to_staging(
    backup: str | os.PathLike[str],
    staging_destination: str | os.PathLike[str],
    *,
    key: bytes,
    supported_schemas: dict[str, set[int] | frozenset[int]],
) -> Path:
    """Restore a backup into a new isolated file; never replace an active replica.

    This operation deliberately does not activate the restored database, alter
    device key storage, or reconcile server cursors. The caller must complete
    server-side revision reconciliation before any application uses the file.
    """
    if not isinstance(key, bytes) or len(key) != 32:
        raise ReplicaBackupError("The backup encryption key must be 32 bytes.")

    requested_backup = Path(backup)
    requested_destination = Path(staging_destination)
    temporary_path: Path | None = None
    published_path: Path | None = None
    source: Any | None = None
    target: Any | None = None
    try:
        requested_source_info = requested_backup.lstat()
        if stat.S_ISLNK(requested_source_info.st_mode) or not stat.S_ISREG(requested_source_info.st_mode):
            raise ReplicaBackupError("The backup source must be a regular file, not a symlink.")
        source_path = requested_backup.resolve(strict=True)
        source_info = source_path.lstat()
        if not stat.S_ISREG(source_info.st_mode):
            raise ReplicaBackupError("The backup source must be a regular file.")

        parent = requested_destination.parent.resolve(strict=True)
        if not parent.is_dir():
            raise ReplicaBackupError("The staging destination directory is invalid.")
        final_path = parent / requested_destination.name
        if final_path.resolve(strict=False) == source_path:
            raise ReplicaBackupError("A backup cannot be restored over its source.")
        try:
            final_path.lstat()
        except FileNotFoundError:
            pass
        else:
            raise ReplicaBackupError("The staging destination already exists.")

        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError:
            raise EncryptionUnavailable(
                "SQLCipher is not installed. Refusing to restore an unencrypted backup."
            ) from None

        source_uri = source_path.as_uri() + "?mode=ro"
        source = sqlcipher.connect(source_uri, uri=True, isolation_level=None)
        source.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        cipher_version = source.execute("PRAGMA cipher_version").fetchone()
        if not cipher_version or not cipher_version[0]:
            raise ReplicaBackupError("The backup source is not protected by SQLCipher.")
        try:
            source.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except Exception:
            raise EncryptionUnavailable(
                "Could not unlock the encrypted backup. Verify its recovery key."
            ) from None
        source.execute("PRAGMA query_only = ON")
        source_metadata = _validate_backup_connection(source)

        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{requested_destination.name}.",
            suffix=".restore-tmp",
            dir=parent,
        )
        temporary_path = Path(temporary_name)
        try:
            os.fchmod(descriptor, 0o600)
        finally:
            os.close(descriptor)

        target = sqlcipher.connect(str(temporary_path), isolation_level=None)
        target.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
        target_cipher = target.execute("PRAGMA cipher_version").fetchone()
        if not target_cipher or not target_cipher[0]:
            raise ReplicaBackupError("The staging connection does not provide SQLCipher.")
        source.backup(target, pages=256, sleep=0.05)
        if _validate_backup_connection(target) != source_metadata:
            raise ReplicaBackupError("The staged restore does not match its source metadata.")
        target.close()
        target = None
        source.close()
        source = None

        # Reopen through the production boundary to exercise SQLCipher unlock,
        # schema compatibility, and derived-reference-index validation.
        verified = ReplicaStore.open_encrypted(
            temporary_path,
            key=key,
            supported_schemas=supported_schemas,
        )
        try:
            if verified.metadata() != source_metadata:
                raise ReplicaBackupError("The staged restore metadata changed during verification.")
            checkpoint = verified._db.execute(
                "PRAGMA wal_checkpoint(TRUNCATE)"
            ).fetchone()
            if checkpoint and checkpoint[0] != 0:
                raise ReplicaBackupError("The staged restore could not checkpoint its WAL.")
        finally:
            verified.close()
        _remove_sqlite_sidecars(temporary_path)

        file_descriptor = os.open(
            temporary_path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            if not stat.S_ISREG(os.fstat(file_descriptor).st_mode):
                raise ReplicaBackupError("The staged restore is not a regular file.")
            os.fsync(file_descriptor)
        finally:
            os.close(file_descriptor)

        os.link(temporary_path, final_path, follow_symlinks=False)
        published_path = final_path
        temporary_path.unlink()
        temporary_path = None
        _remove_sqlite_sidecars(final_path)

        directory_descriptor = os.open(parent, os.O_RDONLY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
        published_path = None
        return final_path
    except (ReplicaBackupError, EncryptionUnavailable):
        if published_path is not None:
            _remove_published_file(published_path)
        raise
    except FileExistsError:
        if published_path is not None:
            _remove_published_file(published_path)
        raise ReplicaBackupError("The staging destination already exists.") from None
    except Exception:
        if published_path is not None:
            _remove_published_file(published_path)
        raise ReplicaBackupError(
            "Could not verify and stage the encrypted replica backup."
        ) from None
    finally:
        if source is not None:
            try:
                source.close()
            except Exception:
                pass
        if target is not None:
            try:
                target.close()
            except Exception:
                pass
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                # Preserve the primary restore result if temporary cleanup fails.
                pass
            _remove_sqlite_sidecars(temporary_path)
