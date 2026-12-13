"""Live macOS Keychain smoke test, run only on macOS CI or a test Mac."""
import platform
import uuid

import pytest

from camp_replica.macos_keychain import MacOSKeychainKeyStore


@pytest.mark.skipif(platform.system() != "Darwin", reason="macOS Keychain is only available on macOS")
def test_live_keychain_round_trip_and_cleanup():
    import Security

    installation_id = str(uuid.uuid4())
    store = MacOSKeychainKeyStore()
    query = {
        Security.kSecClass: Security.kSecClassGenericPassword,
        Security.kSecAttrService: "com.spetd.camp-operations.gm-replica-database",
        Security.kSecAttrAccount: f"{installation_id}:v1",
        Security.kSecAttrSynchronizable: False,
        Security.kSecUseDataProtectionKeychain: True,
    }

    try:
        created = store.create_key_if_absent(installation_id)
        assert len(created) == 32
        assert store.get_key(installation_id) == created
    finally:
        status = Security.SecItemDelete(query)
        assert status in (Security.errSecSuccess, Security.errSecItemNotFound)
