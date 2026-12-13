"""Crash-safe local snapshot and delta storage.

Production databases must be opened through ``open_encrypted``. The
``from_connection`` constructor exists for isolated tests and migrations only;
it deliberately does not claim that an ordinary SQLite database is encrypted.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import stat
import uuid
from datetime import datetime
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .initialization_marker import (
    InitializationMarkerError,
    prepare_initialization_marker,
    remove_initialization_marker,
)

from .payload_validation import (
    PayloadValidationError,
    validate_delivery_payload,
    validate_update_payload,
)


class ReplicaError(RuntimeError):
    """Base class for safe replica failures. Callers must stop sync on these."""


class ReplicaIntegrityError(ReplicaError):
    """The received stream or local replica violates its integrity contract."""


class UnsupportedSchemaError(ReplicaError):
    """The client does not have an explicitly supported entity schema."""


class EncryptionUnavailable(ReplicaError):
    """A verified SQLCipher driver/key could not be made available."""


def canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ReplicaIntegrityError("Replica data is not canonical JSON.") from exc


def manifest_sha256(items: Sequence[dict[str, Any]]) -> str:
    return hashlib.sha256(canonical_json(list(items)).encode("utf-8")).hexdigest()


def _uuid(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ReplicaIntegrityError(f"Invalid {field} UUID.")
    try:
        parsed = uuid.UUID(value)
    except (ValueError, TypeError, AttributeError) as exc:
        raise ReplicaIntegrityError(f"Invalid {field} UUID.") from exc
    canonical = str(parsed)
    if value != canonical:
        raise ReplicaIntegrityError(f"Invalid non-canonical {field} UUID.")
    return canonical


def _timestamp(value: Any, field: str) -> None:
    if not isinstance(value, str):
        raise ReplicaIntegrityError(f"Invalid {field} timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReplicaIntegrityError(f"Invalid {field} timestamp.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ReplicaIntegrityError(f"The {field} timestamp must include a timezone.")


def _validate_delivery(entity_type: str, schema_version: int, payload: Any) -> None:
    try:
        validate_delivery_payload(entity_type, schema_version, payload)
    except PayloadValidationError as exc:
        raise ReplicaIntegrityError(f"Invalid {entity_type} delivery payload: {exc}") from exc


def _validate_update(entity_type: str, schema_version: int, payload: Any) -> None:
    try:
        validate_update_payload(entity_type, schema_version, payload)
    except PayloadValidationError as exc:
        raise ReplicaIntegrityError(f"Invalid {entity_type} update payload: {exc}") from exc


def _positive_int(value: Any, field: str, *, allow_zero: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ReplicaIntegrityError(f"Invalid {field} integer.")
    if value < (0 if allow_zero else 1):
        raise ReplicaIntegrityError(f"Invalid {field} integer.")
    return value


class ReplicaStore:
    """Encrypted SQLite replica store with atomic snapshot and delta commits."""

    def __init__(
        self,
        connection: Any,
        *,
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
        encrypted: bool,
        installation_id: str,
        key_version: int,
    ) -> None:
        self._db = connection
        self._database_path: Path | None = None
        self._database_file_identity: tuple[int, int] | None = None
        # A one-way, process-memory verifier lets backup code confirm that its
        # supplied key is the exact key used to open this live SQLCipher handle.
        # It is never persisted or exposed through replica metadata.
        self._backup_key_check: bytes | None = None
        self._encrypted = encrypted
        self.installation_id = _uuid(installation_id, "installation")
        self.key_version = _positive_int(key_version, "key version")
        self._schemas = {
            str(name).casefold(): frozenset(versions)
            for name, versions in supported_schemas.items()
        }
        if not self._schemas:
            raise ValueError("An explicit entity schema registry is required.")
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.execute("PRAGMA synchronous = FULL")
        self._db.execute("PRAGMA secure_delete = ON")
        self._initialise()

    @classmethod
    def open_encrypted(
        cls,
        path: str | os.PathLike[str],
        *,
        key: bytes,
        installation_id: str,
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
        key_version: int = 1,
    ) -> "ReplicaStore":
        """Open SQLCipher only and bind it to one local installation identity.

        ``key`` must be a random 32-byte key obtained from the OS credential
        store. This class does not generate, persist, or derive that key.
        The installation UUID and key version must match the non-secret
        installation record and the identity stored inside this database.
        """
        if not isinstance(key, bytes) or len(key) != 32:
            raise EncryptionUnavailable("The replica encryption key must be 32 random bytes.")
        installation_id = _uuid(installation_id, "installation")
        key_version = _positive_int(key_version, "key version")
        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError as exc:
            raise EncryptionUnavailable(
                "SQLCipher is not installed. Refusing to create an unencrypted replica."
            ) from exc

        db_path = Path(path)
        if not db_path.is_absolute() or db_path.parent == Path(db_path.anchor):
            raise EncryptionUnavailable(
                "The encrypted replica database must be inside an absolute application-data directory."
            )
        db_fd: int | None = None
        connection = None
        created_database = False
        marker_authenticated = False
        try:
            db_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if os.name == "posix":
                parent_stat = db_path.parent.stat(follow_symlinks=False)
                if not stat.S_ISDIR(parent_stat.st_mode):
                    raise EncryptionUnavailable(
                        "The encrypted replica parent path is not a real directory."
                    )
                if (
                    parent_stat.st_uid != os.getuid()
                    or stat.S_IMODE(parent_stat.st_mode) & 0o077
                ):
                    raise EncryptionUnavailable(
                        "The encrypted replica parent directory must be owned by the current user and private (mode 0700)."
                    )
            elif os.name == "nt":
                # Windows is currently a SQLCipher wheel-validation target,
                # not an approved production desktop. Rely on inherited NTFS
                # ACLs until the Windows credential-store adapter is designed.
                if db_path.parent.is_symlink() or not db_path.parent.is_dir():
                    raise EncryptionUnavailable(
                        "The encrypted replica parent path is not a real directory."
                    )
                if db_path.is_symlink():
                    raise EncryptionUnavailable(
                        "The encrypted replica database must not be a symbolic link."
                    )
            else:
                raise EncryptionUnavailable(
                    "This platform does not have a supported private database-path adapter."
                )

            try:
                marker_authenticated = prepare_initialization_marker(
                    db_path,
                    key=key,
                    installation_id=installation_id,
                    key_version=key_version,
                )
            except InitializationMarkerError as exc:
                raise ReplicaIntegrityError(
                    "The interrupted first-run marker could not be authenticated safely."
                ) from exc

            flags = os.O_RDWR
            flags |= getattr(os, "O_CLOEXEC", 0)
            flags |= getattr(os, "O_NOFOLLOW", 0)
            # Ensure a substituted FIFO cannot stall secure path validation.
            flags |= getattr(os, "O_NONBLOCK", 0)
            # O_EXCL tells us atomically whether this call created the file.
            # A prior exists() check would race with another creator or a path
            # substitution and could incorrectly authorize an unidentified DB.
            try:
                db_fd = os.open(
                    db_path, flags | os.O_CREAT | os.O_EXCL, 0o600
                )
                created_database = True
            except FileExistsError:
                db_fd = os.open(db_path, flags, 0o600)
            db_stat = os.fstat(db_fd)
            if not stat.S_ISREG(db_stat.st_mode):
                raise EncryptionUnavailable(
                    "The encrypted replica path is not a regular file."
                )
            if os.name == "posix":
                if db_stat.st_uid != os.getuid() or db_stat.st_nlink != 1:
                    raise EncryptionUnavailable(
                        "The encrypted replica file ownership or link count is unsafe."
                    )
                if stat.S_IMODE(db_stat.st_mode) & 0o077:
                    os.fchmod(db_fd, 0o600)

            # Keep the validated descriptor open while SQLCipher opens the
            # path. Compare device/inode immediately afterwards so a path
            # replacement between validation and SQLite open is detected
            # before any SQL statement can modify the database.
            connection = sqlcipher.connect(str(db_path), isolation_level=None)
            if os.name == "posix":
                opened_stat = os.fstat(db_fd)
                path_stat = os.stat(db_path, follow_symlinks=False)
                if (
                    not stat.S_ISREG(path_stat.st_mode)
                    or (opened_stat.st_dev, opened_stat.st_ino)
                    != (path_stat.st_dev, path_stat.st_ino)
                ):
                    raise EncryptionUnavailable(
                        "The encrypted replica path changed during secure open."
                    )
        except EncryptionUnavailable:
            if connection is not None:
                connection.close()
            raise
        except OSError as exc:
            if connection is not None:
                connection.close()
            raise EncryptionUnavailable(
                "The encrypted replica file path could not be prepared securely."
            ) from exc
        finally:
            if db_fd is not None:
                os.close(db_fd)

        try:
            connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            version_row = connection.execute("PRAGMA cipher_version").fetchone()
            if not version_row or not version_row[0]:
                raise EncryptionUnavailable("The SQLite driver does not expose SQLCipher encryption.")
            # Force key validation before schema creation or other writes.
            connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            existing_tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' "
                    "AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            if (
                existing_tables and "replica_installation" not in existing_tables
            ) or (
                not created_database
                and not existing_tables
                and not marker_authenticated
            ):
                raise ReplicaIntegrityError(
                    "Existing encrypted replica has no installation identity metadata or authenticated first-run marker; refusing to bind it automatically."
                )
            connection.execute("PRAGMA journal_mode = WAL").fetchone()
            store = cls(
                connection,
                supported_schemas=supported_schemas,
                encrypted=True,
                installation_id=installation_id,
                key_version=key_version,
            )
            store._database_path = db_path
            store._database_file_identity = (db_stat.st_dev, db_stat.st_ino)
            store._backup_key_check = hashlib.sha256(
                b"camp-replica-backup-key-check-v1\\0" + key
            ).digest()
            try:
                remove_initialization_marker(db_path)
            except OSError as exc:
                raise ReplicaIntegrityError(
                    "The authenticated first-run marker could not be removed durably after database initialization."
                ) from exc
            return store
        except Exception:
            connection.close()
            raise

    @classmethod
    def from_connection_for_tests(
        cls,
        connection: sqlite3.Connection,
        *,
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
        installation_id: str = "00000000-0000-4000-8000-000000000001",
        key_version: int = 1,
    ) -> "ReplicaStore":
        """Inject an ordinary SQLite connection for tests only."""
        return cls(
            connection,
            supported_schemas=supported_schemas,
            encrypted=False,
            installation_id=installation_id,
            key_version=key_version,
        )

    @property
    def encrypted(self) -> bool:
        return self._encrypted

    def _initialise(self) -> None:
        try:
            existing_tables = {
                row[0]
                for row in self._db.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table' "
                    "AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            self._db.execute(
                """
                CREATE TABLE IF NOT EXISTS replica_installation (
                    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                    installation_id TEXT NOT NULL,
                    key_version INTEGER NOT NULL CHECK (key_version > 0)
                )
                """
            )
            identity_rows = self._db.execute(
                "SELECT singleton, installation_id, key_version "
                "FROM replica_installation"
            ).fetchall()
            if len(identity_rows) > 1:
                raise ReplicaIntegrityError(
                    "Local replica contains multiple installation identity records."
                )
            if identity_rows:
                singleton, stored_id, stored_version = identity_rows[0]
                if singleton != 1:
                    raise ReplicaIntegrityError(
                        "Local replica installation identity has an invalid singleton key."
                    )
                stored_id = _uuid(stored_id, "stored installation")
                stored_version = _positive_int(stored_version, "stored key version")
                if (
                    stored_id != self.installation_id
                    or stored_version != self.key_version
                ):
                    raise ReplicaIntegrityError(
                        "Encrypted replica identity or key version does not match the installation record."
                    )
            else:
                # The only safe identity-less partial first-run state is a
                # database containing the newly created, still-empty identity
                # table. Any other pre-existing table is foreign, legacy, or
                # partially initialized data and must never be auto-bound.
                unexpected_tables = existing_tables - {"replica_installation"}
                if unexpected_tables:
                    raise ReplicaIntegrityError(
                        "Existing encrypted replica contains tables but no installation identity record; refusing to bind it automatically."
                    )
                self._db.execute(
                    "INSERT INTO replica_installation "
                    "(singleton, installation_id, key_version) VALUES (1, ?, ?)",
                    (self.installation_id, self.key_version),
                )
                self._db.commit()
        except ReplicaIntegrityError:
            raise
        except Exception as exc:
            raise ReplicaIntegrityError(
                "Local replica installation identity metadata could not be verified."
            ) from exc

        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS replica_metadata (
                singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
                company_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                active_snapshot_id TEXT NOT NULL,
                manifest_sha256 TEXT NOT NULL,
                last_applied_company_revision INTEGER NOT NULL CHECK (last_applied_company_revision >= 0),
                last_acknowledged_company_revision INTEGER NOT NULL CHECK (last_acknowledged_company_revision >= 0),
                state TEXT NOT NULL CHECK (state IN ('awaiting_snapshot_ack', 'ready'))
            );
            CREATE TABLE IF NOT EXISTS snapshot_staging (
                snapshot_id TEXT PRIMARY KEY,
                company_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                snapshot_revision INTEGER NOT NULL CHECK (snapshot_revision >= 0),
                item_count INTEGER NOT NULL CHECK (item_count >= 0),
                manifest_sha256 TEXT NOT NULL,
                page_size INTEGER NOT NULL CHECK (page_size > 0),
                status TEXT NOT NULL CHECK (status IN ('receiving', 'installed'))
            );
            CREATE TABLE IF NOT EXISTS snapshot_staging_pages (
                snapshot_id TEXT NOT NULL REFERENCES snapshot_staging(snapshot_id) ON DELETE CASCADE,
                page_offset INTEGER NOT NULL CHECK (page_offset >= 0),
                item_count INTEGER NOT NULL CHECK (item_count > 0),
                page_sha256 TEXT NOT NULL,
                PRIMARY KEY (snapshot_id, page_offset)
            );
            CREATE TABLE IF NOT EXISTS snapshot_staging_items (
                snapshot_id TEXT NOT NULL REFERENCES snapshot_staging(snapshot_id) ON DELETE CASCADE,
                ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL CHECK (schema_version > 0),
                entity_revision INTEGER NOT NULL CHECK (entity_revision >= 0),
                payload_json TEXT NOT NULL,
                item_json TEXT NOT NULL,
                PRIMARY KEY (snapshot_id, ordinal),
                UNIQUE (snapshot_id, entity_type, entity_id)
            );
            CREATE TABLE IF NOT EXISTS replica_entities (
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL CHECK (schema_version > 0),
                entity_revision INTEGER NOT NULL CHECK (entity_revision >= 0),
                payload_json TEXT NOT NULL,
                is_tombstone INTEGER NOT NULL DEFAULT 0 CHECK (is_tombstone IN (0, 1)),
                PRIMARY KEY (entity_type, entity_id)
            );
            CREATE TABLE IF NOT EXISTS replica_event_journal (
                company_revision INTEGER PRIMARY KEY CHECK (company_revision > 0),
                event_id TEXT NOT NULL UNIQUE,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                entity_revision INTEGER NOT NULL CHECK (entity_revision > 0),
                operation_type TEXT NOT NULL CHECK (operation_type IN ('create', 'update', 'delete')),
                schema_version INTEGER NOT NULL CHECK (schema_version > 0),
                event_sha256 TEXT NOT NULL,
                event_json TEXT NOT NULL
            );
            """
        )

    def close(self) -> None:
        self._db.close()

    def _transaction(self):
        class Transaction:
            def __init__(inner, db):
                inner.db = db
            def __enter__(inner):
                inner.db.execute("BEGIN IMMEDIATE")
                return inner.db
            def __exit__(inner, exc_type, exc, tb):
                if exc_type is None:
                    inner.db.commit()
                else:
                    inner.db.rollback()
                return False
        return Transaction(self._db)

    def _require_schema(self, entity_type: str, version: int) -> str:
        name = str(entity_type).casefold()
        if name != entity_type or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}", name):
            raise ReplicaIntegrityError("Invalid canonical entity type.")
        if version not in self._schemas.get(name, frozenset()):
            raise UnsupportedSchemaError(
                f"Unsupported schema version {version} for entity '{name}'."
            )
        return name

    def begin_snapshot(
        self, *, company_id: str, device_id: str, snapshot_id: str,
        snapshot_revision: int, item_count: int, manifest_digest: str,
        page_size: int,
    ) -> None:
        company_id = _uuid(company_id, "company")
        device_id = _uuid(device_id, "device")
        snapshot_id = _uuid(snapshot_id, "snapshot")
        snapshot_revision = _positive_int(snapshot_revision, "snapshot revision", allow_zero=True)
        item_count = _positive_int(item_count, "snapshot item count", allow_zero=True)
        page_size = _positive_int(page_size, "snapshot page size")
        if not re.fullmatch(r"[a-f0-9]{64}", manifest_digest):
            raise ReplicaIntegrityError("Invalid snapshot manifest digest.")
        with self._transaction() as db:
            existing = db.execute(
                "SELECT company_id, device_id, snapshot_revision, item_count, manifest_sha256, page_size, status FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            expected = (company_id, device_id, snapshot_revision, item_count, manifest_digest, page_size)
            if existing:
                if tuple(existing[:6]) != expected:
                    raise ReplicaIntegrityError("Snapshot identity was reused with different metadata.")
                if existing[6] == "installed":
                    return
                return
            db.execute(
                "INSERT INTO snapshot_staging VALUES (?, ?, ?, ?, ?, ?, ?, 'receiving')",
                (snapshot_id, *expected),
            )

    def add_snapshot_page(
        self, *, snapshot_id: str, offset: int, page_size: int,
        snapshot_revision: int, item_count: int, manifest_digest: str,
        items: Sequence[dict[str, Any]],
    ) -> None:
        snapshot_id = _uuid(snapshot_id, "snapshot")
        offset = _positive_int(offset, "page offset", allow_zero=True)
        page_size = _positive_int(page_size, "page size")
        if offset % page_size:
            raise ReplicaIntegrityError("Snapshot page offset is not aligned to its fixed page size.")
        if not isinstance(items, Sequence) or isinstance(items, (str, bytes)):
            raise ReplicaIntegrityError("Snapshot page items must be a sequence.")
        with self._transaction() as db:
            stage = db.execute(
                "SELECT snapshot_revision, item_count, manifest_sha256, page_size, status FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            if stage is None or stage[4] != "receiving":
                raise ReplicaIntegrityError("Snapshot is not in a receiving state.")
            if (snapshot_revision, item_count, manifest_digest) != (stage[0], stage[1], stage[2]):
                raise ReplicaIntegrityError("Snapshot page metadata does not match the staged manifest.")
            expected_count = min(page_size, max(stage[1] - offset, 0))
            if page_size != stage[3] or expected_count == 0 or len(items) != expected_count:
                raise ReplicaIntegrityError("Snapshot page size or item count is invalid.")
            canonical_items: list[dict[str, Any]] = []
            for index, item in enumerate(items):
                if not isinstance(item, dict) or set(item) != {
                    "ordinal", "entity_type", "schema_version", "entity_revision", "entity_id", "payload"
                }:
                    raise ReplicaIntegrityError("Snapshot item envelope has missing or unexpected fields.")
                ordinal = _positive_int(item["ordinal"], "snapshot ordinal", allow_zero=True)
                if ordinal != offset + index:
                    raise ReplicaIntegrityError("Snapshot page ordinals are not contiguous.")
                entity_type = self._require_schema(
                    item["entity_type"], _positive_int(item["schema_version"], "schema version")
                )
                entity_id = _uuid(item["entity_id"], "entity")
                entity_revision = _positive_int(item["entity_revision"], "entity revision", allow_zero=True)
                if not isinstance(item["payload"], dict):
                    raise ReplicaIntegrityError("Snapshot payload must be a JSON object.")
                _validate_delivery(entity_type, item["schema_version"], item["payload"])
                if item["payload"]["id"] != entity_id:
                    raise ReplicaIntegrityError(
                        "Snapshot payload identity does not match its item envelope."
                    )
                canonical = {
                    "ordinal": ordinal, "entity_type": entity_type,
                    "schema_version": item["schema_version"],
                    "entity_revision": entity_revision, "entity_id": entity_id,
                    "payload": item["payload"],
                }
                payload_json = canonical_json(item["payload"])
                item_json = canonical_json(canonical)
                canonical_items.append(canonical)
                existing = db.execute(
                    "SELECT item_json FROM snapshot_staging_items WHERE snapshot_id = ? AND ordinal = ?",
                    (snapshot_id, ordinal),
                ).fetchone()
                if existing and existing[0] != item_json:
                    raise ReplicaIntegrityError("A snapshot ordinal was replayed with different contents.")
                if not existing:
                    db.execute(
                        "INSERT INTO snapshot_staging_items VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (snapshot_id, ordinal, entity_type, entity_id, item["schema_version"],
                         entity_revision, payload_json, item_json),
                    )
            page_digest = hashlib.sha256(canonical_json(canonical_items).encode("utf-8")).hexdigest()
            prior_page = db.execute(
                "SELECT item_count, page_sha256 FROM snapshot_staging_pages WHERE snapshot_id = ? AND page_offset = ?",
                (snapshot_id, offset),
            ).fetchone()
            if prior_page and tuple(prior_page) != (len(items), page_digest):
                raise ReplicaIntegrityError("A snapshot page was replayed with different contents.")
            if not prior_page:
                db.execute(
                    "INSERT INTO snapshot_staging_pages VALUES (?, ?, ?, ?)",
                    (snapshot_id, offset, len(items), page_digest),
                )

    def install_snapshot(self, snapshot_id: str) -> int:
        snapshot_id = _uuid(snapshot_id, "snapshot")
        with self._transaction() as db:
            stage = db.execute(
                "SELECT company_id, device_id, snapshot_revision, item_count, manifest_sha256, page_size, status FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            if stage is None:
                raise ReplicaIntegrityError("Snapshot staging record does not exist.")
            company_id, device_id, revision, count, expected_digest, page_size, status = stage
            if status == "installed":
                return revision
            expected_offsets = list(range(0, count, page_size))
            actual_offsets = [row[0] for row in db.execute(
                "SELECT page_offset FROM snapshot_staging_pages WHERE snapshot_id = ? ORDER BY page_offset",
                (snapshot_id,),
            ).fetchall()]
            if actual_offsets != expected_offsets:
                raise ReplicaIntegrityError("Snapshot is incomplete; one or more fixed pages are missing.")
            rows = db.execute(
                "SELECT item_json FROM snapshot_staging_items WHERE snapshot_id = ? ORDER BY ordinal",
                (snapshot_id,),
            ).fetchall()
            if len(rows) != count:
                raise ReplicaIntegrityError("Snapshot item count does not match its manifest.")
            items = [json.loads(row[0]) for row in rows]
            if [item["ordinal"] for item in items] != list(range(count)):
                raise ReplicaIntegrityError("Snapshot ordinals are missing, duplicated, or out of order.")
            actual_digest = manifest_sha256(items)
            if actual_digest != expected_digest:
                raise ReplicaIntegrityError("Snapshot manifest SHA-256 verification failed.")
            prior = db.execute(
                "SELECT company_id, device_id, last_applied_company_revision, last_acknowledged_company_revision FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            prior_ack = 0
            if prior:
                if prior[0] != company_id or prior[1] != device_id:
                    raise ReplicaIntegrityError("Snapshot belongs to a different company or device identity.")
                prior_applied, prior_ack = prior[2], prior[3]
                if revision < max(prior_applied, prior_ack):
                    raise ReplicaIntegrityError("Snapshot revision is older than the locally committed cursor.")
            # A new complete baseline supersedes every event in the old journal.
            db.execute("DELETE FROM replica_event_journal")
            db.execute("DELETE FROM snapshot_staging WHERE snapshot_id != ?", (snapshot_id,))
            db.execute("DELETE FROM replica_entities")
            for item in items:
                db.execute(
                    "INSERT INTO replica_entities VALUES (?, ?, ?, ?, ?, 0)",
                    (item["entity_type"], item["entity_id"], item["schema_version"],
                     item["entity_revision"], canonical_json(item["payload"])),
                )
            db.execute(
                "INSERT INTO replica_metadata VALUES (1, ?, ?, ?, ?, ?, ?, 'awaiting_snapshot_ack') "
                "ON CONFLICT(singleton) DO UPDATE SET company_id=excluded.company_id, device_id=excluded.device_id, "
                "active_snapshot_id=excluded.active_snapshot_id, manifest_sha256=excluded.manifest_sha256, "
                "last_applied_company_revision=excluded.last_applied_company_revision, "
                "last_acknowledged_company_revision=excluded.last_acknowledged_company_revision, state=excluded.state",
                (company_id, device_id, snapshot_id, expected_digest, revision, prior_ack),
            )
            db.execute("UPDATE snapshot_staging SET status = 'installed' WHERE snapshot_id = ?", (snapshot_id,))
            return revision

    def mark_snapshot_acknowledged(self, *, snapshot_id: str, manifest_digest: str) -> int:
        snapshot_id = _uuid(snapshot_id, "snapshot")
        with self._transaction() as db:
            meta = db.execute(
                "SELECT active_snapshot_id, manifest_sha256, last_applied_company_revision, state FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            if meta is None or meta[0] != snapshot_id or meta[1] != manifest_digest:
                raise ReplicaIntegrityError("Snapshot acknowledgement does not match the active installed snapshot.")
            if meta[3] == "ready":
                return meta[2]
            if meta[3] != "awaiting_snapshot_ack":
                raise ReplicaIntegrityError("Replica is not awaiting snapshot acknowledgement.")
            db.execute(
                "UPDATE replica_metadata SET last_acknowledged_company_revision = last_applied_company_revision, state = 'ready' WHERE singleton = 1"
            )
            return meta[2]

    def apply_delta_batch(self, events: Sequence[dict[str, Any]]) -> int:
        if not isinstance(events, Sequence) or isinstance(events, (str, bytes)):
            raise ReplicaIntegrityError("Delta batch must be a sequence.")
        with self._transaction() as db:
            meta = db.execute(
                "SELECT company_id, last_applied_company_revision, state FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            if meta is None or meta[2] != "ready":
                raise ReplicaIntegrityError("Replica is not ready for delta delivery.")
            company_id, cursor, _ = meta
            for event in events:
                required = {
                    "id", "company_revision", "entity_type", "entity_id", "entity_revision",
                    "operation_type", "is_tombstone", "schema_version", "payload",
                    "actor_user_id", "origin_device_id", "source_change_id", "occurred_at", "recorded_at",
                }
                if not isinstance(event, dict) or set(event) != required:
                    raise ReplicaIntegrityError(
                        "Delta event envelope has missing or unexpected fields."
                    )
                event_id = _uuid(event["id"], "event")
                revision = _positive_int(event["company_revision"], "company revision")
                entity_type = self._require_schema(
                    event["entity_type"], _positive_int(event["schema_version"], "schema version")
                )
                entity_id = _uuid(event["entity_id"], "entity")
                entity_revision = _positive_int(event["entity_revision"], "entity revision")
                operation = event["operation_type"]
                if not isinstance(operation, str) or operation not in {"create", "update", "delete"}:
                    raise ReplicaIntegrityError("Unsupported delta operation.")
                if not isinstance(event["is_tombstone"], bool) or event["is_tombstone"] != (operation == "delete"):
                    raise ReplicaIntegrityError("Delta tombstone flag contradicts its operation.")
                _uuid(event["actor_user_id"], "event actor")
                if event["origin_device_id"] is not None:
                    _uuid(event["origin_device_id"], "origin device")
                if event["source_change_id"] is not None:
                    _uuid(event["source_change_id"], "source change")
                _timestamp(event["occurred_at"], "occurred-at")
                _timestamp(event["recorded_at"], "recorded-at")
                if not isinstance(event["payload"], dict):
                    raise ReplicaIntegrityError("Delta payload must be a JSON object.")
                event_json = canonical_json(event)
                digest = hashlib.sha256(event_json.encode("utf-8")).hexdigest()
                if revision <= cursor:
                    prior_event = db.execute(
                        "SELECT event_id, event_sha256 FROM replica_event_journal WHERE company_revision = ?",
                        (revision,),
                    ).fetchone()
                    if prior_event is None or prior_event != (event_id, digest):
                        raise ReplicaIntegrityError("A replayed company revision is unknown or has different contents.")
                    continue
                if revision != cursor + 1:
                    raise ReplicaIntegrityError("Delta company revisions are not contiguous.")
                row = db.execute(
                    "SELECT schema_version, entity_revision, payload_json, is_tombstone FROM replica_entities WHERE entity_type = ? AND entity_id = ?",
                    (entity_type, entity_id),
                ).fetchone()
                if operation == "create":
                    if row is not None or entity_revision != 1:
                        raise ReplicaIntegrityError("Create event collides with an existing entity or revision.")
                    _validate_delivery(entity_type, event["schema_version"], event["payload"])
                    if event["payload"]["id"] != entity_id:
                        raise ReplicaIntegrityError("Create payload identity does not match its event envelope.")
                    payload = event["payload"]
                    tombstone = 0
                else:
                    if row is None or row[3] or row[0] != event["schema_version"]:
                        raise ReplicaIntegrityError("Update/delete event targets a missing, deleted, or incompatible entity.")
                    if entity_revision != row[1] + 1:
                        raise ReplicaIntegrityError("Entity revision is not contiguous.")
                    if operation == "update":
                        _validate_update(entity_type, event["schema_version"], event["payload"])
                        payload = json.loads(row[2])
                        payload.update(event["payload"])
                        _validate_delivery(entity_type, event["schema_version"], payload)
                        if payload["id"] != entity_id:
                            raise ReplicaIntegrityError("Updated payload identity does not match its event envelope.")
                        tombstone = 0
                    else:
                        delete_payload = event["payload"]
                        if delete_payload != {} and not (
                            set(delete_payload) == {"deleted"}
                            and delete_payload["deleted"] is True
                        ):
                            raise ReplicaIntegrityError(
                                "Delete event payload must be empty or contain only deleted=true."
                            )
                        payload = json.loads(row[2])
                        tombstone = 1
                db.execute(
                    "INSERT INTO replica_entities VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(entity_type, entity_id) DO UPDATE SET schema_version=excluded.schema_version, "
                    "entity_revision=excluded.entity_revision, payload_json=excluded.payload_json, is_tombstone=excluded.is_tombstone",
                    (entity_type, entity_id, event["schema_version"], entity_revision, canonical_json(payload), tombstone),
                )
                db.execute(
                    "INSERT INTO replica_event_journal VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (revision, event_id, entity_type, entity_id, entity_revision, operation,
                     event["schema_version"], digest, event_json),
                )
                cursor = revision
            db.execute(
                "UPDATE replica_metadata SET last_applied_company_revision = ? WHERE singleton = 1",
                (cursor,),
            )
            return cursor

    def mark_acknowledged(self, through_revision: int) -> int:
        through_revision = _positive_int(through_revision, "acknowledged revision", allow_zero=True)
        with self._transaction() as db:
            meta = db.execute(
                "SELECT last_applied_company_revision, last_acknowledged_company_revision, state FROM replica_metadata WHERE singleton = 1"
            ).fetchone()
            if meta is None or meta[2] != "ready":
                raise ReplicaIntegrityError("Replica is not ready to acknowledge deltas.")
            if through_revision < meta[1] or through_revision > meta[0]:
                raise ReplicaIntegrityError("Acknowledgement is outside the locally committed revision range.")
            db.execute(
                "UPDATE replica_metadata SET last_acknowledged_company_revision = ? WHERE singleton = 1",
                (through_revision,),
            )
            return through_revision

    def snapshot_metadata(self, snapshot_id: str) -> dict[str, Any] | None:
        snapshot_id = _uuid(snapshot_id, "snapshot")
        row = self._db.execute(
            "SELECT company_id, device_id, snapshot_revision, item_count, manifest_sha256, page_size, status FROM snapshot_staging WHERE snapshot_id = ?",
            (snapshot_id,),
        ).fetchone()
        if row is None:
            return None
        keys = ("company_id", "device_id", "snapshot_revision", "item_count",
                "manifest_sha256", "page_size", "status")
        return dict(zip(keys, row))

    def metadata(self) -> dict[str, Any] | None:
        row = self._db.execute(
            "SELECT company_id, device_id, active_snapshot_id, manifest_sha256, last_applied_company_revision, last_acknowledged_company_revision, state FROM replica_metadata WHERE singleton = 1"
        ).fetchone()
        if row is None:
            return None
        keys = ("company_id", "device_id", "active_snapshot_id", "manifest_sha256",
                "last_applied_company_revision", "last_acknowledged_company_revision", "state")
        return dict(zip(keys, row))

    def get_entity(self, entity_type: str, entity_id: str) -> dict[str, Any] | None:
        entity_type = str(entity_type).casefold()
        entity_id = _uuid(entity_id, "entity")
        row = self._db.execute(
            "SELECT schema_version, entity_revision, payload_json, is_tombstone FROM replica_entities WHERE entity_type = ? AND entity_id = ?",
            (entity_type, entity_id),
        ).fetchone()
        if row is None:
            return None
        return {
            "schema_version": row[0], "entity_revision": row[1],
            "payload": json.loads(row[2]), "is_tombstone": bool(row[3]),
        }
