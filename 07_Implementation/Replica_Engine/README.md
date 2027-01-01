# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements durable local snapshot staging/install, a contiguous idempotent delta journal, and strict backend-delivery payload validation. It does not yet provide the desktop UI, authenticated network transport, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a platform credential-store adapter. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The SQLCipher runtime is integrated in the separate SQLCipher workstream. This branch adds two optional platform adapters:

### Linux: Freedesktop Secret Service

Install with:

```bash
python -m pip install -e '.[linux-key-store]'
```

The adapter stores only the 32-byte key in the user's default Secret Service collection, using application, installation UUID, purpose and key-version lookup attributes. It does not write keys to files, environment variables or command-line arguments. It rejects ambiguous or malformed records and fails closed when the service or collection is unavailable or locked. It never replaces an existing item.

The Secret Service API is supported by GNOME Keyring and compatible providers including KWallet's `ksecretd`. On KDE Plasma 6, verify that **Use KWallet for the Secret Service interface** is enabled under System Settings → KDE Wallet; close and reopen the wallet after changing the setting. SecretStorage talks to the standard session D-Bus Secret Service API, not the legacy KWallet-specific API. Actual provider availability, persistence, unlock behavior and duplicate-item behavior must be tested on each supported desktop configuration. In particular, the EndeavourOS/KDE deployment must pass a real KWallet/Secret Service integration test before this adapter is approved for production use.

#### Live EndeavourOS/KDE persistence check

After checking out this branch and installing the optional dependency, run the temporary test-key workflow from this directory:

```bash
python scripts/verify_linux_secret_service.py create
```

The script creates a random test key in the default Secret Service collection, reads it back, and prints only a temporary installation UUID plus a non-secret SHA-256 fingerprint. It never prints or writes the key. Log out and back in or reboot, then run the printed `verify` command with the same UUID. The fingerprint should match. Finally run the printed `cleanup` command to delete the temporary item.

To test locked-vault handling, lock the desktop wallet and run the `verify` command before unlocking it. The adapter should return a distinct locked-store error, not report a missing key. Unlock the wallet and verify again. Do not use a real installation UUID for this test.

### macOS: native Keychain

Install with:

```bash
python -m pip install -e '.[macos-key-store]'
```

The adapter uses Security.framework generic-password items in the user's default login Keychain. It leaves the synchronizable attribute unset, so the item remains in the local login Keychain rather than being requested for iCloud Keychain synchronisation. Items are scoped by application service, installation UUID and key version. A duplicate-item result is reconciled by reading the existing item; it is never overwritten. Locked-login-Keychain and unavailable-service errors fail closed.

The adapter deliberately targets the traditional file-based login Keychain for the current unsigned Python desktop prototype. Apple's data-protection Keychain requires an app-like signed bundle with the appropriate Keychain access-group entitlements; we have not yet established the final application signing identity or entitlement set. When that packaging is in place, the adapter can be reviewed for migration to the data-protection Keychain and its more modern access-control model. Do not add `kSecUseDataProtectionKeychain` or a data-protection access-group attribute without the corresponding signed application entitlements.

The mocked tests verify adapter status handling and local login-Keychain query settings. A live macOS CI smoke test verifies that the native Security.framework binding can create, retrieve and delete a temporary keychain item. This does **not** prove login-keychain lock/unlock prompts, restart persistence on every supported macOS version, or behavior under the final signed application identity. Those still require testing on actual supported Macs.

### Shared lifecycle boundary

The application must hold an exclusive per-installation initialization lock and must establish that the replica is genuinely new before calling `create_key_if_absent()`. These adapters do not decide whether an existing database may be replaced, do not open SQLCipher, and do not implement key rotation or recovery.

## Implemented guarantees

- Fixed-page snapshot staging with exact ordinal, identity, schema, page-envelope metadata and page checks.
- Canonical UTF-8 JSON manifest SHA-256 compatible with the server snapshot implementation.
- Idempotent page retry; conflicting replay is rejected.
- Atomic replacement of active local entity projections only after complete manifest verification.
- Explicit `awaiting_snapshot_ack` state; deltas are blocked until the exact snapshot acknowledgement is recorded locally.
- Transactional delta journal, entity projection mutation, and applied-cursor update.
- Contiguous company and entity revision checks; exact duplicate event replay is idempotent; unknown or changed replays stop sync.
- Partial update payloads are merged; deletes are retained as tombstones.
- Explicit entity/schema allowlist for all 38 registered GM delivery entities.
- Strict complete-projection and partial-update validation.
- Full synchronous commits and foreign-key enforcement.
- SQLCipher-only production open, with no plaintext fallback.
- Linux Secret Service key-store adapter prototype with fail-closed error handling and mocked adapter contract tests.
- macOS login-Keychain adapter prototype with local-only item scope, PyObjC status handling, mocked contract tests and a live round-trip smoke test.
- Temporary Linux live-provider verification utility for persistence, locked-vault handling and cleanup.

## Validation boundary

Linux CI tests use a mocked Secret Service provider. They verify key creation/retrieval, idempotent lookup, locked collection/item handling, duplicate record rejection, malformed key rejection, and identifier validation. They do not prove real KWallet persistence or desktop-session unlock behavior.

The Linux live utility must be run on the actual supported EndeavourOS/KDE desktop. It creates a temporary test item only and requires explicit cleanup after persistence testing.

macOS tests include mocked Security.framework contract tests and a live temporary-item round trip on a hosted macOS runner. They verify key creation/retrieval, duplicate-item race handling, locked-session error handling, malformed data rejection, identifier validation and local login-Keychain query behavior. They do not prove all user-facing login-Keychain prompts or final signed-app entitlements.

## Remaining before desktop integration

1. Verify Linux against a real Secret Service provider on EndeavourOS/KDE, including persistence after logout/reboot and locked-vault behavior.
2. Verify macOS login-Keychain behavior on actual supported Intel and Apple Silicon machines, including lock/unlock and restart persistence; review migration to the data-protection Keychain once app signing entitlements are established.
3. Integrate the bootstrap/per-installation locks and non-secret installation record, then add first-run/normal-open orchestration.
4. Define and implement separately protected recovery material, encrypted backup, restore and key rotation.
5. Add typed relational projections and full aggregate/foreign-key validation.
6. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
7. Add process-crash, disk-full, corruption, power-loss and recovery tests.
8. Integrate with Linux/macOS application shells and test offline operation end to end.

Production replicas remain disabled. Android delivery and inbound business writes remain disabled. The test-only SQLite adapter must never be exposed by a production application entry point.
