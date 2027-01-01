"""Native macOS Keychain adapter for GM replica database keys.

Uses generic-password items in the user's default login Keychain through
Security.framework's SecItem API. It targets the traditional file-based login
Keychain used by the current unsigned Python desktop prototype. The
synchronizable attribute is omitted, so items remain local to this Keychain.
There is no file or plaintext fallback. Application orchestration must hold
the per-installation process lock and establish that the database is genuinely
new before creating a key.
"""
from __future__ import annotations

import hmac
import re
import secrets
from uuid import UUID

from .credential_store import (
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
    """Store and retrieve replica keys through the user's login Keychain."""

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
        }

    @staticmethod
    def _raise_status(security, status: int, operation: str) -> None:
        if status == security.errSecInteractionNotAllowed:
            raise CredentialStoreLocked(
                "Unlock the macOS login Keychain to access the local replica key."
            )
        if status == security.errSecNotAvailable:
            raise CredentialStoreUnavailable(
                "The macOS Keychain service is unavailable."
            )
        if status == getattr(security, "errSecMissingEntitlement", object()):
            raise CredentialStoreUnavailable(
                "The macOS application lacks the required Keychain signing entitlement."
            )
        raise CredentialStoreUnavailable(
            f"The macOS Keychain could not {operation} the replica key (status {status})."
        )

    @classmethod
    def _read(cls, security, query: dict) -> bytes | None:
        # Enumerate attributes first so duplicate service/account records are
        # detected. Apple does not permit kSecReturnData with
        # kSecMatchLimitAll for generic-password items, so fetch the secret in
        # a second, unique-item query after the ambiguity check.
        enumerate_query = dict(query)
        enumerate_query.update({
            security.kSecReturnAttributes: True,
            security.kSecMatchLimit: security.kSecMatchLimitAll,
        })
        try:
            status, matches = security.SecItemCopyMatching(enumerate_query, None)
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key records could not be enumerated in the macOS Keychain."
            ) from exc

        if status == security.errSecItemNotFound:
            return None
        if status != security.errSecSuccess:
            cls._raise_status(security, status, "enumerate")
        # PyObjC may bridge CFArray as an NSArray proxy rather than a
        # built-in list/tuple. Detect sequence-like arrays without mistaking
        # an NSDictionary mapping for a sequence.
        is_sequence = isinstance(matches, (list, tuple)) or (
            not hasattr(matches, "keys")
            and hasattr(matches, "__len__")
            and hasattr(matches, "__getitem__")
        )
        if is_sequence:
            try:
                records = [matches[index] for index in range(len(matches))]
            except (TypeError, IndexError, KeyError) as exc:
                raise CredentialStoreIntegrityError(
                    "The Keychain returned an invalid record enumeration."
                ) from exc
        else:
            records = [matches]
        if not records:
            return None
        if len(records) != 1:
            raise CredentialStoreIntegrityError(
                "Multiple Keychain records exist for this replica key version."
            )
        attributes = records[0]
        try:
            matched_service = attributes[security.kSecAttrService]
            matched_account = attributes[security.kSecAttrAccount]
        except (KeyError, TypeError, IndexError) as exc:
            raise CredentialStoreIntegrityError(
                "The Keychain returned a record with missing identity attributes."
            ) from exc
        if (
            matched_service != query[security.kSecAttrService]
            or matched_account != query[security.kSecAttrAccount]
        ):
            raise CredentialStoreIntegrityError(
                "The Keychain returned a record with unexpected identity attributes."
            )

        data_query = dict(query)
        data_query.update({
            security.kSecReturnData: True,
            security.kSecMatchLimit: security.kSecMatchLimitOne,
        })
        try:
            status, value = security.SecItemCopyMatching(data_query, None)
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key could not be read from the macOS Keychain."
            ) from exc
        if status == security.errSecItemNotFound:
            raise CredentialStoreIntegrityError(
                "The Keychain item disappeared after its identity was verified."
            )
        if status != security.errSecSuccess:
            cls._raise_status(security, status, "read")
        if isinstance(value, (list, tuple)):
            if len(value) != 1:
                raise CredentialStoreIntegrityError(
                    "The Keychain returned an unexpected number of key values."
                )
            value = value[0]
        if isinstance(value, (str, int, float, bool)) or value is None:
            raise CredentialStoreIntegrityError(
                "The stored replica key has an invalid data type."
            )
        try:
            key = bytes(value)
        except (TypeError, ValueError) as exc:
            raise CredentialStoreIntegrityError(
                "The stored replica key has an invalid data type."
            ) from exc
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
        })
        try:
            add_result = security.SecItemAdd(attributes, None)
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key could not be created in the macOS Keychain."
            ) from exc

        # PyObjC exposes the C function's optional out-parameter as a
        # (status, result) tuple even when None is passed for that parameter.
        status = add_result[0] if isinstance(add_result, tuple) else add_result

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
