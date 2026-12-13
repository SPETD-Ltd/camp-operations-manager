"""Atomic, non-secret installation identity record for a GM local replica.

The record is stored separately from the encrypted database and contains no
credential material. All read/create/update operations require the caller to
hold the directory-wide ReplicaBootstrapLock.
"""
from __future__ import annotations

import errno
import json
import os
import stat
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from .locking import ReplicaBootstrapLock


_RECORD_FILENAME = "replica-installation.json"
_MAX_RECORD_BYTES = 4096
_STATES = frozenset({"initializing", "ready"})


class InstallationRecordError(RuntimeError):
    """Base class for installation-record failures."""


class InstallationRecordIntegrityError(InstallationRecordError):
    """The installation record is missing, unsafe, malformed or inconsistent."""


@dataclass(frozen=True, slots=True)
class InstallationRecord:
    installation_id: str
    key_version: int
    state: Literal["initializing", "ready"]
    created_at: str
    updated_at: str
    format_version: int = 1

    def as_dict(self) -> dict[str, object]:
        return {
            "format_version": self.format_version,
            "installation_id": self.installation_id,
            "key_version": self.key_version,
            "state": self.state,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


def _canonical_uuid(value: object) -> str:
    if not isinstance(value, str):
        raise InstallationRecordIntegrityError(
            "Installation record contains an invalid installation UUID."
        )
    try:
        parsed = str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise InstallationRecordIntegrityError(
            "Installation record contains an invalid installation UUID."
        ) from exc
    if parsed != value:
        raise InstallationRecordIntegrityError(
            "Installation record contains a non-canonical installation UUID."
        )
    return parsed


def _timestamp(value: object, field: str) -> datetime:
    if not isinstance(value, str):
        raise InstallationRecordIntegrityError(
            f"Installation record contains an invalid {field} timestamp."
        )
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InstallationRecordIntegrityError(
            f"Installation record contains an invalid {field} timestamp."
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise InstallationRecordIntegrityError(
            f"Installation record {field} timestamp must include a timezone."
        )
    return parsed


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key.")
        result[key] = value
    return result


def _parse_record(value: object) -> InstallationRecord:
    expected = {
        "format_version",
        "installation_id",
        "key_version",
        "state",
        "created_at",
        "updated_at",
    }
    if not isinstance(value, dict) or set(value) != expected:
        raise InstallationRecordIntegrityError(
            "Installation record fields do not match the supported format."
        )

    format_version = value["format_version"]
    key_version = value["key_version"]
    state = value["state"]
    if (
        isinstance(format_version, bool)
        or not isinstance(format_version, int)
        or format_version != 1
    ):
        raise InstallationRecordIntegrityError(
            "Installation record format version is unsupported."
        )
    if isinstance(key_version, bool) or not isinstance(key_version, int) or key_version < 1:
        raise InstallationRecordIntegrityError(
            "Installation record key version is invalid."
        )
    if not isinstance(state, str) or state not in _STATES:
        raise InstallationRecordIntegrityError(
            "Installation record state is invalid."
        )

    installation_id = _canonical_uuid(value["installation_id"])
    created = _timestamp(value["created_at"], "created")
    updated = _timestamp(value["updated_at"], "updated")
    if updated < created:
        raise InstallationRecordIntegrityError(
            "Installation record update time precedes its creation time."
        )

    return InstallationRecord(
        installation_id=installation_id,
        key_version=key_version,
        state=state,  # type: ignore[arg-type]
        created_at=created.isoformat(timespec="seconds"),
        updated_at=updated.isoformat(timespec="seconds"),
        format_version=format_version,
    )


class InstallationRecordStore:
    """Read and atomically update a non-secret installation record."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        raw_directory = os.fspath(directory)
        if not isinstance(raw_directory, str) or not raw_directory:
            raise ValueError("Installation record directory must not be empty.")
        self.directory = Path(raw_directory)
        if not self.directory.is_absolute():
            raise ValueError("Installation record directory must be an absolute path.")
        self.path = self.directory / _RECORD_FILENAME

    def _require_bootstrap_lock(self, lock: ReplicaBootstrapLock) -> None:
        if not isinstance(lock, ReplicaBootstrapLock) or not lock.locked:
            raise InstallationRecordError(
                "The replica bootstrap lock must be held for installation-record operations."
            )
        if os.path.abspath(lock.directory) != os.path.abspath(self.directory):
            raise InstallationRecordError(
                "The bootstrap lock belongs to a different application-data directory."
            )

    def read(self, lock: ReplicaBootstrapLock) -> InstallationRecord | None:
        self._require_bootstrap_lock(lock)
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        # Avoid blocking if an attacker or damaged filesystem replaces the
        # expected record with a FIFO; fstat below will reject non-regular files.
        flags |= getattr(os, "O_NONBLOCK", 0)
        try:
            fd = os.open(self.path, flags)
        except FileNotFoundError:
            return None
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise InstallationRecordIntegrityError(
                    "The installation record must not be a symbolic link."
                ) from exc
            raise InstallationRecordError(
                "The installation record could not be opened safely."
            ) from exc

        try:
            file_stat = os.fstat(fd)
            if not stat.S_ISREG(file_stat.st_mode):
                raise InstallationRecordIntegrityError(
                    "The installation record is not a regular file."
                )
            if file_stat.st_uid != os.getuid() or file_stat.st_nlink != 1:
                raise InstallationRecordIntegrityError(
                    "The installation record ownership or link count is unsafe."
                )
            if stat.S_IMODE(file_stat.st_mode) & 0o077:
                try:
                    os.fchmod(fd, 0o600)
                except OSError as exc:
                    raise InstallationRecordError(
                        "The installation record permissions could not be secured."
                    ) from exc
            if file_stat.st_size < 1 or file_stat.st_size > _MAX_RECORD_BYTES:
                raise InstallationRecordIntegrityError(
                    "The installation record has an invalid file size."
                )

            chunks: list[bytes] = []
            remaining = _MAX_RECORD_BYTES + 1
            while remaining > 0:
                chunk = os.read(fd, min(remaining, 1024))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            if len(raw) > _MAX_RECORD_BYTES:
                raise InstallationRecordIntegrityError(
                    "The installation record exceeds the supported size limit."
                )
        finally:
            os.close(fd)

        try:
            decoded = raw.decode("utf-8")
            parsed = json.loads(decoded, object_pairs_hook=_unique_object)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise InstallationRecordIntegrityError(
                "The installation record is not valid UTF-8 JSON."
            ) from exc
        return _parse_record(parsed)

    def create_initializing_if_absent(
        self,
        lock: ReplicaBootstrapLock,
        *,
        key_version: int = 1,
    ) -> InstallationRecord:
        self._require_bootstrap_lock(lock)
        if isinstance(key_version, bool) or not isinstance(key_version, int) or key_version < 1:
            raise ValueError("Key version must be a positive integer.")

        existing = self.read(lock)
        if existing is not None:
            return existing

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        record = InstallationRecord(
            installation_id=str(uuid.uuid4()),
            key_version=key_version,
            state="initializing",
            created_at=now,
            updated_at=now,
        )
        self._write_atomic(record, create_only=True)
        return record

    def mark_ready(
        self,
        lock: ReplicaBootstrapLock,
        *,
        installation_id: str,
        key_version: int,
    ) -> InstallationRecord:
        self._require_bootstrap_lock(lock)
        current = self.read(lock)
        if current is None:
            raise InstallationRecordIntegrityError(
                "Cannot mark an installation ready before its record exists."
            )
        if current.installation_id != _canonical_uuid(installation_id):
            raise InstallationRecordIntegrityError(
                "Installation record identity does not match the requested installation."
            )
        if (
            isinstance(key_version, bool)
            or not isinstance(key_version, int)
            or current.key_version != key_version
        ):
            raise InstallationRecordIntegrityError(
                "Installation record key version does not match the requested version."
            )
        if current.state == "ready":
            return current

        updated = InstallationRecord(
            installation_id=current.installation_id,
            key_version=current.key_version,
            state="ready",
            created_at=current.created_at,
            updated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self._write_atomic(updated, create_only=False)
        return updated

    def _write_atomic(
        self,
        record: InstallationRecord,
        *,
        create_only: bool,
    ) -> None:
        payload = json.dumps(
            record.as_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        if len(payload) > _MAX_RECORD_BYTES:
            raise InstallationRecordIntegrityError(
                "The installation record exceeds the supported size limit."
            )

        temporary_path = self.directory / (
            f".{_RECORD_FILENAME}.{uuid.uuid4().hex}.tmp"
        )
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        flags |= getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        fd: int | None = None
        try:
            fd = os.open(temporary_path, flags, 0o600)
            try:
                os.fchmod(fd, 0o600)
                view = memoryview(payload)
                while view:
                    written = os.write(fd, view)
                    if written <= 0:
                        raise OSError("Short write while persisting installation record.")
                    view = view[written:]
                os.fsync(fd)
            finally:
                os.close(fd)
                fd = None

            if create_only:
                # A pre-check followed by os.replace() is not create-only:
                # another process could create the destination between them
                # and have its record silently overwritten. A same-filesystem
                # hard link is an atomic no-replace operation on POSIX.
                try:
                    os.link(temporary_path, self.path, follow_symlinks=False)
                except FileExistsError as exc:
                    raise InstallationRecordIntegrityError(
                        "An installation record appeared during first-run creation."
                    ) from exc
                temporary_path.unlink()
            else:
                os.replace(temporary_path, self.path)

            directory_flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
            directory_flags |= getattr(os, "O_DIRECTORY", 0)
            directory_flags |= getattr(os, "O_NOFOLLOW", 0)
            directory_fd = os.open(self.directory, directory_flags)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except InstallationRecordError:
            raise
        except OSError as exc:
            raise InstallationRecordError(
                "The installation record could not be written atomically."
            ) from exc
        finally:
            if fd is not None:
                os.close(fd)
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                # A leftover temporary file contains only non-secret metadata.
                pass
