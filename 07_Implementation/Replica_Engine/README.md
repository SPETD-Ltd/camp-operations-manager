# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements durable local snapshot staging/install, a contiguous idempotent delta journal, and strict backend-delivery payload validation. It does not yet provide the desktop UI, authenticated network transport, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a platform credential-store adapter. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The SQLCipher runtime and OS credential-store adapters are separate workstreams. No production local replica is enabled by this package.

## Bootstrap and installation identity

The non-secret per-installation record, its strict schema and crash-safe update contract are documented in [INSTALLATION_IDENTITY.md](INSTALLATION_IDENTITY.md). The record is not a credential store or a first-run state machine. The orchestrator must verify database/key consistency while holding the bootstrap lock.

## Replica process locking

Two lock scopes are provided because a brand-new installation does not yet have an installation UUID:

1. **Bootstrap lock:** `ReplicaBootstrapLock` takes a fixed directory-wide lock while the application reads or creates the non-secret installation record. This prevents two first-run processes from generating different installation UUIDs and racing against the same database path.
2. **Installation lock:** `ReplicaInitializationLock` takes an exclusive lock scoped to the canonical installation UUID. It protects key/database initialization, normal open hand-off, restore, rotation and other operations that must not race on that installation.

Use one consistent lock order: acquire the bootstrap lock first, read/create the installation record, then acquire the UUID-scoped installation lock. For a read-only normal open, release the bootstrap lock after the installation lock is held. For first-run, key rotation, restore or any operation that changes the installation record, retain both locks until the record update and database operation are complete. Never release the bootstrap lock and later reacquire it while holding the installation lock; that would reverse the lock order and can deadlock.

Example:

```python
from camp_replica import ReplicaBootstrapLock, ReplicaInitializationLock

with ReplicaBootstrapLock(app_data_directory, timeout=30.0):
    installation_id = read_or_create_installation_record(app_data_directory)
    with ReplicaInitializationLock(
        app_data_directory,
        installation_id,
        timeout=30.0,
    ):
        # Check database/key consistency and perform one lifecycle action.
        ...
```

The application data lock directory must be an absolute path and is created/restricted to mode `0700`; each lock file is opened without following symlinks where supported, checked for safe ownership/type, and restricted to mode `0600`. Lock files contain no secrets and are deliberately retained after release. Unlinking a lock file while another process may be waiting can create two separate inodes and defeat mutual exclusion.

The kernel releases locks automatically when a process exits or crashes. A waiting process can use a finite timeout and receives a typed `ReplicaLockTimeout` rather than proceeding without the lock. The implementation targets Linux and macOS POSIX `flock`; Windows is not a production target for the first GM desktop release.

These are locking primitives only. First-run/normal-open orchestration must still check the installation record, database file and matching credential record while holding the appropriate locks. It must never create a replacement key for an existing encrypted database.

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

## Validation boundary

The process-lock contract tests cover private directory/file permissions, bootstrap-lock serialization, per-installation isolation, same-installation contention, timeout behavior, release after process termination, symlink rejection, and input validation. CI runs the tests on both Ubuntu 24.04 and macOS 15. Windows is not a supported production target.

## Remaining before desktop integration

1. Add first-run/normal-open orchestration that reads/creates the installation record and checks database/key consistency while holding the locks.
2. Package SQLCipher for supported Linux/macOS targets and verify encryption with integration tests.
3. Add OS credential-store adapters, device credential storage, encrypted backups, restore and key rotation.
4. Add typed relational projections and full aggregate/foreign-key validation.
5. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
6. Add process-crash, disk-full, corruption, power-loss and recovery tests.
7. Integrate with Linux/macOS application shells and test offline operation end to end.

Production replicas remain disabled. Android delivery and inbound business writes remain disabled. The test-only SQLite adapter must never be exposed by a production application entry point.
