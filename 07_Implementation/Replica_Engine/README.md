# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements durable local snapshot staging/install, a contiguous idempotent delta journal, and strict backend-delivery payload validation. It does not yet provide the desktop UI, authenticated network transport, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a platform credential-store adapter. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The SQLCipher runtime and OS credential-store adapters are separate workstreams. No production local replica is enabled.

## Bootstrap and installation identity

`InstallationRecordStore` manages a small non-secret JSON record in the absolute, private application-data directory. It stores only:

- a random installation UUID;
- the current database key version;
- a format version;
- an `initializing` or `ready` state;
- creation/update timestamps.

It never stores the database key, recovery material, company name, employee name or device secret. The record is limited to a small fixed size, rejects duplicate/unknown JSON fields, invalid UUIDs, invalid versions, unsafe file types and symlinks, and is restricted to mode `0600`. Updates use a temporary file, file `fsync`, atomic replacement and directory `fsync`.

All record operations require the matching `ReplicaBootstrapLock`. The bootstrap lock serializes the first creation of an installation UUID, before a UUID-scoped lock can exist. The record starts in `initializing`; the application may mark it `ready` only after it has safely created/opened the SQLCipher database and verified the installation identity.

Example:

```python
from camp_replica import (
    InstallationRecordStore,
    ReplicaBootstrapLock,
    ReplicaInitializationLock,
)

records = InstallationRecordStore(app_data_directory)
with ReplicaBootstrapLock(app_data_directory, timeout=30.0) as bootstrap:
    record = records.create_initializing_if_absent(bootstrap)
    with ReplicaInitializationLock(
        app_data_directory,
        record.installation_id,
        timeout=30.0,
    ):
        # Orchestration must inspect DB/key state before doing anything.
        ...
```

The record store is deliberately not the first-run state machine. The caller must check whether a database already exists and whether the matching credential exists before deciding whether key creation is safe. A record or database without its matching key is a recovery condition, not permission to generate a replacement key. A record in `initializing` state may represent an interrupted first run and can be resumed only after the orchestrator has proved that no existing encrypted data would be orphaned.

## Replica process locking

Two lock scopes are provided because a brand-new installation does not yet have an installation UUID:

1. **Bootstrap lock:** `ReplicaBootstrapLock` takes a fixed directory-wide lock while the application reads or creates the non-secret installation record. This prevents two first-run processes from generating different installation UUIDs and racing against the same database path.
2. **Installation lock:** `ReplicaInitializationLock` takes an exclusive lock scoped to the canonical installation UUID. It protects key/database initialization, normal open hand-off, restore, rotation and other operations that must not race on that installation.

Use one consistent lock order: acquire the bootstrap lock first, read/create the installation record, then acquire the UUID-scoped installation lock. For a read-only normal open, release the bootstrap lock after the installation lock is held. For first-run, key rotation, restore or any operation that changes the installation record, retain both locks until the record update and database operation are complete. Never release the bootstrap lock and later reacquire it while holding the installation lock; that would reverse the lock order and can deadlock.

The application data lock directory must be an absolute path and is created/restricted to mode `0700`; each lock file is opened without following symlinks where supported, checked for safe ownership/type, and restricted to mode `0600`. Lock files contain no secrets and are deliberately retained after release. Unlinking a lock file while another process may be waiting can create two separate inodes and defeat mutual exclusion.

The kernel releases locks automatically when a process exits or crashes. A waiting process can use a finite timeout and receives a typed `ReplicaLockTimeout` rather than proceeding without the lock. The implementation targets Linux and macOS POSIX `flock`; Windows is not a production target for the first GM desktop release.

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
- Bootstrap and per-installation POSIX process locks with restrictive permissions, symlink refusal, timeout handling and crash-release behavior.
- Atomic non-secret installation record with strict schema validation and crash-safe replacement.

## Validation boundary

The process-lock contract tests cover private directory/file permissions, bootstrap-lock serialization, per-installation isolation, same-installation contention, timeout behavior, release after process termination, symlink rejection, and input validation. The installation-record contract tests cover atomic creation/update, permission hardening, bootstrap-lock enforcement, duplicate/unknown JSON fields, invalid identity/state/version/timestamps, symlink refusal and failed-write cleanup. CI runs both suites on Ubuntu 24.04 and macOS 15. Windows is not a supported production target.

## Remaining before desktop integration

1. Add first-run/normal-open orchestration that reads/creates the installation record and checks database/key consistency while holding the locks.
2. Bind the installation UUID and key version into the encrypted database metadata, then verify both on every open.
3. Package SQLCipher for supported Linux/macOS targets and verify encryption with integration tests.
4. Integrate the Linux/macOS credential-store adapters with first-run and normal-open orchestration.
5. Define and implement encrypted backup, restore and key rotation with separate recovery custody.
6. Add typed relational projections and full aggregate/foreign-key validation.
7. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
8. Add process-crash, disk-full, corruption, power-loss and recovery tests.
9. Integrate with Linux/macOS application shells and test offline operation end to end.

Production replicas remain disabled. Android delivery and inbound business writes remain disabled. The test-only SQLite adapter must never be exposed by a production application entry point.
