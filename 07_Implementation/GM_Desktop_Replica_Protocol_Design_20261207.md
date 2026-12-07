# Camp Operations Manager — GM Desktop Replica Protocol and Local Store Design

**Date:** 7 December 2026
**Status:** Protocol design and first GM server-bootstrap slice implemented. This does not enable inbound writes or production client use.
**Target devices:** The two authorised GM desktop installations only (`gm_desktop`).
**Operating requirement:** Both desktops remain useful through extended network outages and reconcile safely when connectivity returns.

## 1. Purpose and non-negotiable boundaries

The two GM desktops need durable company-wide operational replicas. They are not ordinary filtered Android caches and must not be implemented by enabling the Android feed. A GM device receives the company-wide operational projection only after normal user authentication, device credential authentication, and the explicit company-level `sync.replica.full` grant.

The central PostgreSQL database remains the authority for accepted business state. A local replica is a durable working copy, not permission to overwrite the server. Local work must survive application closure, machine restart, network loss, retry, and lost acknowledgement responses. Transmission is not acceptance.

The following boundaries remain mandatory:

- Only the two explicitly authorised GM desktop installations may receive the full company replica. Android and ordinary workstation clients remain filtered by their own future scope policies.
- No public server exposure and no requirement for continuous network access during normal camp operations.
- No last-write-wins resolution for business records. Concurrent GM edits must be preserved and surfaced as conflicts.
- Server business rules, permissions, tenant integrity, audit, and authoritative stock/payroll rules are never bypassed by a local client.
- Payroll, NPF/TIN, private medical, authentication credentials, security administration, and document binaries are not automatically included merely because an entity has a sync policy. Each data class needs an explicit decision and projection.
- Android entity delivery remains disabled. Inbound changes remain unprocessed until the server-side business-rule processor and conflict contract are complete.

## 2. Verified current foundation and gaps

The backend already has:

- Device registration for `gm_desktop` and `android`, installation identity, a hashed device credential, credential rotation, revocation, membership binding, and audit events.
- A company-wide outbox with monotonic `company_revision`, per-entity revisions, transactional event creation, source-device attribution, and preserved inbound change records.
- A legacy GM pull endpoint at `GET /sync/devices/{device_id}/changes` and acknowledgement endpoint at `POST /sync/devices/{device_id}/acknowledge`. They require `sync.replica.full` and expose the raw company outbox, not the Android filtered feed.
- An Android-only staged snapshot implementation using PostgreSQL `REPEATABLE READ`, immutable stored pages, manifest SHA-256, expiry, explicit page-read tracking, entitlement revalidation, and acknowledgement before delta activation.
- A durable incoming change ledger and conflict model. Received changes are not equivalent to accepted business mutations.
- Thirty-eight registered sync entity policies. All current Android delivery flags are false. Most inbound policy flags are false; the few currently schema-accepted inbound types still have no business processor and must not be described as accepted writes.

The GM desktop path is not yet complete:

1. There is no GM snapshot/bootstrap endpoint. A new desktop cannot safely build a complete local baseline from the delta feed.
2. The existing snapshot service rejects non-Android devices and its manifest model map covers only eight entity types.
3. The shared scope resolver and serializer currently cover only 28 of the 38 registered policy entities. The missing types are `department`, `employment_assignment`, `position`, `reference_category`, `reference_item`, `reference_item_version`, `project_department_assignment`, `project_site_assignment`, `project_team_appointment`, and `site`.
4. The Linux and macOS client directories are empty. No local replica database, atomic snapshot installer, durable event apply journal, or acknowledgement-after-commit client exists.
5. The inbound API records submissions as `received`; it does not apply them to business tables. The conflict model has no complete two-GM decision workflow.
6. Producer coverage across every operational domain and every mutation path is not yet complete. A client must not infer that a registered policy means all mutations for that entity are emitted.

