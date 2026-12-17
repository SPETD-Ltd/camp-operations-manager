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

from .payload_validation import (
    PayloadValidationError,
    validate_delivery_payload,
    validate_update_payload,
)
from .cross_document_validation import (
    CrossDocumentValidationError,
    validate_stock_return_documents,
    validate_stock_transfer_documents,
    validate_tool_custody_events,
    validate_container_reclassification_documents,
    validate_receipt_count_adjustment_documents,
    validate_stock_request_issue_documents,
    validate_transfer_discrepancy_documents,
    validate_task_relationship_documents,
)
from .reference_index import (
    ReferenceIndexError,
    rebuild_reference_index,
    reference_status_counts as _reference_status_counts,
    update_reference_index,
)


SNAPSHOT_MAX_ITEMS = 100_000
SNAPSHOT_MAX_PAGE_SIZE = 500
SNAPSHOT_MAX_BYTES = 64 * 1024 * 1024
SQLITE_INTEGER_MAX = (1 << 63) - 1
_fstat = os.fstat


def _secure_database_file(path: Path) -> None:
    """Create or validate the database file without following symlinks."""
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError:
        raise EncryptionUnavailable(
            "Could not securely prepare the encrypted replica database file."
        ) from None

    try:
        try:
            metadata = _fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
                raise EncryptionUnavailable(
                    "The encrypted replica database path must be a regular, unaliased file."
                )
            os.fchmod(descriptor, 0o600)
        except EncryptionUnavailable:
            raise
        except OSError:
            raise EncryptionUnavailable(
                "Could not secure the encrypted replica database file permissions."
            ) from None
    finally:
        # Descriptor closure is cleanup. It must not replace the sanitised
        # inspection/permission error or a successful secure-open result.
        try:
            os.close(descriptor)
        except OSError:
            pass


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


