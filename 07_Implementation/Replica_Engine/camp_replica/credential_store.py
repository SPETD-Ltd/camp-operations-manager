"""Linux Secret Service adapter for GM replica database keys.

This adapter stores only the 32-byte SQLCipher key in the user's desktop
credential service. It deliberately has no file, environment, or plaintext
fallback. Application orchestration must hold the per-installation process
lock and must distinguish a new installation from an existing database before
calling create_key_if_absent().
"""
from __future__ import annotations

import hmac
import re
import secrets
from uuid import UUID


class CredentialStoreError(RuntimeError):
    """Base class for credential-store failures."""


class CredentialStoreUnavailable(CredentialStoreError):
    """The desktop credential service cannot be used."""


class CredentialStoreLocked(CredentialStoreError):
    """The desktop credential collection or item is locked."""


class CredentialStoreIntegrityError(CredentialStoreError):
    """Credential records are ambiguous or contain invalid secret material."""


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


class LinuxSecretServiceKeyStore:
    """Store and retrieve replica keys through Freedesktop Secret Service."""

    def __init__(self, *, application_id: str = "com.spetd.camp-operations") -> None:
        if not isinstance(application_id, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._-]{2,127}", application_id
        ):
            raise ValueError("Invalid application identifier.")
        self._application_id = application_id

    def _attributes(self, installation_id: str, key_version: int) -> dict[str, str]:
        return {
            "application": self._application_id,
            "purpose": "gm-replica-database",
            "installation_id": _installation_id(installation_id),
            "key_version": _key_version(key_version),
        }

    @staticmethod
    def _load_secretstorage():
        try:
            import secretstorage
            from secretstorage.exceptions import (
                LockedException,
                PromptDismissedException,
                SecretServiceNotAvailableException,
            )
        except ImportError as exc:
            raise CredentialStoreUnavailable(
                "Linux Secret Service support is not installed."
            ) from exc
        return secretstorage, LockedException, PromptDismissedException, SecretServiceNotAvailableException

    def _collection(self, secretstorage, locked_exception, prompt_dismissed, unavailable):
        connection = None
        try:
            connection = secretstorage.dbus_init()
            collection = secretstorage.get_default_collection(connection)
            return connection, collection
        except (locked_exception, prompt_dismissed) as exc:
            if connection is not None:
                connection.close()
            raise CredentialStoreLocked(
                "Unlock the desktop credential store to access the local replica."
            ) from exc
        except unavailable as exc:
            if connection is not None:
                connection.close()
            raise CredentialStoreUnavailable(
                "The Linux desktop credential service is unavailable."
            ) from exc
        except Exception as exc:
            if connection is not None:
                connection.close()
            raise CredentialStoreUnavailable(
                "The Linux desktop credential service is unavailable."
            ) from exc

    @staticmethod
    def _check_collection(collection) -> None:
        try:
            if collection.is_locked():
                raise CredentialStoreLocked(
                    "Unlock the desktop credential store to access the local replica."
                )
        except CredentialStoreLocked:
            raise
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The desktop credential store state could not be checked."
            ) from exc

    @staticmethod
    def _read_one(items, *, locked_exceptions):
        try:
            items = list(items)
        except locked_exceptions as exc:
            raise CredentialStoreLocked(
                "Unlock the desktop credential store to access the local replica."
            ) from exc
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key records could not be searched in the desktop credential store."
            ) from exc
        if not items:
            return None
        if len(items) != 1:
            raise CredentialStoreIntegrityError(
                "Multiple credential records exist for this replica key version."
            )
        try:
            value = items[0].get_secret()
        except locked_exceptions as exc:
            raise CredentialStoreLocked(
                "Unlock the desktop credential store to access the local replica."
            ) from exc
        except Exception as exc:
            raise CredentialStoreUnavailable(
                "The replica key could not be read from the desktop credential store."
            ) from exc
        if not isinstance(value, bytes) or len(value) != 32:
            raise CredentialStoreIntegrityError(
                "The stored replica key is not a valid 32-byte key."
            )
        return value

    def get_key(self, installation_id: str, key_version: int = 1) -> bytes | None:
        attributes = self._attributes(installation_id, key_version)
        secretstorage, locked, dismissed, unavailable = self._load_secretstorage()
        connection = None
        try:
            connection, collection = self._collection(
                secretstorage, locked, dismissed, unavailable
            )
            self._check_collection(collection)
            return self._read_one(
                collection.search_items(attributes),
                locked_exceptions=(locked, dismissed),
            )
        finally:
            if connection is not None:
                connection.close()

    def create_key_if_absent(
        self, installation_id: str, key_version: int = 1
    ) -> bytes:
        """Return the existing key or create and verify one new random key.

        Callers must hold the replica initialization lock and establish that
        this is a new installation before using this method.
        """
        attributes = self._attributes(installation_id, key_version)
        secretstorage, locked, dismissed, unavailable = self._load_secretstorage()
        connection = None
        try:
            connection, collection = self._collection(
                secretstorage, locked, dismissed, unavailable
            )
            self._check_collection(collection)
            existing = self._read_one(
                collection.search_items(attributes),
                locked_exceptions=(locked, dismissed),
            )
            if existing is not None:
                return existing

            candidate = secrets.token_bytes(32)
            if not isinstance(candidate, bytes) or len(candidate) != 32:
                raise CredentialStoreIntegrityError(
                    "The operating system random source did not return a valid key."
                )
            try:
                collection.create_item(
                    label="Camp Operations Manager GM replica key",
                    attributes=attributes,
                    secret=candidate,
                    replace=False,
                    content_type="application/octet-stream",
                )
            except (locked, dismissed) as exc:
                raise CredentialStoreLocked(
                    "Unlock the desktop credential store to create the local replica key."
                ) from exc
            except Exception as exc:
                # A concurrent create-if-absent may have won. Re-query once
                # and use the existing item only if exactly one valid key is
                # present. Never retry with replace=True or overwrite a key.
                try:
                    raced_key = self._read_one(
                        collection.search_items(attributes),
                        locked_exceptions=(locked, dismissed),
                    )
                except CredentialStoreError:
                    raise
                if raced_key is not None:
                    return raced_key
                raise CredentialStoreUnavailable(
                    "The replica key could not be created in the desktop credential store."
                ) from exc

            stored = self._read_one(
                collection.search_items(attributes),
                locked_exceptions=(locked, dismissed),
            )
            if stored is None or not hmac.compare_digest(stored, candidate):
                raise CredentialStoreIntegrityError(
                    "The newly stored replica key could not be verified."
                )
            return stored
        finally:
            if connection is not None:
                connection.close()
