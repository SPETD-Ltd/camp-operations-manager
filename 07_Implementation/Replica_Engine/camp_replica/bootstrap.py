"""Fail-closed first-run and normal-open orchestration for local replicas.

The bootstrapper composes the installation-record store, OS credential store,
process locks and SQLCipher store. Concrete platform adapters are injected so
this state machine can be tested independently of desktop-session services.
"""
from __future__ import annotations

import hmac
import math
import os
import stat
from pathlib import Path
from typing import Any, Callable, ContextManager, Mapping, Protocol
from uuid import UUID

from .store import EncryptionUnavailable, ReplicaIntegrityError, ReplicaStore


class ReplicaBootstrapError(RuntimeError):
    """Base class for replica bootstrap/open failures."""


class ReplicaRecoveryRequired(ReplicaBootstrapError):
    """Existing local data cannot be opened safely without recovery."""


class InstallationRecordLike(Protocol):
    installation_id: str
    key_version: int
    state: str


class InstallationRecordStoreLike(Protocol):
    def read(self, lock: object) -> InstallationRecordLike | None: ...

    def create_initializing_if_absent(
        self, lock: object, *, key_version: int = 1
    ) -> InstallationRecordLike: ...

    def mark_ready(
        self,
        lock: object,
        *,
        installation_id: str,
        key_version: int,
    ) -> InstallationRecordLike: ...


class ReplicaKeyStoreLike(Protocol):
    def get_key(self, installation_id: str, key_version: int = 1) -> bytes | None: ...

    def create_key_if_absent(
        self, installation_id: str, key_version: int = 1
    ) -> bytes: ...


LockFactory = Callable[..., ContextManager[Any]]
StoreOpener = Callable[..., ReplicaStore]


def _canonical_installation_id(value: object) -> str:
    if not isinstance(value, str):
        raise ReplicaIntegrityError("Installation record contains an invalid UUID.")
    try:
        canonical = str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ReplicaIntegrityError(
            "Installation record contains an invalid UUID."
        ) from exc
    if canonical != value:
        raise ReplicaIntegrityError(
            "Installation record contains a non-canonical UUID."
        )
    return canonical


