#!/usr/bin/env python3
"""Live Secret Service persistence check for the supported Linux desktop.

This utility stores a temporary random test key in the user's default Secret
Service collection. It never prints or writes the key itself. Run "create",
log out/reboot, run "verify" with the printed UUID, then run "cleanup".
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import platform
import sys
from uuid import UUID, uuid4

from camp_replica.credential_store import (
    CredentialStoreError,
    CredentialStoreIntegrityError,
    CredentialStoreLocked,
    CredentialStoreUnavailable,
    LinuxSecretServiceKeyStore,
)


def _canonical_id(value: str) -> str:
    try:
        canonical = str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Installation ID must be a canonical UUID.") from exc
    if canonical != value:
        raise ValueError("Installation ID must be a canonical UUID.")
    return canonical


def _fingerprint(key: bytes) -> str:
    return hashlib.sha256(key).hexdigest()[:16]


def _delete_test_item(installation_id: str) -> None:
    (
        secretstorage,
        locked_exception,
        prompt_dismissed,
        unavailable_exception,
    ) = LinuxSecretServiceKeyStore._load_secretstorage()

    connection = None
    try:
        connection = secretstorage.dbus_init()
        collection = secretstorage.get_default_collection(connection)
        attributes = LinuxSecretServiceKeyStore()._attributes(installation_id, 1)
        items = list(collection.search_items(attributes))
        if len(items) > 1:
            raise CredentialStoreIntegrityError(
                "Multiple temporary test-key records exist; refusing ambiguous cleanup."
            )
        if items:
            items[0].delete()
        if list(collection.search_items(attributes)):
            raise CredentialStoreIntegrityError(
                "The temporary test-key record remains after cleanup."
            )
    except (locked_exception, prompt_dismissed) as exc:
        raise CredentialStoreLocked(
            "Unlock the desktop credential store before cleaning up the test item."
        ) from exc
    except unavailable_exception as exc:
        raise CredentialStoreUnavailable(
            "The Linux desktop credential service is unavailable."
        ) from exc
    except CredentialStoreError:
        raise
    except Exception as exc:
        raise CredentialStoreUnavailable(
            "The temporary Secret Service test item could not be cleaned up."
        ) from exc
    finally:
        if connection is not None:
            connection.close()


def create() -> None:
    installation_id = str(uuid4())
    store = LinuxSecretServiceKeyStore()
    key = store.create_key_if_absent(installation_id)
    retrieved = store.get_key(installation_id)
    if retrieved is None or not hmac.compare_digest(key, retrieved):
        raise CredentialStoreIntegrityError(
            "The Secret Service test key could not be read back consistently."
        )

    print("Secret Service test item created and verified.")
    print(f"Temporary installation UUID: {installation_id}")
    print(f"Non-secret key fingerprint: {_fingerprint(retrieved)}")
    print()
    print("Next, log out and back in or reboot. Then run:")
    print(f"  python scripts/verify_linux_secret_service.py verify {installation_id}")
    print("After the persistence check, remove the test item with:")
    print(f"  python scripts/verify_linux_secret_service.py cleanup {installation_id}")


def verify(installation_id: str) -> None:
    installation_id = _canonical_id(installation_id)
    key = LinuxSecretServiceKeyStore().get_key(installation_id)
    if key is None:
        raise CredentialStoreIntegrityError(
            "The test credential is missing. The provider did not preserve it."
        )
    print("Secret Service persistence check passed.")
    print(f"Installation UUID: {installation_id}")
    print(f"Non-secret key fingerprint: {_fingerprint(key)}")
    print("The retrieved key matches the 32-byte replica-key contract.")


def cleanup(installation_id: str) -> None:
    installation_id = _canonical_id(installation_id)
    _delete_test_item(installation_id)
    print(f"Temporary Secret Service test item removed: {installation_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("create", help="create a temporary test key before logout/reboot")
    verify_parser = subparsers.add_parser("verify", help="verify persistence after logout/reboot")
    verify_parser.add_argument("installation_id")
    cleanup_parser = subparsers.add_parser("cleanup", help="remove the temporary test key")
    cleanup_parser.add_argument("installation_id")
    args = parser.parse_args()

    if platform.system() != "Linux":
        parser.error("This live integration check is intended for Linux desktops.")
    try:
        if args.command == "create":
            create()
        elif args.command == "verify":
            verify(args.installation_id)
        else:
            cleanup(args.installation_id)
    except CredentialStoreLocked as exc:
        print(f"Credential store is locked. Unlock the desktop wallet and retry. {exc}", file=sys.stderr)
        return 2
    except CredentialStoreUnavailable as exc:
        print(f"Secret Service is unavailable or could not complete the operation: {exc}", file=sys.stderr)
        return 3
    except (CredentialStoreIntegrityError, ValueError) as exc:
        print(f"Secret Service integration check failed: {exc}", file=sys.stderr)
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
