"""Secure OS credential storage for registered desktop device tokens.

Device credentials are deliberately separate from SQLCipher database keys.
Registration, explicit rotation, and revocation are application workflows;
this module only stores and retrieves opaque server-issued credentials.
"""
from __future__ import annotations

import hmac
import uuid
from pathlib import Path
from typing import Any

from .key_store import (
    OSKeyStoreError,
    _exclusive_key_lock,
    load_system_backend,
    validate_system_backend,
)

SERVICE_NAME = "com.spetd.camp-operations-manager.device-credential.v1"
MIN_CREDENTIAL_LENGTH = 32
MAX_CREDENTIAL_LENGTH = 128


class DeviceCredentialError(RuntimeError):
    """A device credential could not be stored or retrieved securely."""


def _device_account(device_id: str) -> str:
    if not isinstance(device_id, str):
        raise DeviceCredentialError("Replica device identity is invalid.")
    try:
        parsed = uuid.UUID(device_id)
    except (ValueError, TypeError, AttributeError):
        raise DeviceCredentialError("Replica device identity is invalid.") from None
    if str(parsed) != device_id:
        raise DeviceCredentialError("Replica device identity is not canonical.")
    return device_id


def _validate_credential(credential: str) -> str:
    if (
        not isinstance(credential, str)
        or not MIN_CREDENTIAL_LENGTH <= len(credential) <= MAX_CREDENTIAL_LENGTH
        or not credential.isascii()
        or any(ord(character) < 33 or ord(character) > 126 for character in credential)
    ):
        raise DeviceCredentialError("Server-issued device credential is invalid.")
    return credential


class DeviceCredentialStore:
    """Persist opaque device tokens in an approved native OS credential store.

    The credential is never written to ordinary application preferences,
    logs, or the replica database. The injected backend exists for tests;
    production callers should construct this class with from_system().
    """

    def __init__(
        self,
        backend: Any,
        *,
        lock_path: str | Path,
    ) -> None:
        try:
            self._backend = validate_system_backend(backend)
        except OSKeyStoreError:
            raise DeviceCredentialError(
                "No approved operating-system credential store is available."
            ) from None
        self._lock_path = Path(lock_path)

    @classmethod
    def from_system(cls, *, lock_path: str | Path) -> "DeviceCredentialStore":
        try:
            backend = load_system_backend()
        except OSKeyStoreError:
            raise DeviceCredentialError(
                "Could not initialise the operating-system credential store."
            ) from None
        return cls(backend, lock_path=lock_path)

    def _read(self, account: str) -> str | None:
        try:
            value = self._backend.get_password(SERVICE_NAME, account)
        except Exception:
            raise DeviceCredentialError(
                "Could not read the device credential from the operating-system store."
            ) from None
        if value is not None:
            try:
                _validate_credential(value)
            except DeviceCredentialError:
                raise DeviceCredentialError(
                    "Stored device credential is invalid."
                ) from None
        return value

    def load_credential(self, device_id: str) -> str:
        account = _device_account(device_id)
        with _exclusive_key_lock(self._lock_path):
            value = self._read(account)
            if value is None:
                raise DeviceCredentialError(
                    "No registered device credential is stored for this installation."
                )
            return value

    def store_credential(self, device_id: str, credential: str) -> None:
        """Store the initial server-issued credential without overwriting one."""
        account = _device_account(device_id)
        credential = _validate_credential(credential)
        with _exclusive_key_lock(self._lock_path):
            existing = self._read(account)
            if existing is not None:
                if hmac.compare_digest(existing, credential):
                    # A prior write may have reached the keyring even if its
                    # read-back failed. Exact-value retries are safe; a
                    # different value still requires explicit rotation.
                    return
                raise DeviceCredentialError(
                    "A device credential already exists; use explicit rotation."
                )
            self._write_and_verify(account, credential)

    def rotate_credential(self, device_id: str, credential: str) -> None:
        """Replace an existing credential after the server rotation succeeds."""
        account = _device_account(device_id)
        credential = _validate_credential(credential)
        with _exclusive_key_lock(self._lock_path):
            if self._read(account) is None:
                raise DeviceCredentialError(
                    "Cannot rotate a device credential that is not stored."
                )
            self._write_and_verify(account, credential)

    def _write_and_verify(self, account: str, credential: str) -> None:
        try:
            self._backend.set_password(SERVICE_NAME, account, credential)
        except Exception:
            raise DeviceCredentialError(
                "Could not save the device credential in the operating-system store."
            ) from None
        persisted = self._read(account)
        if persisted is None or not hmac.compare_digest(persisted, credential):
            raise DeviceCredentialError(
                "The operating-system store did not persist the device credential."
            )

    def delete_credential(self, device_id: str) -> None:
        """Remove a credential after server-side revocation or de-registration."""
        account = _device_account(device_id)
        with _exclusive_key_lock(self._lock_path):
            if self._read(account) is None:
                return
            try:
                self._backend.delete_password(SERVICE_NAME, account)
            except Exception:
                raise DeviceCredentialError(
                    "Could not remove the device credential from the operating-system store."
                ) from None
            if self._read(account) is not None:
                raise DeviceCredentialError(
                    "The operating-system store did not remove the device credential."
                )
