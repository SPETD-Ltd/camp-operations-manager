# Camp Operations Manager: Local Replica Engine

**Status: Phase B foundation, not production-enabled.** This package provides durable local snapshot staging and installation, a contiguous idempotent delta journal, payload validation, and a durable cross-aggregate reference index. It is not yet integrated into the desktop application and must not be used as a production company-data store until the release gates below are complete.

## Security boundary

Production opening is deliberately SQLCipher-only through `ReplicaStore.open_encrypted()`. The method imports `sqlcipher3`, requires a 32-byte random key, and refuses to fall back to standard SQLite. The test-only `from_connection_for_tests()` adapter uses ordinary SQLite in memory and must never be exposed by a production application entry point.

**Packaging remains a release gate:** `pyproject.toml` now pins SQLCipher 0.6.5 and keyring 25.7.0, but a supported-platform transitive installation lock and release-build verification are still required. SQLCipher 0.6.2 and later provide self-contained wheels; the approved build must still be verified on every shipped Linux/macOS target before encrypted storage can be enabled. The first OS-key-store layer now exists in `camp_replica/key_store.py`: it provisions one random 256-bit key per canonical desktop device UUID, serializes first-run creation with a symlink-resistant local lock, reads the stored value back before accepting it, and never silently replaces a missing key during normal loading. Production construction checks the active keyring backend against an explicit allowlist: macOS Keychain, Linux Secret Service (including libsecret), or KDE KWallet. Null, plaintext-file, third-party, and unsupported-platform backends are rejected. The adapter is not yet wired into a desktop application entry point, and platform-native integration still requires release-build verification.

The client schema registry currently mirrors all 38 backend GM delivery entity policies at schema version 1. The registry and delivery-contract metadata have automated conformance tests.

## Implemented guarantees

- Fixed-page snapshot staging with exact ordinal, identity, schema, page-envelope metadata and page checks.
- Enforces the server snapshot contract limits of 100,000 items, 500 items per page, and a 64 MiB canonical UTF-8 manifest before staging.
- Canonical UTF-8 JSON manifest SHA-256 compatible with the server snapshot implementation.
- Idempotent page retry; conflicting replay is rejected.
- Explicit, idempotent cancellation of receiving snapshots; installed baselines cannot be cancelled.
- Atomic snapshot replacement only after complete manifest verification.
- Snapshot-wide two-pass reference indexing, independent of manifest ordering.
- Durable reference-link states for resolved, pending (visibility/order may withhold the target), and external references.
- Company and same-item identity checks for declared references; duplicate nested target IDs are rejected.
- Transactional delta journal, entity projection mutation, reference-index mutation, and applied-cursor update.
- Contiguous company and entity revision checks; exact duplicate event replay is idempotent; unknown or changed replays stop sync.
- Partial update payloads are merged; deletes are retained as tombstones.
- Explicit entity/schema allowlist and per-entity payload validation; unknown schema fails closed.
- Cross-document validation for Task child/project ownership and dependency endpoints, stock returns (including unique original-issue movement lines per return), stock transfers (including lifecycle and dispatch audit evidence, uppercase company-unique transfer codes checked before dispatch movement validation, distinct source/destination locations, positive unique line numbers, unique item/condition/container/unit buckets, positive finite dispatched quantities, non-empty units, valid stock/container conditions, item company/base-unit consistency and full/empty-container whole-quantity rules) and receipts (including required header, line-reference and posting audit evidence, uppercase company-unique receipt codes, lifecycle evidence, ledger-link consistency (including receipt transaction company/type/lifecycle checks while the parent transfer is pending), positive finite received quantities, valid stock/container conditions, unique dispatched-line references, receipt-item company checks and required local checks performed even while transfer references are pending, plus full/empty-container whole-quantity rules), transfer discrepancies and confirmed losses (including uppercase company-unique codes checked even while transfer references are pending, required reporting evidence, minimum reason-detail length, reviewer/poster/canceller audit evidence, positive unique line-number constraints, line-local quantity/item/reference checks even while the parent transfer is pending, and item company/base-unit consistency), tool custody events, stock requests (including positive unique line-number constraints), reservations, issues and stock returns (including item company/base-unit consistency and full/empty-container quantity rules), goods receipts (including positive unique line-number constraints), stock counts (including positive unique line numbers and unique item/condition/container buckets), stock adjustments (including positive unique line numbers, unique directional item buckets and posting-link lifecycle consistency), and container reclassification (including lifecycle evidence, unique item and line-number constraints, item company/base-unit checks and whole full-to-empty container quantities whenever item metadata is available, including before posting). Source-document lifecycle evidence, quantity finiteness/bounds, item base-unit consistency, full/empty-container whole-quantity rules, reason-to-direction rules, and exact ledger movement correspondence are checked wherever those facts are present in the approved projection. Draft and reviewed stock-count lines are validated before posting as well.
- Cross-document checks run within the same transaction as snapshot installation, legacy-store index rebuild, or relevant delta application. Failed validation rolls back the affected operation.
- Versioned local-store schema migration and fail-closed rebuilding of reference indexes for legacy stores.
- Full synchronous commits and SQLite foreign-key enforcement.
- Authenticated GM desktop HTTP transport for snapshot creation, fixed-page reads, snapshot acknowledgement, company-revision delta pulls, and delta acknowledgement. HTTPS is required outside loopback development; bearer and device credentials are sent separately, responses are bounded, and credentials are excluded from transport error messages.
- GM snapshot/delta orchestration that resumes locally staged pages, checks server page metadata against the staged manifest, installs the verified snapshot before acknowledging it, and applies delta batches transactionally before server acknowledgement. Delta feed and acknowledgement responses are bound to the registered device; an acknowledgement must confirm the exact requested revision before the local acknowledged cursor advances. A lost acknowledgement response is retried from the durable locally applied cursor. If the server rejects a restored local cursor during delta pull (HTTP 409) or pending acknowledgement (HTTP 409/422), the client attempts replacement from a fresh server snapshot. Before staging, it rejects any snapshot older than the maximum locally applied or acknowledged revision, including when an installed snapshot's acknowledgement is rejected; both server and local store also reject snapshots that would move their respective revision cursors backwards. Sync runs are serialized with a per-replica advisory file lock on supported Linux/macOS systems, preventing a second desktop process from deleting or modifying a snapshot stage while another process is actively syncing. The lock is released automatically when the process exits; in-memory test stores do not create lock files.