def _validated_snapshot_items(rows: Sequence[Sequence[Any]], expected_count: int) -> list[dict[str, Any]]:
    """Validate stored snapshot envelopes and their denormalized SQL projections."""
    if (
        len(rows) != expected_count
        or [row[0] for row in rows] != list(range(expected_count))
    ):
        raise ReplicaIntegrityError(
            "Snapshot item count or ordinal sequence failed integrity verification."
        )
    items: list[dict[str, Any]] = []
    required_fields = {
        "ordinal", "entity_type", "schema_version", "entity_revision",
        "entity_id", "payload",
    }
    try:
        for row in rows:
            ordinal, entity_type, entity_id, schema_version, entity_revision, payload_json, item_json = row
            if not isinstance(payload_json, str) or not isinstance(item_json, str):
                raise ValueError("Stored snapshot JSON columns must be text.")
            item = json.loads(item_json)
            payload = json.loads(payload_json)
            if (
                not isinstance(item, dict)
                or set(item) != required_fields
                or not isinstance(payload, dict)
                or canonical_json(item) != item_json
                or canonical_json(payload) != payload_json
                or type(item.get("ordinal")) is not int
                or item["ordinal"] != ordinal
                or item.get("entity_type") != entity_type
                or item.get("entity_id") != entity_id
                or type(item.get("schema_version")) is not int
                or item["schema_version"] != schema_version
                or type(item.get("entity_revision")) is not int
                or item["entity_revision"] != entity_revision
                or item.get("payload") != payload
            ):
                raise ValueError("Stored snapshot item fields disagree.")
            items.append(item)
    except (TypeError, ValueError, UnicodeError, ReplicaIntegrityError):
        raise ReplicaIntegrityError(
            "Snapshot item contents failed integrity verification."
        ) from None
    return items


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
    if value < (0 if allow_zero else 1) or value > SQLITE_INTEGER_MAX:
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
    ) -> None:
        self._db = connection
        database_rows = self._db.execute("PRAGMA database_list").fetchall()
        main_database = next((row[2] for row in database_rows if row[1] == "main"), "")
        self._database_path = str(Path(main_database).resolve()) if main_database else None
        self._encrypted = encrypted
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
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
    ) -> "ReplicaStore":
        """Open SQLCipher only; never silently fall back to plaintext SQLite.

        ``key`` must be a random 32-byte key obtained from the OS credential
        store. This class does not generate, persist, or derive that key.
        """
        if not isinstance(key, bytes) or len(key) != 32:
            raise EncryptionUnavailable("The replica encryption key must be 32 random bytes.")
        try:
            from sqlcipher3 import dbapi2 as sqlcipher  # type: ignore[import-not-found]
        except ImportError as exc:
            raise EncryptionUnavailable(
                "SQLCipher is not installed. Refusing to create an unencrypted replica."
            ) from exc
        db_path = Path(path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _secure_database_file(db_path)
        connection = sqlcipher.connect(str(db_path), isolation_level=None)
        try:
            connection.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            version_row = connection.execute("PRAGMA cipher_version").fetchone()
            if not version_row or not version_row[0]:
                raise EncryptionUnavailable("The SQLite driver does not expose SQLCipher encryption.")
            # Force key validation before schema creation or other writes.
            try:
                connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            except Exception:
                # SQLCipher's low-level error can include database paths or
                # driver details. Surface a stable, actionable unlock failure.
                raise EncryptionUnavailable(
                    "Could not unlock the encrypted replica database. "
                    "Verify its OS-stored key or restore the matching backup."
                ) from None
            connection.execute("PRAGMA journal_mode = WAL").fetchone()
            return cls(connection, supported_schemas=supported_schemas, encrypted=True)
        except Exception:
            # Connection cleanup must not replace the original open, unlock,
            # schema, or integrity failure.
            try:
                connection.close()
            except Exception:
                pass
            raise

    @classmethod
    def from_connection_for_tests(
        cls,
        connection: sqlite3.Connection,
        *,
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
    ) -> "ReplicaStore":
        """Inject an ordinary SQLite connection for tests only."""
        return cls(connection, supported_schemas=supported_schemas, encrypted=False)

    @property
    def database_path(self) -> str | None:
        """Absolute path of the main database, or None for an in-memory store."""
        return self._database_path

    @property
    def encrypted(self) -> bool:
        return self._encrypted

    def _initialise(self) -> None:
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
                total_bytes INTEGER NOT NULL DEFAULT 0 CHECK (total_bytes >= 0),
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
            CREATE TABLE IF NOT EXISTS replica_reference_targets (
                target_entity_type TEXT NOT NULL,
                target_id TEXT NOT NULL,
                target_path TEXT NOT NULL,
                root_entity_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                item_id TEXT,
                PRIMARY KEY (target_entity_type, target_id, target_path)
            );
            CREATE INDEX IF NOT EXISTS ix_replica_reference_target_root
                ON replica_reference_targets (target_entity_type, root_entity_id);
            CREATE TABLE IF NOT EXISTS replica_reference_links (
                source_entity_type TEXT NOT NULL,
                source_entity_id TEXT NOT NULL,
                source_path TEXT NOT NULL,
                source_occurrence_id TEXT NOT NULL,
                target_entity_type TEXT NOT NULL,
                target_id TEXT NOT NULL,
                target_path TEXT NOT NULL,
                company_id TEXT NOT NULL,
                expected_item_id TEXT,
                scope_key TEXT NOT NULL CHECK (scope_key IN ('company', 'company_item')),
                target_visibility TEXT NOT NULL CHECK (target_visibility IN ('required', 'may_be_withheld', 'external')),
                status TEXT NOT NULL CHECK (status IN ('resolved', 'pending', 'external')),
                PRIMARY KEY (source_entity_type, source_entity_id, source_path, source_occurrence_id)
            );
            CREATE INDEX IF NOT EXISTS ix_replica_reference_pending_target
                ON replica_reference_links (target_entity_type, target_id, target_path, status);
            CREATE INDEX IF NOT EXISTS ix_replica_reference_source
                ON replica_reference_links (source_entity_type, source_entity_id);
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
        self._upgrade_local_schema()

    def _upgrade_local_schema(self) -> None:
        """Version and transactionally rebuild derived indexes for older stores.

        Reference indexes are derived from active entity projections. A store
        created before those indexes existed must not resume delta sync with
        empty derived tables.
        """
        current_version = 2
        version = self._db.execute("PRAGMA user_version").fetchone()[0]
        if version > current_version:
            raise UnsupportedSchemaError(
                f"Local replica schema version {version} is newer than supported version {current_version}."
            )
        if version == current_version:
            return

        with self._transaction() as db:
            staging_columns = {
                row[1] for row in db.execute("PRAGMA table_info(snapshot_staging)").fetchall()
            }
            if "total_bytes" not in staging_columns:
                db.execute(
                    "ALTER TABLE snapshot_staging ADD COLUMN total_bytes "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (total_bytes >= 0)"
                )
                staged_ids = db.execute(
                    "SELECT snapshot_id FROM snapshot_staging"
                ).fetchall()
                for (staged_id,) in staged_ids:
                    staged_items = db.execute(
                        "SELECT item_json FROM snapshot_staging_items "
                        "WHERE snapshot_id = ? ORDER BY ordinal",
                        (staged_id,),
                    ).fetchall()
                    stored_bytes = sum(
                        len(item_json.encode("utf-8")) for (item_json,) in staged_items
                    )
                    db.execute(
                        "UPDATE snapshot_staging SET total_bytes = ? WHERE snapshot_id = ?",
                        (stored_bytes, staged_id),
                    )
            rows = db.execute(
                "SELECT entity_type, entity_id, payload_json "
                "FROM replica_entities WHERE is_tombstone = 0 "
                "ORDER BY entity_type, entity_id"
            ).fetchall()
            entities: list[tuple[str, str, dict[str, Any]]] = []
            for entity_type, entity_id, payload_json in rows:
                try:
                    payload = json.loads(payload_json)
                except (TypeError, ValueError) as exc:
                    raise ReplicaIntegrityError(
                        f"Cannot upgrade local replica: {entity_type} {entity_id} has invalid stored JSON."
                    ) from exc
                if not isinstance(payload, dict):
                    raise ReplicaIntegrityError(
                        f"Cannot upgrade local replica: {entity_type} {entity_id} is not a JSON object."
                    )
                entities.append((entity_type, entity_id, payload))
            try:
                rebuild_reference_index(db, entities)
                validate_stock_return_documents(db)
                validate_stock_transfer_documents(db)
                validate_tool_custody_events(db)
                validate_container_reclassification_documents(db)
                validate_receipt_count_adjustment_documents(db)
                validate_stock_request_issue_documents(db)
                validate_transfer_discrepancy_documents(db)
                validate_task_relationship_documents(db)
            except (ReferenceIndexError, CrossDocumentValidationError) as exc:
                raise ReplicaIntegrityError(
                    f"Cannot upgrade local replica reference index: {exc}. "
                    "A fresh complete snapshot is required before delta sync can resume."
                ) from exc
            db.execute(f"PRAGMA user_version = {current_version}")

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
                    try:
                        inner.db.commit()
                    except BaseException:
                        # A failed commit (for example, disk-full or I/O failure)
                        # must not leave a live transaction on a reusable connection.
                        try:
                            inner.db.rollback()
                        except BaseException:
                            # Preserve the original commit failure for the caller.
                            pass
                        raise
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
        if item_count > SNAPSHOT_MAX_ITEMS:
            raise ReplicaIntegrityError("Snapshot exceeds the supported item-count limit.")
        if page_size > SNAPSHOT_MAX_PAGE_SIZE:
            raise ReplicaIntegrityError("Snapshot page size exceeds the supported maximum.")
        if not isinstance(manifest_digest, str) or not re.fullmatch(
            r"[a-f0-9]{64}", manifest_digest
        ):
            raise ReplicaIntegrityError("Invalid snapshot manifest digest.")
        with self._transaction() as db:
            existing = db.execute(
                "SELECT company_id, device_id, snapshot_revision, item_count, manifest_sha256, page_size, status, total_bytes FROM snapshot_staging WHERE snapshot_id = ?",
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
                "INSERT INTO snapshot_staging "
                "(snapshot_id, company_id, device_id, snapshot_revision, item_count, "
                "manifest_sha256, page_size, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 'receiving')",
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
        snapshot_revision = _positive_int(
            snapshot_revision, "snapshot revision", allow_zero=True
        )
        item_count = _positive_int(item_count, "snapshot item count", allow_zero=True)
        if not isinstance(manifest_digest, str) or not re.fullmatch(
            r"[a-f0-9]{64}", manifest_digest
        ):
            raise ReplicaIntegrityError("Invalid snapshot page manifest digest.")
        if offset % page_size:
            raise ReplicaIntegrityError("Snapshot page offset is not aligned to its fixed page size.")
        if not isinstance(items, Sequence) or isinstance(items, (str, bytes)):
            raise ReplicaIntegrityError("Snapshot page items must be a sequence.")
        with self._transaction() as db:
            stage = db.execute(
                "SELECT snapshot_revision, item_count, manifest_sha256, page_size, status, total_bytes "
                "FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            if stage is None or stage[4] != "receiving":
                raise ReplicaIntegrityError("Snapshot is not in a receiving state.")
            if (snapshot_revision, item_count, manifest_digest) != (stage[0], stage[1], stage[2]):
                raise ReplicaIntegrityError("Snapshot page metadata does not match the staged manifest.")
            stage_company_id = db.execute(
                "SELECT company_id FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()[0]
            expected_count = min(page_size, max(stage[1] - offset, 0))
            if page_size != stage[3] or expected_count == 0 or len(items) != expected_count:
                raise ReplicaIntegrityError("Snapshot page size or item count is invalid.")
            canonical_items: list[dict[str, Any]] = []
            current_count = db.execute(
                "SELECT COUNT(*) FROM snapshot_staging_items WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()[0]
            added_bytes = 0
            added_count = 0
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
                if item["payload"].get("company_id") != stage_company_id:
                    raise ReplicaIntegrityError(
                        "Snapshot payload company does not match its staged company."
                    )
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
                    item_size_bytes = len(item_json.encode("utf-8"))
                    projected_count = current_count + added_count + 1
                    projected_bytes = stage[5] + added_bytes + item_size_bytes
                    projected_manifest_bytes = (
                        projected_bytes + 2 + max(projected_count - 1, 0)
                    )
                    if projected_manifest_bytes > SNAPSHOT_MAX_BYTES:
                        raise ReplicaIntegrityError(
                            "Snapshot exceeds the supported total byte-size limit."
                        )
                    db.execute(
                        "INSERT INTO snapshot_staging_items VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (snapshot_id, ordinal, entity_type, entity_id, item["schema_version"],
                         entity_revision, payload_json, item_json),
                    )
                    added_bytes += item_size_bytes
                    added_count += 1
            if added_bytes:
                db.execute(
                    "UPDATE snapshot_staging SET total_bytes = total_bytes + ? "
                    "WHERE snapshot_id = ?",
                    (added_bytes, snapshot_id),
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

    def abort_snapshot(self, snapshot_id: str) -> bool:
        """Discard an incomplete staged snapshot; installed snapshots cannot be aborted.

        Returns False when the snapshot is already absent, making cancellation
        safe to retry after a lost acknowledgement.
        """
        snapshot_id = _uuid(snapshot_id, "snapshot")
        with self._transaction() as db:
            row = db.execute(
                "SELECT status FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            if row is None:
                return False
            if row[0] != "receiving":
                raise ReplicaIntegrityError("An installed snapshot cannot be aborted.")
            db.execute(
                "DELETE FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            )
            return True

    def install_snapshot(self, snapshot_id: str) -> int:
        snapshot_id = _uuid(snapshot_id, "snapshot")
        with self._transaction() as db:
            stage = db.execute(
                "SELECT company_id, device_id, snapshot_revision, item_count, manifest_sha256, page_size, status, total_bytes FROM snapshot_staging WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()
            if stage is None:
                raise ReplicaIntegrityError("Snapshot staging record does not exist.")
            company_id, device_id, revision, count, expected_digest, page_size, status, staged_item_bytes = stage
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
                "SELECT ordinal, entity_type, entity_id, schema_version, entity_revision, "
                "payload_json, item_json FROM snapshot_staging_items "
                "WHERE snapshot_id = ? ORDER BY ordinal",
                (snapshot_id,),
            ).fetchall()
            items = _validated_snapshot_items(rows, count)
            stored_item_bytes = sum(len(row[6].encode("utf-8")) for row in rows)
            manifest_bytes = stored_item_bytes + 2 + max(count - 1, 0)
            if staged_item_bytes != stored_item_bytes:
                raise ReplicaIntegrityError("Snapshot staged byte counter does not match its stored items.")
            if manifest_bytes > SNAPSHOT_MAX_BYTES:
                raise ReplicaIntegrityError("Snapshot exceeds the supported total byte-size limit.")
            page_rows = db.execute(
                "SELECT page_offset, item_count, page_sha256 "
                "FROM snapshot_staging_pages WHERE snapshot_id = ? ORDER BY page_offset",
                (snapshot_id,),
            ).fetchall()
            for page_offset, recorded_count, recorded_digest in page_rows:
                page_items = items[page_offset:page_offset + page_size]
                page_digest = hashlib.sha256(
                    canonical_json(page_items).encode("utf-8")
                ).hexdigest()
                if recorded_count != len(page_items) or recorded_digest != page_digest:
                    raise ReplicaIntegrityError(
                        "Snapshot page metadata or SHA-256 verification failed."
                    )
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
            try:
                rebuild_reference_index(
                    db,
                    (
                        (item["entity_type"], item["entity_id"], item["payload"])
                        for item in items
                    ),
                )
                validate_stock_return_documents(db)
                validate_stock_transfer_documents(db)
                validate_tool_custody_events(db)
                validate_container_reclassification_documents(db)
                validate_receipt_count_adjustment_documents(db)
                validate_stock_request_issue_documents(db)
                validate_transfer_discrepancy_documents(db)
                validate_task_relationship_documents(db)
            except (ReferenceIndexError, CrossDocumentValidationError) as exc:
                raise ReplicaIntegrityError(
                    f"Snapshot reference integrity validation failed: {exc}"
                ) from exc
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
                if event["actor_user_id"] is not None:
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
                if payload.get("company_id") != company_id:
                    raise ReplicaIntegrityError(
                        "Delta payload company does not match the active replica."
                    )
                db.execute(
                    "INSERT INTO replica_entities VALUES (?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(entity_type, entity_id) DO UPDATE SET schema_version=excluded.schema_version, "
                    "entity_revision=excluded.entity_revision, payload_json=excluded.payload_json, is_tombstone=excluded.is_tombstone",
                    (entity_type, entity_id, event["schema_version"], entity_revision, canonical_json(payload), tombstone),
                )
                try:
                    update_reference_index(
                        db,
                        entity_type=entity_type,
                        entity_id=entity_id,
                        payload=None if tombstone else payload,
                    )
                except ReferenceIndexError as exc:
                    raise ReplicaIntegrityError(
                        f"Invalid {entity_type} reference relationships: {exc}"
                    ) from exc
                try:
                    validate_stock_return_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_stock_transfer_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_tool_custody_events(
                        db, changed_entity_type=entity_type
                    )
                    validate_container_reclassification_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_receipt_count_adjustment_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_stock_request_issue_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_transfer_discrepancy_documents(
                        db, changed_entity_type=entity_type
                    )
                    validate_task_relationship_documents(
                        db, changed_entity_type=entity_type
                    )
                except CrossDocumentValidationError as exc:
                    raise ReplicaIntegrityError(
                        f"Invalid cross-document relationships: {exc}"
                    ) from exc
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

    def list_receiving_snapshots(self) -> list[dict[str, Any]]:
        """List resumable receiving stages without exposing staged entity payloads.

        The transport can rediscover server-issued snapshot IDs after a process
        restart, match the immutable manifest metadata, and request only pages
        whose offsets are absent from the returned progress list.
        """
        rows = self._db.execute(
            "SELECT snapshot_id, company_id, device_id, snapshot_revision, "
            "item_count, manifest_sha256, page_size, total_bytes "
            "FROM snapshot_staging WHERE status = 'receiving' ORDER BY snapshot_id"
        ).fetchall()
        snapshots: list[dict[str, Any]] = []
        for row in rows:
            snapshot_id = row[0]
            page_rows = self._db.execute(
                "SELECT page_offset, item_count FROM snapshot_staging_pages "
                "WHERE snapshot_id = ? ORDER BY page_offset",
                (snapshot_id,),
            ).fetchall()
            actual_item_bytes = self._db.execute(
                "SELECT COALESCE(SUM(length(CAST(item_json AS BLOB))), 0) "
                "FROM snapshot_staging_items WHERE snapshot_id = ?",
                (snapshot_id,),
            ).fetchone()[0]
            if actual_item_bytes != row[7]:
                raise ReplicaIntegrityError(
                    "Snapshot staged byte counter does not match its stored items."
                )
            manifest_bytes = actual_item_bytes + 2 + max(row[4] - 1, 0)
            if manifest_bytes > SNAPSHOT_MAX_BYTES:
                raise ReplicaIntegrityError(
                    "Snapshot exceeds the supported total byte-size limit."
                )
            snapshots.append({
                "snapshot_id": snapshot_id,
                "company_id": row[1],
                "device_id": row[2],
                "snapshot_revision": row[3],
                "item_count": row[4],
                "manifest_sha256": row[5],
                "page_size": row[6],
                "total_bytes": row[7],
                "received_page_offsets": [page[0] for page in page_rows],
                "received_item_count": sum(page[1] for page in page_rows),
            })
        return snapshots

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

    def reference_status_counts(self) -> dict[str, int]:
        """Return resolved, pending (scope-withheld/awaiting), and external link counts."""
        return _reference_status_counts(self._db)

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
