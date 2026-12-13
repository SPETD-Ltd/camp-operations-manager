"""Authenticated marker for resuming an interrupted first SQLCipher open.

The marker contains no key material. Its HMAC proves that the marker was
created by a process that already held the installation's SQLCipher key.
It is only created when the canonical database path is absent.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import stat
import uuid
from pathlib import Path
from typing import Any


class InitializationMarkerError(RuntimeError):
    """The first-run marker is malformed, unsafe, or unauthenticated."""


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _pairs_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise InitializationMarkerError("The first-run marker contains duplicate fields.")
        result[key] = value
    return result


def _marker_path(database_path: Path) -> Path:
    return database_path.with_name(database_path.name + ".initializing")


def _marker_authentication_key(key: bytes) -> bytes:
    """Derive a marker-only HMAC key using HKDF-SHA256 (RFC 5869).

    The SQLCipher key is input key material only. A fixed, protocol-specific
    salt and info string keep this subkey separate from SQLCipher and from any
    future key-dependent protocol in the replica engine.
    """
    if not isinstance(key, bytes) or len(key) != 32:
        raise InitializationMarkerError("The SQLCipher key must be exactly 32 bytes.")
    salt = b"camp-operations-replica-init-marker-hkdf-salt-v1"
    info = b"camp-operations-replica-init-marker-hmac-sha256-v1"
    pseudorandom_key = hmac.new(salt, key, hashlib.sha256).digest()
    return hmac.new(pseudorandom_key, info + b"\\x01", hashlib.sha256).digest()


def _marker_signature(key: bytes, payload: dict[str, Any]) -> str:
    derived_key = _marker_authentication_key(key)
    return hmac.new(
        derived_key,
        b"camp-operations-replica-init-marker-v1:" + _canonical(payload),
        hashlib.sha256,
    ).hexdigest()


def _expected_document(key: bytes, installation_id: str, key_version: int) -> bytes:
    payload = {
        "format_version": 1,
        "installation_id": installation_id,
        "key_version": key_version,
    }
    return _canonical({
        "payload": payload,
        "hmac_sha256": _marker_signature(key, payload),
    })


def _fsync_directory(directory: Path) -> None:
    if os.name != "posix":
        return
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(directory, flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _read_verified(
    marker: Path,
    *,
    key: bytes,
    installation_id: str,
    key_version: int,
) -> None:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(marker, flags)
    except OSError as exc:
        raise InitializationMarkerError("The first-run marker cannot be opened safely.") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1024 or info.st_nlink != 1:
            raise InitializationMarkerError("The first-run marker has an unsafe file type or size.")
        if os.name == "posix" and (
            info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077
        ):
            raise InitializationMarkerError("The first-run marker is not private.")
        chunks: list[bytes] = []
        remaining = 1025
        while remaining:
            chunk = os.read(fd, remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        if len(raw) > 1024:
            raise InitializationMarkerError("The first-run marker is too large.")
    finally:
        os.close(fd)

    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs_without_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InitializationMarkerError("The first-run marker is malformed.") from exc
    if not isinstance(document, dict) or set(document) != {"payload", "hmac_sha256"}:
        raise InitializationMarkerError("The first-run marker has unknown or missing fields.")
    payload = document["payload"]
    expected_payload = {
        "format_version": 1,
        "installation_id": installation_id,
        "key_version": key_version,
    }
    if payload != expected_payload:
        raise InitializationMarkerError("The first-run marker belongs to another installation or key version.")
    expected_signature = _marker_signature(key, payload)
    supplied_signature = document["hmac_sha256"]
    if not isinstance(supplied_signature, str) or not hmac.compare_digest(
        supplied_signature, expected_signature
    ):
        raise InitializationMarkerError("The first-run marker authentication failed.")
    if raw != _canonical(document):
        raise InitializationMarkerError("The first-run marker is not in canonical form.")


def prepare_initialization_marker(
    database_path: Path,
    *,
    key: bytes,
    installation_id: str,
    key_version: int,
) -> bool:
    """Create a marker only for a currently absent DB, or verify a prior marker.

    Returns True only when a valid marker authorizes resumption of an empty DB.
    A pre-existing database without a marker is never given a new marker.
    """
    marker = _marker_path(database_path)
    try:
        os.lstat(database_path)
        database_exists = True
    except FileNotFoundError:
        database_exists = False
    except OSError as exc:
        raise InitializationMarkerError("The replica database path cannot be inspected safely.") from exc

    try:
        marker_info = os.lstat(marker)
        marker_exists = True
        if not stat.S_ISREG(marker_info.st_mode):
            raise InitializationMarkerError("The first-run marker path is not a regular file.")
    except FileNotFoundError:
        marker_exists = False
    except OSError as exc:
        raise InitializationMarkerError("The first-run marker path cannot be inspected safely.") from exc

    if marker_exists:
        _read_verified(
            marker,
            key=key,
            installation_id=installation_id,
            key_version=key_version,
        )
        return True
    if database_exists:
        return False

    document = _expected_document(key, installation_id, key_version)
    temporary = marker.with_name(marker.name + "." + uuid.uuid4().hex + ".tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd: int | None = None
    try:
        fd = os.open(temporary, flags, 0o600)
        view = memoryview(document)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                raise OSError("short write while creating first-run marker")
            view = view[written:]
        os.fsync(fd)
        os.close(fd)
        fd = None
        # Publish only a complete, file-synchronized marker. A crash while
        # writing leaves an ignored temporary file, never a partial authority
        # marker beside an empty database.
        os.replace(temporary, marker)
        _fsync_directory(database_path.parent)
    except Exception:
        if fd is not None:
            os.close(fd)
        try:
            temporary.unlink()
        except OSError:
            pass
        raise
    return True


def remove_initialization_marker(database_path: Path) -> None:
    """Remove the marker after the database identity has been committed."""
    marker = _marker_path(database_path)
    try:
        marker.unlink()
    except FileNotFoundError:
        return
    _fsync_directory(database_path.parent)