def _positive_key_version(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ReplicaIntegrityError(
            "Installation record contains an invalid key version."
        )
    return value


class ReplicaBootstrapper:
    """Safely create or open one encrypted local replica installation.

    The bootstrap lock is retained while the UUID-scoped installation lock is
    held. This is intentional: first-run, ready-state updates and recovery
    decisions all follow one lock order, and the record store requires the
    bootstrap lock for every mutation. Both locks are released once the
    encrypted database connection has been established.
    """

    def __init__(
        self,
        *,
        application_data_directory: str | os.PathLike[str],
        database_path: str | os.PathLike[str],
        record_store: InstallationRecordStoreLike,
        key_store: ReplicaKeyStoreLike,
        bootstrap_lock_factory: LockFactory,
        installation_lock_factory: LockFactory,
        supported_schemas: Mapping[str, set[int] | frozenset[int]],
        lock_timeout: float | None = 30.0,
        initial_key_version: int = 1,
        store_opener: StoreOpener = ReplicaStore.open_encrypted,
    ) -> None:
        app_dir_raw = os.fspath(application_data_directory)
        db_path_raw = os.fspath(database_path)
        if not isinstance(app_dir_raw, str) or not app_dir_raw:
            raise ValueError("Application data directory must not be empty.")
        if not isinstance(db_path_raw, str) or not db_path_raw:
            raise ValueError("Replica database path must not be empty.")

        self.application_data_directory = Path(app_dir_raw)
        self.database_path = Path(db_path_raw)
        if not self.application_data_directory.is_absolute():
            raise ValueError("Application data directory must be absolute.")
        if not self.database_path.is_absolute():
            raise ValueError("Replica database path must be absolute.")
        if self.database_path.parent != self.application_data_directory:
            raise ValueError(
                "Replica database must be stored directly inside its application data directory."
            )
        record_directory = getattr(record_store, "directory", None)
        if (
            record_directory is not None
            and Path(record_directory) != self.application_data_directory
        ):
            raise ValueError(
                "Installation record store must use the same application data directory."
            )
        if not callable(bootstrap_lock_factory) or not callable(installation_lock_factory):
            raise ValueError("Both replica lock factories are required.")
        if not callable(store_opener):
            raise ValueError("A SQLCipher store opener is required.")
        if not isinstance(supported_schemas, Mapping) or not supported_schemas:
            raise ValueError("An explicit replica entity schema registry is required.")
        if isinstance(initial_key_version, bool) or not isinstance(initial_key_version, int) or initial_key_version < 1:
            raise ValueError("Initial key version must be a positive integer.")
        if lock_timeout is not None:
            if isinstance(lock_timeout, bool) or not isinstance(lock_timeout, (int, float)):
                raise ValueError("Lock timeout must be a finite non-negative number.")
            lock_timeout = float(lock_timeout)
            if not math.isfinite(lock_timeout) or lock_timeout < 0:
                raise ValueError("Lock timeout must be a finite non-negative number.")

        self.record_store = record_store
        self.key_store = key_store
        self.bootstrap_lock_factory = bootstrap_lock_factory
        self.installation_lock_factory = installation_lock_factory
        self.supported_schemas = supported_schemas
        self.lock_timeout = lock_timeout
        self.initial_key_version = initial_key_version
        self.store_opener = store_opener

    def _database_state(self) -> tuple[bool, int]:
        """Return (exists, size), rejecting unsafe path objects without following them."""
        try:
            file_stat = self.database_path.lstat()
        except FileNotFoundError:
            return False, 0
        except OSError as exc:
            raise ReplicaBootstrapError(
                "The local replica database path could not be inspected safely."
            ) from exc

        if not stat.S_ISREG(file_stat.st_mode):
            raise ReplicaIntegrityError(
                "The local replica database path is not a regular file."
            )
        if os.name == "posix":
            if file_stat.st_uid != os.getuid() or file_stat.st_nlink != 1:
                raise ReplicaIntegrityError(
                    "The local replica database ownership or link count is unsafe."
                )
        return True, file_stat.st_size

    @staticmethod
    def _validate_record(record: InstallationRecordLike) -> tuple[str, int, str]:
        try:
            installation_id = _canonical_installation_id(record.installation_id)
            key_version = _positive_key_version(record.key_version)
            state = record.state
        except AttributeError as exc:
            raise ReplicaIntegrityError(
                "The installation record is missing required fields."
            ) from exc
        if not isinstance(state, str) or state not in {"initializing", "ready"}:
            raise ReplicaIntegrityError(
                "The installation record contains an unsupported lifecycle state."
            )
        return installation_id, key_version, state

    @staticmethod
    def _validate_key(key: object) -> bytes:
        if not isinstance(key, bytes) or len(key) != 32:
            raise EncryptionUnavailable(
                "The credential store did not return a valid 32-byte SQLCipher key."
            )
        return key

    @staticmethod
    def _close_quietly(store: object) -> None:
        close = getattr(store, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                # Preserve the primary integrity/bootstrap error.
                pass

    def open_or_initialize(self) -> ReplicaStore:
        """Open the existing replica or complete a safe first-run bootstrap."""
        with self.bootstrap_lock_factory(
            self.application_data_directory,
            timeout=self.lock_timeout,
        ) as bootstrap_lock:
            record = self.record_store.read(bootstrap_lock)
            database_exists, database_size = self._database_state()

            if record is None:
                if database_exists:
                    raise ReplicaRecoveryRequired(
                        "A database exists without its installation record. Restore or explicitly recover it; do not create a new key."
                    )
                # An initialization marker is authenticated by the old
                # installation key. Without the installation record there is
                # no trustworthy identity/key-version context with which to
                # verify it. Do not mistake this orphaned lifecycle artifact
                # for a fresh installation or create another credential.
                marker_path = self.database_path.with_name(
                    self.database_path.name + ".initializing"
                )
                try:
                    marker_path.lstat()
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    raise ReplicaRecoveryRequired(
                        "The first-run marker path cannot be inspected safely; explicit recovery is required."
                    ) from exc
                else:
                    raise ReplicaRecoveryRequired(
                        "A first-run marker exists without its installation record and database. Explicit recovery is required; a new installation key will not be created."
                    )
                record = self.record_store.create_initializing_if_absent(
                    bootstrap_lock,
                    key_version=self.initial_key_version,
                )

            installation_id, key_version, state = self._validate_record(record)

            with self.installation_lock_factory(
                self.application_data_directory,
                installation_id,
                timeout=self.lock_timeout,
            ):
                # Recheck after both locks are held. A file appearing after
                # first-run inspection must never be treated as an empty start.
                database_exists, database_size = self._database_state()

                if state == "ready":
                    if not database_exists or database_size == 0:
                        raise ReplicaRecoveryRequired(
                            "A ready installation has no usable database file. Restore or recover it; do not create a replacement database."
                        )

                key = self.key_store.get_key(installation_id, key_version)
                if key is None:
                    if state == "ready" or database_exists:
                        raise ReplicaRecoveryRequired(
                            "The existing installation database has no matching credential-store key. Recovery is required; a replacement key will not be generated."
                        )
                    # A marker is published only after the original key has
                    # been persisted and read back. If it survives while the
                    # credential item is missing, creating a replacement key
                    # would strand the marker and conceal credential loss.
                    marker_path = self.database_path.with_name(
                        self.database_path.name + ".initializing"
                    )
                    try:
                        marker_path.lstat()
                    except FileNotFoundError:
                        pass
                    except OSError as exc:
                        raise ReplicaRecoveryRequired(
                            "The first-run marker cannot be inspected safely; a replacement key will not be created."
                        ) from exc
                    else:
                        raise ReplicaRecoveryRequired(
                            "A first-run marker exists but its matching credential-store key is missing. Explicit recovery is required; a replacement key will not be created."
                        )
                    # A new key is safe only while the installation is still
                    # initializing, the database is absent, and no marker
                    # proves that a key had already been persisted.
                    key = self._validate_key(
                        self.key_store.create_key_if_absent(
                            installation_id,
                            key_version,
                        )
                    )
                    persisted_key = self.key_store.get_key(
                        installation_id,
                        key_version,
                    )
                    if persisted_key is None or not hmac.compare_digest(
                        key,
                        self._validate_key(persisted_key),
                    ):
                        raise ReplicaIntegrityError(
                            "The newly created credential-store key could not be verified by read-back."
                        )
                key = self._validate_key(key)

                store = self.store_opener(
                    self.database_path,
                    key=key,
                    installation_id=installation_id,
                    key_version=key_version,
                    supported_schemas=self.supported_schemas,
                )
                if (
                    getattr(store, "encrypted", False) is not True
                    or getattr(store, "installation_id", None) != installation_id
                    or getattr(store, "key_version", None) != key_version
                ):
                    self._close_quietly(store)
                    raise ReplicaIntegrityError(
                        "The opened local database did not confirm the expected encrypted installation identity."
                    )

                if state == "initializing":
                    try:
                        ready_record = self.record_store.mark_ready(
                            bootstrap_lock,
                            installation_id=installation_id,
                            key_version=key_version,
                        )
                        ready_id, ready_version, ready_state = self._validate_record(
                            ready_record
                        )
                        if (
                            ready_state != "ready"
                            or ready_id != installation_id
                            or ready_version != key_version
                        ):
                            raise ReplicaIntegrityError(
                                "The installation record did not enter the expected ready identity/version after database verification."
                            )
                    except Exception:
                        self._close_quietly(store)
                        raise

                return store
