"""Fail-closed OS credential storage for local replica encryption keys.

The application supplies a stable per-device UUID and a lock-file path next
to its replica database. Key creation is serialized across local processes so
two first-run launches cannot replace one another's encryption key.
"""
from __future__ import annotations

import fcntl
import hmac
import math
from importlib import import_module
import os
import secrets
import stat
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


SERVICE_NAME = "com.spetd.camp-operations-manager.replica-key.v1"
KEY_BYTES = 32
_fstat = os.fstat

class OSKeyStoreError(RuntimeError):
    """A secure operating-system credential store is unavailable or unusable."""


def _approved_backend_types(platform_name: str) -> tuple[type, ...]:
    """Resolve the actual backend classes shipped by the pinned keyring package."""
    candidates = {
        "Darwin": (("keyring.backends.macOS", "Keyring"),),
        "Linux": (
            ("keyring.backends.SecretService", "Keyring"),
            ("keyring.backends.libsecret", "Keyring"),
            ("keyring.backends.kwallet", "DBusKeyring"),
        ),
    }.get(platform_name, ())
    approved: list[type] = []
    for module_name, class_name in candidates:
        try:
            backend_type = getattr(import_module(module_name), class_name)
        except Exception:
            # An unavailable native dependency makes that backend unavailable.
            continue
        if isinstance(backend_type, type):
            approved.append(backend_type)
    return tuple(approved)


def validate_system_backend(backend: Any, *, platform_name: str | None = None) -> Any:
    """Accept only exact native backend classes imported from pinned keyring."""
    platform_name = platform_name or os.uname().sysname
    if type(backend) not in _approved_backend_types(platform_name):
        raise OSKeyStoreError(
            "No approved operating-system credential-store backend is active."
        )
    try:
        priority = backend.priority
    except Exception:
        raise OSKeyStoreError(
            "The operating-system credential store is unavailable."
        ) from None
    if (
        isinstance(priority, bool)
        or not isinstance(priority, (int, float))
        or (isinstance(priority, float) and not math.isfinite(priority))
        or priority < 1
    ):
        raise OSKeyStoreError(
            "The operating-system credential store is not secure or available."
        )
    return backend


def load_system_backend() -> Any:
    """Load keyring's selected backend, then enforce the native-backend allowlist."""
    try:
        import keyring
        backend = keyring.get_keyring()
        return validate_system_backend(backend)
    except OSKeyStoreError:
        raise
    except Exception:
        raise OSKeyStoreError(
            "Could not initialise the operating-system credential store."
        ) from None


@contextmanager
def _exclusive_key_lock(lock_path: str | os.PathLike[str]) -> Iterator[None]:
    path = Path(lock_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise OSKeyStoreError(
            "Could not securely prepare the replica key coordination lock directory."
        ) from None
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_NONBLOCK"):
        flags |= os.O_NONBLOCK
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError:
        raise OSKeyStoreError(
            "Could not securely open the replica key coordination lock."
        ) from None

    locked = False
    try:
        try:
            metadata = _fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise OSKeyStoreError("Replica key coordination lock is not a regular file.")
            if metadata.st_nlink != 1:
                raise OSKeyStoreError(
                    "Replica key coordination lock must not have hard-linked aliases."
                )
            os.fchmod(descriptor, 0o600)
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            locked = True
        except OSKeyStoreError:
            raise
        except OSError:
            raise OSKeyStoreError(
                "Could not acquire the replica key coordination lock."
            ) from None
        yield
    finally:
        # Releasing a coordination lock is cleanup. Never let an unlock or
        # close error replace the credential-store operation's real result.
        if locked:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            except OSError:
                pass
        try:
            os.close(descriptor)
        except OSError:
            pass


class OSKeyStore:
    """Store and retrieve one random 256-bit key per registered desktop device.

    The injected backend must expose the standard keyring get_password and
    set_password methods. Production code should use from_system; direct
    backend injection exists to keep tests independent of a desktop session.
    """

    def __init__(
        self,
        backend: Any,
        *,
        lock_path: str | os.PathLike[str],
    ) -> None:
        self._backend = validate_system_backend(backend)
        self._lock_path = Path(lock_path)

    @classmethod
    def from_system(
        cls,
        *,
        lock_path: str | os.PathLike[str],
    ) -> "OSKeyStore":
        return cls(load_system_backend(), lock_path=lock_path)

    @staticmethod
    def _account(device_id: str) -> str:
        if not isinstance(device_id, str):
            raise OSKeyStoreError("Replica device identity is invalid.")
        try:
            parsed = uuid.UUID(device_id)
        except (ValueError, TypeError, AttributeError):
            raise OSKeyStoreError("Replica device identity is invalid.") from None
        if str(parsed) != device_id:
            raise OSKeyStoreError("Replica device identity is not canonical.")
        return device_id

    @staticmethod
    def _decode(value: Any) -> bytes:
        if not isinstance(value, str) or len(value) != KEY_BYTES * 2:
            raise OSKeyStoreError("Stored replica encryption key is invalid.")
        try:
            key = bytes.fromhex(value)
        except ValueError:
            raise OSKeyStoreError("Stored replica encryption key is invalid.") from None
        if len(key) != KEY_BYTES:
            raise OSKeyStoreError("Stored replica encryption key is invalid.")
        return key

    def _read(self, account: str) -> str | None:
        try:
            value = self._backend.get_password(SERVICE_NAME, account)
        except Exception:
            raise OSKeyStoreError(
                "Could not read the replica encryption key from the operating-system credential store."
            ) from None
        if value is not None and not isinstance(value, str):
            raise OSKeyStoreError("Stored replica encryption key is invalid.")
        return value

    def load_key(self, device_id: str) -> bytes:
        """Load an existing key; never silently create a replacement."""
        account = self._account(device_id)
        with _exclusive_key_lock(self._lock_path):
            value = self._read(account)
            if value is None:
                raise OSKeyStoreError(
                    "No replica encryption key exists for this device. "
                    "Use the explicit provisioning or recovery workflow."
                )
            return self._decode(value)

    def load_or_create_key(self, device_id: str) -> bytes:
        """Atomically load an existing key or provision and verify a new key."""
        account = self._account(device_id)
        with _exclusive_key_lock(self._lock_path):
            value = self._read(account)
            if value is not None:
                return self._decode(value)

            key = secrets.token_bytes(KEY_BYTES)
            encoded = key.hex()
            try:
                self._backend.set_password(SERVICE_NAME, account, encoded)
            except Exception:
                raise OSKeyStoreError(
                    "Could not save the replica encryption key in the operating-system credential store."
                ) from None

            persisted = self._read(account)
            if persisted is None or not hmac.compare_digest(persisted, encoded):
                raise OSKeyStoreError(
                    "The operating-system credential store did not persist the replica encryption key."
                )
            return self._decode(persisted)
