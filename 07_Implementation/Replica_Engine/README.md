# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements durable local snapshot staging/install, a contiguous idempotent delta journal, and strict backend-delivery payload validation. It does not yet provide the desktop UI, network transport, OS credential-store integration, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a platform credential-store adapter, plus the canonical installation UUID and key version from the non-secret installation record. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The encrypted runtime is pinned to [rotki-pysqlcipher3 2026.12.1](https://pypi.org/project/rotki-pysqlcipher3/2026.12.1/). Its distribution name differs from its import name: the application imports `sqlcipher3`. The release bundles SQLCipher 4.21.0 and OpenSSL 3.5.10, and publishes attested wheels for CPython 3.14 on Linux x86_64/aarch64, macOS x86_64/arm64, and Windows x86_64. The five supported wheel artifacts are SHA-256 pinned in `requirements-encrypted.txt`; the CI workflow installs with pip hash checking enabled.

Install the replica package and encrypted runtime with:

```bash
python -m pip install -e .
python -m pip install --require-hashes -r requirements-encrypted.txt
```

The encrypted runtime requires CPython 3.14. The application must obtain the 32-byte key from the platform credential store; this package does not generate, derive, log, or persist it. The database remains unavailable if SQLCipher or the key is unavailable.

## Installation identity binding

Every encrypted database now contains a local-only `replica_installation` record with a singleton installation UUID and key version. Production opening requires both values and verifies them against the database before returning a store. Reusing a valid key with a different installation UUID or key version is rejected.

Any pre-existing encrypted database without installation identity metadata is rejected, including an empty database with zero application tables. A new first-run attempt writes a small private `replica.db.initializing` sidecar to a unique temporary file, fsyncs it, and atomically publishes it before creating the database file. A crash during marker writing can leave an untrusted temporary file, but never a partially written authority marker. The sidecar contains only the installation UUID, key version and format version. Its HMAC-SHA256 uses a dedicated 32-byte authentication subkey derived from the SQLCipher key with HKDF-SHA256 (RFC 5869), using fixed protocol-specific salt and info values. The raw SQLCipher key is never used directly as the HMAC key, and neither key is written to the sidecar. If the process stops after the database file is created but before the installation identity is committed, the next startup may resume only when that marker authenticates for the exact installation and key version. The marker is removed and its parent directory synchronized only after the database identity and schema initialization succeed. An empty pre-existing database without this authenticated marker remains rejected. The application must not silently adopt an older/unidentified database into a new installation. A missing or mismatched identity is a recovery/migration condition, not permission to create a replacement key. If the marker remains but both the installation record and database are absent, bootstrap stops for explicit recovery rather than creating a new installation UUID or credential. Likewise, if an `initializing` record and marker remain but the matching credential-store key is missing, bootstrap refuses to create a replacement key: publication of the marker proves the original key had already been persisted and read back.

On Linux and macOS, the database must live inside an absolute application-data directory owned by the current user with mode `0700`; the database file is created/restricted to mode `0600`. Symlink database paths and hard-linked database files are rejected. The directory must be private before the database is opened. Windows is currently a SQLCipher wheel-validation target only; inherited NTFS ACLs are not yet a production security boundary, and a Windows desktop client is not approved.

The installation UUID and key version are non-secret metadata. They must match the separate installation record and the credential-store item. The key itself remains only in the OS credential store and SQLCipher's in-memory key configuration.

## First-run and normal-open orchestration

`ReplicaBootstrapper` composes the installation record, credential store, process locks and SQLCipher opener into one fail-closed state machine. It accepts the record store, key store and lock factories as injected dependencies. This keeps the state machine testable without requiring a live desktop wallet in CI; the concrete Linux/macOS composition is supplied by the credential-store, lock and installation-record adapters in the companion draft PRs.

The opening sequence is:

1. Acquire the directory-wide bootstrap lock.
2. Read the non-secret installation record and inspect the database path without following symlinks.
3. If both record and database are absent, persist an `initializing` record **before** creating or retrieving a key.
4. Acquire the UUID-scoped installation lock while retaining the bootstrap lock.
5. Recheck the database path, then retrieve the exact key version from the OS credential store.
6. Create a key only if the record is still `initializing` and the database file is confirmed absent.
7. Open the database through SQLCipher with the installation UUID and key version.
8. Verify the encrypted database identity. Only then transition the record to `ready`.
9. Release both locks after the encrypted connection is established.

The state machine refuses to:
- create a new key when a database file already exists but its matching key is missing;
- create a new empty database for a `ready` installation whose database is missing or empty;
- adopt a database that exists without an installation record;
- continue when the credential service is locked/unavailable;
- open a database whose encrypted installation UUID or key version differs from the record.

An interrupted first run is resumable. If the record is `initializing`, the database is absent and the credential item exists, the existing key is reused. If the database exists and the key exists, SQLCipher must successfully open it and verify the embedded identity before the record can become `ready`. A missing key while the database exists always becomes a recovery condition.

