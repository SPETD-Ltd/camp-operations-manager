# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements a durable local snapshot staging/install path and a contiguous, idempotent delta journal. It does not yet provide the desktop UI, network transport, OS credential-store integration, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a future Linux/macOS OS-key-store adapter. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The client registry explicitly mirrors all 38 backend GM delivery entity policies at schema version 1. The backend policy map was compared directly during this implementation.

The current development machine does not have a Python SQLCipher driver installed. Therefore no production local database can yet be created with this package. Selecting and packaging a maintained SQLCipher driver, OS key storage, and encrypted backup flow are release gates.

## Implemented guarantees

- Fixed-page snapshot staging with exact ordinal, identity, schema, page-envelope metadata and page checks.
- Canonical UTF-8 JSON manifest SHA-256 compatible with the server snapshot implementation.
- Idempotent page retry; conflicting replay is rejected.
- Atomic replacement of active local entity projections only after complete manifest verification.
- Explicit `awaiting_snapshot_ack` state; deltas are blocked until the exact snapshot acknowledgement is recorded locally.
- Transactional delta journal, entity projection mutation, and applied-cursor update.
- Contiguous company and entity revision checks; exact duplicate event replay is idempotent; unknown or changed replays stop sync.
- Partial update payloads are merged; deletes are retained as tombstones.
- Explicit entity/schema allowlist supplied by the application; unknown schema fails closed.
- Full synchronous commits and foreign-key enforcement.

## Remaining before desktop integration

1. Register and test the full approved entity/schema registry from the backend policy definitions.
2. Add per-entity payload validators, typed relational projections, and aggregate/foreign-key validation.
3. Package SQLCipher for supported Linux/macOS targets and verify encryption with integration tests.
4. Add OS key-store adapters, device credential storage, encrypted backups, and restore reconciliation.
5. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
6. Add process-crash, disk-full, corruption, and cross-platform integration tests.
7. Integrate with the Linux/macOS application shells. Keep Android and inbound writes disabled.

The test-only SQLite adapter must never be exposed by a production application entry point.
