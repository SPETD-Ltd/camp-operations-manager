# Camp Operations Manager — Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package implements durable local snapshot staging/install, a contiguous idempotent delta journal, and strict backend-delivery payload validation. It does not yet provide the desktop UI, network transport, OS credential-store integration, domain-specific relational projections, or full aggregate-reference validation.

## Security boundary

Production opening is deliberately SQLCipher-only via `ReplicaStore.open_encrypted()`. It requires a 32-byte random key supplied by a future Linux/macOS OS-key-store adapter. It refuses to fall back to standard SQLite if SQLCipher is unavailable. `from_connection_for_tests()` is for automated tests only and creates an unencrypted in-memory database. Never use it for company data.

The encrypted runtime is pinned to [rotki-pysqlcipher3 2026.12.1](https://pypi.org/project/rotki-pysqlcipher3/2026.12.1/). Its distribution name differs from its import name: the application imports `sqlcipher3`. The release bundles SQLCipher 4.21.0 and OpenSSL 3.5.10, and publishes attested wheels for CPython 3.14 on Linux x86_64/aarch64, macOS x86_64/arm64, and Windows x86_64. The five supported wheel artifacts are SHA-256 pinned in `requirements-encrypted.txt`; the CI workflow installs with pip hash checking enabled.

Install the replica package and encrypted runtime with:

```bash
python -m pip install -e .
python -m pip install --require-hashes -r requirements-encrypted.txt
```

The encrypted runtime requires CPython 3.14. The application must obtain the 32-byte key from the platform credential store; this package does not generate, derive, log, or persist it. The database remains unavailable if SQLCipher or the key is unavailable.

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

## Validation

A dedicated GitHub Actions workflow installs the hash-pinned SQLCipher wheel and exercises real encrypted-file creation, persistence, ciphertext-at-rest checks, correct-key reopening, and wrong-key rejection across Linux, macOS and Windows targets.

## Remaining before desktop integration

1. Implement Linux/macOS OS key-store adapters and secure device-credential storage.
2. Define encrypted backup, restore and key-rotation/recovery procedures.
3. Add typed relational projections and full aggregate/foreign-key validation.
4. Add authenticated HTTP transport for GM snapshot/page/ack and the versioned delta contract.
5. Add process-crash, disk-full, corruption, power-loss and recovery tests.
6. Integrate with the Linux/macOS application shells and test offline operation end to end.

The test-only SQLite adapter must never be exposed by a production application entry point. Android delivery and inbound business writes remain disabled.