The bootstrapper deliberately does not implement restore, recovery-key custody or key rotation. The separate verified encrypted-backup primitive is documented below; restore and production scheduling remain release gates. The production desktop entry point must compose it with the real OS credential-store adapter, `InstallationRecordStore`, `ReplicaBootstrapLock` and `ReplicaInitializationLock`; this orchestration prototype alone does not enable production replicas.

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
- Strict complete-projection and partial-update validation, including field allowlists, nested line allowlists, nullability, UUIDs, timestamps, decimals, and visibility markers.
- Full synchronous commits and foreign-key enforcement.
- SQLCipher-only production open, with no plaintext fallback.
- Installation UUID and key-version binding inside the encrypted database.
- Private POSIX database path and file-permission checks, with symlink/hard-link refusal.
- Fail-closed first-run/normal-open orchestration with crash-resume handling and no replacement-key generation for an existing database.

## Validation

A dedicated GitHub Actions workflow installs the hash-pinned SQLCipher wheel and exercises real encrypted-file creation, persistence, ciphertext-at-rest checks, correct-key reopening, wrong-key rejection, installation UUID/key-version mismatch rejection, private file permissions, symlink refusal and fail-closed handling of unidentified existing databases across Linux, macOS and Windows targets. POSIX-only permission/symlink checks are skipped on Windows, which remains a packaging-validation target rather than a production desktop target.

The first-run orchestration tests use fake credential/record/lock providers with the real SQLCipher opener. They cover new installation, repeat open, interrupted first-run resumption, missing-key recovery decisions, locked/unavailable credential services, database identity/key-version mismatches, unsafe paths and failure during the final `ready` transition.

## Remaining before desktop integration

1. Integrate the Linux/macOS credential-store adapters with the installation record and lock primitives.
2. Implement first-run/normal-open orchestration that verifies the installation record, encrypted database and credential key as one state machine.
3. Implement and test restore, backup scheduling/retention, and key-rotation/recovery procedures with separately approved recovery custody.
4. Add typed relational projections and full aggregate/foreign-key validation.
5. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
6. Add process-crash, disk-full, corruption, power-loss and recovery tests.
7. Integrate with the Linux/macOS application shells and test offline operation end to end.

The test-only SQLite adapter must never be exposed by a production application entry point. Android delivery and inbound business writes remain disabled.


## Encrypted backup primitive (not production-enabled)

The encrypted backup primitive is an experimental Linux/macOS implementation and is **not production-enabled**. It requires the matching installation lock to remain held for the entire operation and authenticates the supplied 32-byte key against the exact key used to open the live ReplicaStore handle. The online backup reads from that already-open SQLCipher connection; it does not reopen the live database pathname to authenticate the key.

### Destination publication boundary

Backup publication opens the existing destination directory with no-follow directory flags, retains that directory descriptor for the operation, and uses descriptor-relative operations for temporary files, hashing, publication, manifest writes, cleanup and directory synchronization. The directory's device/inode identity, owner and private mode are rechecked at publication boundaries. Replacing the destination pathname cannot redirect writes into the replacement directory: operations remain anchored to the originally opened directory and the operation fails when the pathname no longer identifies it.

SQLCipher accepts a pathname rather than an already-open file descriptor. The current adapter therefore supplies a descriptor-anchored child path through /proc/self/fd/<fd>/... on Linux and /dev/fd/<fd>/... on macOS. This must be validated with the exact pinned SQLCipher wheel on each supported native platform before production use. No path-based fallback is permitted. Backup creation fails closed when the required descriptor-relative operations or descriptor-path adapter are unavailable.

Final artifact names are published with no-overwrite hard-link creation followed by removal of the temporary name. This requires the destination filesystem to support hard links. If it does not, backup creation fails closed. The database is synchronized before publication; the directory is synchronized after database publication; the manifest is written and synchronized separately and published last; the directory is synchronized again. The manifest includes the encrypted database's byte length and SHA-256 digest, and never includes key material.

### Interrupted operations

An abrupt process stop can leave a temporary file, a temporary/final hard-link pair, a database without its manifest, or a complete database/manifest pair whose final directory synchronization was interrupted. A database without a manifest is deliberately **not deleted automatically**: it may be a complete encrypted backup. Temporary and orphan artifacts require deterministic inventory and explicit reconciliation before this feature can be enabled for production.

A read-only inventory API, inspect_encrypted_backup_directory, classifies manifest-consistent database/manifest pairs, orphan databases, orphan manifests, temporary artifacts, invalid pairs and unexpected entries using the same anchored directory descriptor. It verifies the manifest's structure and the database byte length/digest, but cannot authenticate SQLCipher content without the installation key. If a process stops after the atomic hard-link creation but before temporary-name removal, inventory accepts the two names only when the exact matching temporary alias and final artifact are the same private inode with exactly two links. It reports the temporary alias and still classifies the database as an orphan or the database/manifest pair as consistent. It never deletes, overwrites or repairs artifacts. Process-crash tests cover a temporary database before publication, both hard-link publication interruption windows, a database published without its manifest, and a consistent pair after manifest publication.

The implementation does not yet claim power-loss durability on every filesystem, native macOS validation, full crash-boundary recovery, restore, key escrow, retention, scheduling or off-device backup. The operator must select an existing destination on separate backup storage. The primitive can reject the live application-data directory, but cannot prove that two different paths are physically separate devices.

Windows remains a SQLCipher packaging-validation target only. Backup creation requires the POSIX installation-lock and descriptor-relative filesystem adapters and is not enabled on Windows. Recovery-key custody and restore remain separate decisions for the two authorized GMs.