The existing Android snapshot is a useful implementation reference, not a GM snapshot that can simply be switched on. GM bootstrap must use its own explicit full-replica permission boundary and manifest contract.

## 3. Device identity and access contract

Every GM installation has a stable random `installation_id` generated once and stored locally. Registration binds it to the authenticated user's active company membership. The server-issued device ID and device credential are stored separately from ordinary application preferences.

Requests require both:

- the normal authenticated user session, which is revalidated server-side; and
- the device credential in `X-Sync-Device-Token`, checked against the stored hash and revocation state.

Every full-replica operation rechecks that the device belongs to the authenticated membership and that the user still has company-level `sync.replica.full`. `sync.connect` alone is not sufficient. Revocation, membership removal, or loss of the full-replica grant blocks further transfer. The client must treat authentication or entitlement failure as a stop condition, not retry indefinitely with cached credentials.

Device credentials must be stored in the operating system's secure credential store where available. They must never be written to logs, ordinary config files, crash reports, or the local event journal. Credential rotation must be an explicit authenticated workflow. Local database encryption keys must be independent of device credentials and protected by the OS key store or an approved equivalent.

## 4. Canonical GM snapshot bootstrap

### 4.1 Snapshot creation

A GM snapshot is built from one PostgreSQL `REPEATABLE READ` transaction. The server captures company revision `R` from `sync_company_sequences` in that same MVCC view and creates a deterministic manifest of every currently supported company-wide GM projection.

The snapshot must:

- require an active `gm_desktop` device and `sync.replica.full`;
- use an explicit GM projection registry, not the Android `android_enabled` flag;
- include only approved operational entity projections and their explicitly registered aggregate children;
- sort entities deterministically by entity type and stable entity ID, with child arrays ordered by their domain line number or stable key;
- include each entity's identity, projection schema version, current entity revision, and canonical payload;
- exclude free-text and sensitive fields unless a separate policy explicitly permits them;
- be immutable after staging and page through stored snapshot items, never re-query live rows for page content;
- publish an item count, snapshot revision, expiry, schema/projection version, and SHA-256 manifest digest.

The current 38-policy registry is not yet sufficient to claim a complete baseline. Snapshot staging must fail closed if any enabled entity lacks a model, scope/authority rule, canonical serializer, or aggregate child loader. No silent omission of an entity type is allowed.

### 4.2 Client installation

The desktop downloads all fixed snapshot pages into a staging database or staging namespace. It verifies:

- every ordinal is present exactly once and in order;
- entity identities are unique within the manifest;
- each payload matches its declared entity schema version;
- item count and canonical manifest digest match the server metadata;
- all required aggregate children are present and parent references are valid;
- the company ID and device registration match the local installation.

Only after full verification does the client atomically replace the active local replica with the staged snapshot and set its applied revision to `R`. The previous active replica remains intact if download, verification, disk write, or installation fails. The client acknowledges the exact snapshot ID, count, and digest only after the local transaction has durably committed.

The server activates delta delivery from `R` only after the exact snapshot acknowledgement succeeds. A lost acknowledgement response is retried idempotently. Any manifest mismatch, expiry, policy/schema incompatibility, incomplete page set, or changed entitlement invalidates the staged snapshot and requires a fresh bootstrap.

### 4.3 Snapshot revision race

The snapshot's revision `R` and every row in its manifest must come from the same MVCC snapshot. Changes committed after `R` remain in the outbox and are delivered as deltas beginning at `R + 1`. The server must never advance a device cursor to a revision that was not represented in the acknowledged snapshot or delivered in a contiguous delta batch.

## 5. Local replica storage and apply journal

The local store must support cross-platform Linux/macOS operation and later reuse on Android. SQLite is the proposed embedded store, with a typed relational schema for operational queries and an append-only sync journal for transport/recovery. JSON payloads may be retained in the journal for audit/replay, but must not become the only queryable representation of high-value operational data.

Minimum local structures:

- `replica_metadata`: company ID, device ID, active snapshot ID, projection/schema version, snapshot manifest digest, last applied company revision, last acknowledged company revision, and local replica state.
- Typed domain tables or well-defined local projections, with stable server UUIDs and company-scoped uniqueness.
- `replica_event_journal`: company revision, event identity, entity type/ID, entity revision, operation, schema version, canonical payload digest, received/applied timestamps, and apply result.
- `replica_snapshot_staging`: snapshot identity, expected item count/digest, received pages, and staged records.
- `local_pending_changes`: reserved for a later outbound phase. It must be separate from accepted server state and must never be presented as an accepted authoritative record.

Each delta batch is applied transactionally. For every event, the client verifies company identity, schema version, expected next company revision, entity revision progression, and operation semantics. The event journal insert, typed projection mutation, and `last_applied_company_revision` update commit in one local transaction. A crash before commit leaves none of those changes; a crash after commit leaves all of them.

The client acknowledges only the highest contiguous revision that has been durably committed. If the acknowledgement response is lost, replayed events are recognised by their durable revision/event identity and produce no second business effect. A duplicate revision with different content is corruption and stops sync. A missing revision, unsupported schema version, impossible entity revision, invalid aggregate, or failed foreign-key check stops the batch; the client must not skip ahead.

Create events establish the entity's initial projection. Update events are allowlisted patches merged into the existing canonical projection; they are not full-row replacements unless the event schema explicitly declares a replacement operation. Delete events remove or tombstone the entity according to a registered retention/purge contract. Unsupported delete or purge semantics must trigger a safe full snapshot reset, not leave orphan children.

## 6. Delta transfer and acknowledgement

The GM company revision is the transport ordering authority. A pull response contains a contiguous ordered batch with `after_revision`, `through_revision`, `has_more`, and event envelopes. The server must only mark a revision as delivered after it has returned the corresponding event batch.

The client sequence is:

1. Authenticate user and device.
2. Pull the next bounded batch after the last durably acknowledged revision.
3. Validate the entire envelope and apply all events in a single local transaction.
4. Commit the local journal, projection updates, and applied cursor.
5. Acknowledge the highest contiguous committed revision to the server.
6. Repeat while `has_more` is true.

Network loss at any point is safe: before local commit, retry the same batch; after local commit but before acknowledgement, replay is idempotent; after acknowledgement, the server may advance its retention/monitoring cursor. The client never acknowledges merely because it downloaded bytes.

The current legacy `changes` endpoint returns raw outbox events and is only acceptable for the full GM boundary. It must not be reused by Android or ordinary workstation clients. Its schema should be versioned and tightened before production client use, including explicit envelope validation and maximum response-size limits.

## 7. Offline local writes and two-GM conflict authority

Local accepted server state and unsent local intent must remain separate. Offline user actions create durable local commands with:

- unique `change_id` generated once and reused for every retry;
- authenticated actor identity captured at the time of the action;
- device identity;
- entity type and stable entity ID;
- operation and validated command payload;
- base server entity revision;
- local occurrence timestamp;
- local status (`pending`, `submitted`, `accepted`, `conflict`, `rejected`).

The UI may show an optimistic/pending overlay, but it must clearly distinguish pending local intent from server-accepted state. A submitted change is not accepted until the server business processor validates and commits the corresponding business mutation and outbox event.

When both GMs work offline from the same base revision, the server compares each submission's base revision with the current entity revision and runs domain-specific business rules. A stale base revision is not automatically a conflict if the operation is safely commutative and the business rule explicitly allows it; otherwise both intents are preserved in the conflict ledger. There is no last-write-wins, timestamp winner, device-priority winner, or silent overwrite.

A conflict record must retain the original submission, base revision, current server revision, affected entity, conflict class, and a safe explanation. Resolution is an explicit audited operation with an authorised actor, resolution reason, chosen/merged outcome, and a new authoritative outbox event. The original incoming change and conflict evidence remain immutable.

