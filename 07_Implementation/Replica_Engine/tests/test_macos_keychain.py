import sys
import types
import uuid

import pytest

from camp_replica.credential_store import (
    CredentialStoreIntegrityError,
    CredentialStoreLocked,
)
from camp_replica.macos_keychain import MacOSKeychainKeyStore


@pytest.fixture
def keychain(monkeypatch):
    security = types.ModuleType("Security")
    names = [
        "kSecClass", "kSecClassGenericPassword", "kSecAttrService",
        "kSecAttrAccount", "kSecAttrSynchronizable",
        "kSecUseDataProtectionKeychain", "kSecReturnData",
        "kSecMatchLimit", "kSecMatchLimitAll", "kSecMatchLimitOne",
        "kSecValueData", "kSecAttrLabel", "kSecAttrAccessible",
        "kSecAttrAccessibleWhenUnlockedThisDeviceOnly",
    ]
    for name in names:
        setattr(security, name, name)
    security.errSecSuccess = 0
    security.errSecItemNotFound = -25300
    security.errSecDuplicateItem = -25299
    security.errSecInteractionNotAllowed = -25308
    security.errSecNotAvailable = -25291
    security.items = {}
    security.added_attributes = None
    security.last_query = None
    security.add_status = 0
    security.race_key = b"R" * 32
    security.read_status = 0

    def copy_matching(query, _result_pointer):
        security.last_query = dict(query)
        if security.read_status:
            return security.read_status, None
        key = (query[security.kSecAttrService], query[security.kSecAttrAccount])
        if key not in security.items:
            return security.errSecItemNotFound, None
        return security.errSecSuccess, [security.items[key]]

    def add_item(attributes, _result_pointer):
        security.added_attributes = dict(attributes)
        key = (
            attributes[security.kSecAttrService],
            attributes[security.kSecAttrAccount],
        )
        if security.add_status == security.errSecDuplicateItem:
            security.items[key] = security.race_key
            return security.errSecDuplicateItem, None
        if security.add_status:
            return security.add_status, None
        if key in security.items:
            return security.errSecDuplicateItem, None
        security.items[key] = attributes[security.kSecValueData]
        return security.errSecSuccess, None

    security.SecItemCopyMatching = copy_matching
    security.SecItemAdd = add_item
    monkeypatch.setitem(sys.modules, "Security", security)
    return security


def test_create_and_retrieve_key_uses_default_non_synchronizable_login_keychain(keychain):
    installation_id = str(uuid.uuid4())
    store = MacOSKeychainKeyStore()

    created = store.create_key_if_absent(installation_id)
    retrieved = store.get_key(installation_id)

    assert isinstance(created, bytes)
    assert len(created) == 32
    assert retrieved == created
    assert len(keychain.items) == 1
    (service, account), saved = next(iter(keychain.items.items()))
    assert service == "com.spetd.camp-operations.gm-replica-database"
    assert account == f"{installation_id}:v1"
    assert saved == created
    assert keychain.kSecAttrSynchronizable not in keychain.added_attributes
    assert keychain.kSecUseDataProtectionKeychain not in keychain.added_attributes
    assert keychain.kSecAttrAccessible not in keychain.added_attributes
    assert keychain.last_query[keychain.kSecMatchLimit] == keychain.kSecMatchLimitOne


def test_create_key_if_absent_reuses_existing_key(keychain):
    installation_id = str(uuid.uuid4())
    query = MacOSKeychainKeyStore()._query(keychain, installation_id, 1)
    existing = b"E" * 32
    keychain.items[(query[keychain.kSecAttrService], query[keychain.kSecAttrAccount])] = existing

    result = MacOSKeychainKeyStore().create_key_if_absent(installation_id)

    assert result == existing
    assert keychain.added_attributes is None
    assert len(keychain.items) == 1


def test_duplicate_item_race_reads_existing_key_without_replacing(keychain):
    installation_id = str(uuid.uuid4())
    keychain.add_status = keychain.errSecDuplicateItem

    result = MacOSKeychainKeyStore().create_key_if_absent(installation_id)

    assert result == keychain.race_key
    assert len(keychain.items) == 1


def test_locked_login_keychain_fails_closed(keychain):
    keychain.read_status = keychain.errSecInteractionNotAllowed

    with pytest.raises(CredentialStoreLocked):
        MacOSKeychainKeyStore().get_key(str(uuid.uuid4()))


def test_malformed_keychain_secret_is_rejected(keychain):
    installation_id = str(uuid.uuid4())
    query = MacOSKeychainKeyStore()._query(keychain, installation_id, 1)
    keychain.items[(query[keychain.kSecAttrService], query[keychain.kSecAttrAccount])] = b"short"

    with pytest.raises(CredentialStoreIntegrityError, match="32-byte"):
        MacOSKeychainKeyStore().get_key(installation_id)


def test_multiple_keychain_results_are_rejected(keychain):
    keychain.SecItemCopyMatching = lambda _query, _pointer: (
        keychain.errSecSuccess, [b"A" * 32, b"B" * 32]
    )

    with pytest.raises(CredentialStoreIntegrityError, match="unexpected number"):
        MacOSKeychainKeyStore().get_key(str(uuid.uuid4()))


@pytest.mark.parametrize("installation_id", ["not-a-uuid", str(uuid.uuid4()).upper()])
def test_noncanonical_installation_id_is_rejected(installation_id, keychain):
    with pytest.raises(ValueError, match="canonical UUID"):
        MacOSKeychainKeyStore().get_key(installation_id)


@pytest.mark.parametrize("version", [0, -1, True, "1"])
def test_invalid_key_version_is_rejected(version, keychain):
    with pytest.raises(ValueError, match="positive integer"):
        MacOSKeychainKeyStore().get_key(str(uuid.uuid4()), version)
