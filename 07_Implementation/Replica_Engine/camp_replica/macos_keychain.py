"""Native macOS Keychain adapter for GM replica database keys.

Uses generic-password items in the macOS data-protection Keychain. Items are
restricted to the current device, are not synchronizable, and are available
only while the user session is unlocked. There is no file or plaintext
fallback. Application orchestration must hold the per-installation process
lock and establish that the database is genuinely new before creating a key.
"""
from __future__ import annotations

import hmac
import re
import secrets
from uuid import UUID

from .credential_store import (
    CredentialStoreError,
    CredentialStoreIntegrityError,
    CredentialStoreLocked,
    CredentialStoreUnavailable,
)


def _installation_id(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Installation ID must be a canonical UUID.")
    try:
        parsed = str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Installation ID must be a canonical UUID.") from exc
    if parsed != value:
        raise ValueError("Installation ID must be a canonical UUID.")
    return parsed


def _key_version(value: int) -> str:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("Key version must be a positive integer.")
    return str(value)


class MacOSKeychainKeyStore:
    """Store and retrieve replica keys through the native macOS Keychain."""

    def __init__(self, *, application_id: str = "com.spetd.camp-operations") -> None:
        if not isinstance(application_id, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,127}", application_id
        ):
            raise ValueError("Invalid application identifier.")
        self._application_id = application_id

    @staticmethod
    def _security():
        try:
            import Security
        except ImportError as exc:
            raise CredentialStoreUnavailable(
                "macOS Keychain support is not installed."
            ) from exc
        return Security

    def _query(self, security, installation_id: str, key_version: int) -> dict:
        installation = _installation_id(installation_id)
        version = _key_version(key_version)
        return {
            security.kSecClass: security.kSecClassGenericPassword,
            security.kSecAttrService: (
                f"{self._application_id}.gm-replica-database"
            ),
            security.kSecAttrAccount: f"{installation}:v{version}",
            security.kSecAttrSynchronizable: False,
            security.kSecUseDataProtectionKeychain: True,
        }

    @staticmethod
    def _raise_status(security, status: int, operation: str) -> None:
        if status == security.errSecInteractionNotAllowed:
            raise CredentialStoreLocked(
                "Unlock the macOS login session to access the local replica key."
            )
        if status == security.errSecNotAvailable:
            raise CredentialStoreUnavailable(
                "The macOS Keychain service is unavailable."
            )
        raise CredentialStoreUnavailable(
            f"The macOS Keychain could not {operation} the replica key (status {status})."
        )

    @classmethod
    def _read(cls, security, query: dict) -> bytes | None:
        lookup = dict(query)
        lookup.update({
            security.kSecReturnData: True,
            security.kSecMatchLimit: security.kSecMatchLimitAll,
        })
        try:
            status, result = security.SecItemCopyMatching(lookup, None)
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key could not be read from the macOS Keychain."
            ) from exc

        if status == security.errSecItemNotFound:
            return None
        if status != security.errSecSuccess:
            cls._raise_status(security, status, "read")

        if isinstance(result, (list, tuple)):
            values = list(result)
        else:
            values = [result]
        if len(values) != 1:
            raise CredentialStoreIntegrityError(
                "Multiple Keychain records exist for this replica key version."
            )
        value = values[0]
        if not isinstance(value, (bytes, bytearray, memoryview)):
            raise CredentialStoreIntegrityError(
                "The stored replica key has an invalid data type."
            )
        key = bytes(value)
        if len(key) != 32:
            raise CredentialStoreIntegrityError(
                "The stored replica key is not a valid 32-byte key."
            )
        return key

    def get_key(self, installation_id: str, key_version: int = 1) -> bytes | None:
        security = self._security()
        query = self._query(security, installation_id, key_version)
        return self._read(security, query)

    def create_key_if_absent(
        self, installation_id: str, key_version: int = 1
    ) -> bytes:
        """Return the existing key or create and verify one new random key.

        Callers must hold the replica initialization lock and establish that
        this is a new installation before using this method.
        """
        security = self._security()
        query = self._query(security, installation_id, key_version)
        existing = self._read(security, query)
        if existing is not None:
            return existing

        candidate = secrets.token_bytes(32)
        if not isinstance(candidate, bytes) or len(candidate) != 32:
            raise CredentialStoreIntegrityError(
                "The operating system random source did not return a valid key."
            )

        attributes = dict(query)
        attributes.update({
            security.kSecValueData: candidate,
            security.kSecAttrLabel: "Camp Operations Manager GM replica key",
            security.kSecAttrAccessible: security.kSecAttrAccessibleWhenUnlockedThisDeviceOnly,
        })
        try:
            status = security.SecItemAdd(attributes, None)
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key could not be created in the macOS Keychain."
            ) from exc

        if status == security.errSecDuplicateItem:
            # Another initializer may have won the create race. Never update
            # or replace that item; retrieve and verify the winning key.
            stored = self._read(security, query)
            if stored is None:
                raise CredentialStoreIntegrityError(
                    "A duplicate Keychain item was reported but no key can be read."
                )
            return stored
        if status != security.errSecSuccess:
            self._raise_status(security, status, "create")

        stored = self._read(security, query)
        if stored is None or not hmac.compare_digest(stored, candidate):
            raise CredentialStoreIntegrityError(
                "The newly stored replica key could not be verified."
            )
        return stored