The two GM roles are not assigned an automatic technical tie-breaker by this protocol. Until management explicitly defines a decision authority for a particular conflict class, the safe default is to preserve both versions, block dependent actions where necessary, and require explicit GM review. Banking/Singapore financial authority remains outside this operational sync decision.

Domain-specific handling is required for at least:

- immutable stock movements: never rewrite a posted movement; corrections are compensating business transactions;
- employee and assignment changes: preserve effective dates and avoid accidental overlap or retroactive identity changes;
- project/site/department relationships: validate both endpoints and all affected aggregates;
- attendance and future payroll inputs: preserve submitted evidence and review history; never silently alter a signed/approved record;
- tool custody: reconcile custody transitions and current asset state as one business workflow;
- safety restrictions: a stale local view must not override a newer stop-work or restriction state.

The inbound `sync_changes` table is a receipt ledger only. No device-originated change is applied to business tables until a dedicated processor enforces actor permissions, operation policy, schema, references, current revisions, business invariants, conflict classification, and audit requirements.

## 8. Cache invalidation, scope changes, and recovery

For the two full GM replicas, a revoked full-replica grant or device registration stops transfer and requires administrative review. A new installation or uncertain local state must perform a fresh full snapshot. For future filtered devices, retain the conservative full-snapshot reset as the fallback until an aggregate purge protocol can prove the complete local dependency closure.

The client must detect and recover from:

- interrupted snapshot download;
- interrupted atomic installation;
- process or machine crash during delta apply;
- duplicate batch and lost acknowledgement response;
- missing or out-of-order company revision;
- duplicate revision with different payload;
- local disk full or database corruption;
- server snapshot expiry or changed manifest;
- revoked device credential or changed user entitlement;
- unsupported projection/schema version;
- backup restore to an older local revision.

Restoring an older local backup must not permit the client to claim a newer acknowledged cursor. The client must compare its durable local revision and snapshot identity with server device state and either replay safely from the server's retained outbox or request a fresh snapshot. If the server no longer retains the required history, bootstrap is mandatory.

## 9. Security, backup, and offline availability

The local operational database must be encrypted at rest using a supported cross-platform database encryption approach or an approved full-disk encryption requirement. Encryption keys must be protected by OS credential storage and must not be derivable from the device credential. The application must use restrictive filesystem permissions, redact sync payloads and credentials from logs, and protect temporary snapshot files.

Local backups must be encrypted, versioned, integrity checked, and separate from the live SQLite/WAL files unless a database-supported consistent backup API is used. A restored backup must undergo revision/manifest reconciliation before it can sync. Device loss requires server-side credential revocation and documented local-data incident handling; revocation cannot remotely erase an offline computer.

The desktop must remain usable offline for the planned operational outage window. Sync is opportunistic and must not block normal work. The server remains the coordinator and central authority, not a requirement for routine local reads or writes.

## 10. Implementation sequence and release gates

### Phase A — Contract and server baseline

1. Complete an explicit GM projection registry and audit all 38 current policies for model mapping, scope, serializer, event producer coverage, nested aggregate completeness, and delete semantics.
2. Add missing resolvers/serializers for the ten currently unsupported registered entity types, or explicitly mark an entity unsupported and prevent a "complete" snapshot claim until it is resolved.
3. Implement GM-only immutable snapshot staging and paged download using `sync.replica.full`, a repeatable-read revision boundary, manifest digest, expiry, and exact acknowledgement.
4. Add tests for snapshot completeness, ordering, consistent revision boundary, revocation/permission loss, page retries, manifest tampering, expiry, and concurrent writes during bootstrap.

### Phase B — Local replica engine

1. Implement a cross-platform local store with typed operational projections, encrypted storage, and durable event journal.
2. Implement atomic snapshot staging/install and manifest verification.
3. Implement contiguous, idempotent delta application with transactional cursor updates and acknowledgement only after durable commit.
4. Add fault-injection tests for every crash/network boundary and corruption condition.