The validators intentionally enforce only deterministic relationships available in the approved GM projection. They do not claim to validate history-wide stock totals, backend-only actor identities, or historical state transitions where the required complete history is not guaranteed.

## Remaining before production desktop integration

1. Produce a supported-platform transitive dependency lock for the pinned SQLCipher/keyring runtime; verify encrypted file creation, ciphertext at rest, key rejection, and reopen/persistence in release builds on every supported Linux/macOS target.
2. Integrate and verify the OS-key-store adapter in the desktop app, then define device credential storage, key rotation/recovery policy, encrypted backup creation and restore tooling. Server-cursor reconciliation after restoring an older replica is implemented, but encrypted backup handling and its end-to-end recovery workflow remain release gates.
3. Add process-crash, disk-full, corruption, backup/restore, and cross-platform integration tests for the new transport and orchestration. The sync lock is a local-process coordination safeguard, not a substitute for those recovery tests.
4. Complete the desktop application integration, secure credential/key lifecycle, and operational recovery UX.
5. Decide whether typed local relational projections are needed for query performance and application ergonomics. Do not weaken the generic journal, snapshot, transaction, or reference-index guarantees.
6. Keep Android delivery and inbound replica writes disabled until separately specified, authorised, and tested.

## Validation boundary

The backend PostgreSQL models, constraints, triggers, serializers and delivery policies remain authoritative. Local validation is a defensive replica-integrity layer, not a replacement for backend enforcement.

A reference marked pending is not automatically corrupt: the target may be withheld by its independent permission/scope policy or may arrive in a later delta. A pending reference must be retained and rechecked when relevant target data arrives. External references are tracked without requiring the target in the local replica.

History-wide quantities, reservation availability, actor separation requiring user/membership data, and comparisons of historical events against today's mutable asset state remain outside the current validation boundary. Do not infer these guarantees from a reference being marked resolved.

The package is still a development foundation. Production sync must remain disabled until dependency packaging, key management, transport, recovery, integration testing, and application-level controls are complete.