### Phase C — Inbound business processing and conflict authority

1. Define per-entity command schemas and permission mapping.
2. Implement server-side processor from `received` changes to accepted business transactions or preserved conflicts/rejections.
3. Implement audited conflict review/resolution and explicit authority rules for the two GM users.
4. Validate stock, employee, project, attendance, tool custody, and safety domain invariants.

### Phase D — Desktop integration and controlled pilot

1. Integrate the local store into the Linux and macOS desktop client shells.
2. Register only the two GM installations; verify user/device credential storage and revocation.
3. Pilot read-only bootstrap/delta first, then controlled offline writes by entity class.
4. Keep Android delivery disabled until a separate filtered aggregate/purge/cache-expiry contract and Android client recovery tests pass.

**Release gate:** No GM desktop may be called a working full replica until Phase A and Phase B pass the full regression suite and fault-injection tests. No inbound writes may be enabled until Phase C is complete. No Android policy may be enabled as a side effect of GM desktop work.

## 11. Phase A implementation checkpoint — 7 December 2026

The first GM server-bootstrap slice is now implemented:

- The shared entity model registry covers all 38 registered sync policy types. The ten previously missing types now have explicit model mappings, scope resolvers, and safe canonical serializers. A registry test fails if the model map and policy map diverge.
- GM-only routes are available at `POST /sync/devices/{device_id}/gm-snapshots`, `GET /sync/devices/{device_id}/gm-snapshots/{snapshot_id}/pages`, and `POST /sync/devices/{device_id}/gm-snapshots/{snapshot_id}/acknowledge`.
- GM snapshot creation is restricted to an active `gm_desktop` device bound to the authenticated membership and the company-level `sync.replica.full` permission. Page reads and acknowledgement repeat the membership and full-replica checks. Android devices are explicitly rejected.
- The snapshot captures the company revision, each entity's current `SyncEntityRevision.current_revision`, and all staged projection rows in one PostgreSQL `REPEATABLE READ` transaction. It stores immutable pages, a canonical manifest SHA-256, expiry, per-item projection schema versions, and per-item entity revisions. The GM baseline includes inactive historical projects so project-linked history is not orphaned.
- The snapshot page contract includes `schema_version` and `entity_revision`. Migrations `b9e3d4c6a721` and `c2a4d8e7f901` add the constrained columns and invalidate older in-flight snapshots whose manifests did not include these fields.
- Acknowledgement requires the exact item count and manifest digest, all expected page numbers in sequence, unchanged entitlement fingerprint, and a snapshot revision no older than the device's acknowledged cursor. Only then is the GM delta cursor activated at the snapshot revision.
- An end-to-end regression proves that a change committed after snapshot revision 2 remains a revision-3 delta, rather than mutating the immutable snapshot. It also proves Android rejection and full-replica permission enforcement.

The GM manifest uses the registered safe projection serializers and their domain read/delivery gates. Company-admin GM roles must retain the complete required set of company-level grants; missing projection authority fails closed instead of silently omitting an entity. The GM path does not consult Android `android_enabled` flags.

**Validation:** API suite **203 passed**; all other backend tests **220 passed**; total **423 passed**. `compileall`, `alembic check` (no drift), and `git diff --check` passed. Migration `b9e3d4c6a721` is applied locally.

**Not complete:** No local Linux/macOS replica database or client apply engine exists yet. No inbound business processor or full two-GM conflict resolution workflow exists. The current generic GM delta endpoint remains a server feed, not a complete client. Android delivery and inbound writes remain disabled.

**Next:** Implement the durable local replica store and atomic snapshot installation, then contiguous/idempotent delta application with acknowledgement only after local commit. Before any outbound writes, complete the server-side business processor and audited conflict workflow.
