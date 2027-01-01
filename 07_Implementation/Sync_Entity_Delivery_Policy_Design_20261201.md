# Synchronisation Entity Delivery Policy Design

**Date:** 1 December 2026
**Status:** Technical design proposal and implementation gate. Not yet a formal approval of Android synchronisation or offline replicas.

## 1. Purpose

Define the security contract for operational outbox events and the conditions that must be met before Android devices are allowed to receive entity changes.

The current backend has a durable outbox, entity/company revisions, conflict records, a bounded General Manager desktop pull endpoint, filtered Android delta and snapshot infrastructure, and transactional Project/Employee event producers. Android entity policies remain disabled. A complete inbound processor and local device replicas are not yet implemented. This document records the delivery boundary and remaining implementation gates.

## 2. Device classes and default policy

| Device class | Delivery policy | Required authority |
|---|---|---|
| General Manager desktop | Complete company operational replica, as required by DEC-003. No role-based row filtering of the company change stream. | Registered gm_desktop, authenticated user, active company membership and company-level sync.replica.full. |
| Android operational device | Explicitly scoped subset only. Deny by default until each entity has a complete policy and tested serializer/scope resolver. | Registered Android device, authenticated user, sync.connect, plus the entity's domain read permission and applicable record scope. |
| Other device/client types | Deny until a separate policy is designed and approved. | No implicit inheritance from either class above. |

sync.connect authenticates the synchronisation relationship. It is not a grant to read or mutate every entity.

The GM desktop full-replica exception is intentional and follows the confirmed company requirement that both General Managers maintain complete local operational replicas. It does not authorise credentials, password hashes, device secrets, server secrets or unrelated infrastructure secrets to be placed in event payloads.

## 3. Mandatory entity policy registry

Every synchronisable entity type must have one explicit, version-controlled policy entry before its first event producer is merged.

Each entry must declare:

1. Canonical entity type: exact lower-case event name, stable across releases.
2. Schema version: explicit payload contract and migration strategy.
3. Data classification: company operational, scoped operational, restricted, or non-replicated.
4. Eligible device classes: GM desktop and/or Android. Unknown device classes are denied.
5. Android read permission: exact existing domain permission or a deliberately added permission. sync.connect alone is never sufficient.
6. Scope resolver: obtains the saved record's company/site/department/project/employee scope from authoritative database relationships, not from client-supplied payload fields.
7. Serializer: explicit field allowlist. Never serialise an ORM object or arbitrary request payload wholesale.
8. Relationship policy: parent/child visibility and the handling of foreign-key dependencies.
9. Tombstone policy: who may learn that a record was deleted or archived, and how the client removes cached copies.
10. Offline-write policy: whether Android may create/update/delete this entity offline and which central business service validates the submission.
11. Sensitive-field policy: fields excluded entirely or exposed only through a separately designed projection.
12. Test contract: positive, negative, scope-change, revocation, payload-redaction, tombstone and schema-version tests.

The registry must be deny-by-default. An unknown entity type, missing serializer, missing scope resolver, unknown permission or unsupported schema version must fail closed.

## 4. Record-level authorisation

Android delivery is authorised per record, not merely per table or entity type.

- A domain read permission is necessary but not sufficient. The user's current membership-role scopes must cover the saved record.
- Company, site, department and project scopes must use the same central authorisation semantics as the corresponding API.
- A record with several operational allocations is delivered only when every allocation is within the user's combined authority. Do not send partial rows or silently omit out-of-scope child allocations.
- Parent and child records must be checked independently. A visible project does not automatically authorise every employee, attendance, stock or safety record linked to it.
- A child event must not be delivered if doing so would reveal an inaccessible parent, another employee's restricted information, or a foreign-key relationship the user is not authorised to see.
- Filtering must happen in the database query before pagination and before constructing the response. Do not fetch a company-wide batch and filter it in Python.
- Scope must be resolved from current server-side relationships. A device cannot widen its own scope by changing a project/site/department ID in an event payload.

For example, an attendance record containing multiple work allocations is all-or-nothing for Android delivery. The record is not delivered if any allocation falls outside the user's current scope.

## 5. Data classification and initial exclusions

The following are initial design classifications. Final entity names and projections must be added to the registry as each producer is implemented.

| Domain | Initial Android treatment | Notes |
|---|---|---|
| Company/site/department/project reference data | Scoped or company reference data only where required by the user's role | Avoid exposing unrelated projects and management-only fields. |
| Project teams, tasks and operational instructions | Potentially eligible | Require project scope, responsibility checks and explicit serializers. |
| Employee operational identity | Restricted projection only | Do not expose full employee master records by default. Define exact fields required for assigned work. |
| Attendance and overtime | Scoped and purpose-limited | Require employee/work-allocation scope and careful historical/audit treatment. |
| Payroll, pay rates, NPF/TIN and compensation | Excluded from Android by default | Requires a separate explicit security decision and field-level design. |
| Medical and private employee records | Excluded from Android by default | No general operational sync permission may expose these records. |
| Inventory catalogue and balances | Potentially eligible by assigned site/project | Stock movement documents, quantities and custody records require location/project scope. |
| Machinery, maintenance and safety restrictions | Potentially eligible by assigned operational scope | Safety restrictions must not be weakened by stale or conflicting offline changes. |
| Credentials, password hashes, device tokens, session secrets | Never synchronised | No exception. |
| Audit/security administration and role-permission internals | Excluded from Android by default | GM replica treatment follows the separate complete-replica security design, but secrets remain excluded. |
| Binary media and attachments | Separate transfer policy | Outbox payloads contain references and metadata only, never binary content. |

A projection is a distinct versioned contract. It must not be implemented as ad hoc field deletion after a broad entity payload has already been constructed.

## 6. Filtered-stream cursor correctness

The current GM cursor is based on the company-wide ordered revision stream. That is suitable for the GM full-replica path because the authorised device receives the complete stream.

Android must not simply reuse that cursor while silently skipping unauthorised events.

If a client advances a global cursor past an event it was not allowed to receive, later permission expansion cannot safely recover the skipped record. Conversely, revoking access does not remove data already cached on the device. A global sequence can also reveal activity volume and timing through gaps.

Before Android pull is implemented, select and test a device-specific delivery model. The preferred design is a durable per-device delivery ledger:

- Scan the global outbox in bounded order.
- Evaluate each event against the device's current policy and scope.
- Record the event as delivered or intentionally withheld for that device.
- Assign a monotonic device delivery sequence to delivered events.
- Return only the device's delivery sequence and payload.
- Acknowledge only a sequence actually issued to that device.
- Preserve a separate scanned-through watermark so filtered events do not cause endless rescanning.
- Make delivery creation idempotent across retries and interrupted responses.

An alternative cursor/watermark design is acceptable only if it provides the same guarantees: no skipped authorised events, no acknowledgement of undelivered payloads, stable retry behaviour and safe handling of policy changes. The current last_delivered_revision and last_acknowledged_revision fields are not, by themselves, a complete filtered-feed design.

## 7. Permission and scope changes after delivery

Permissions and scope can change while a device is offline.

The implementation must therefore define:

- Re-evaluation of current user permissions and record scope on every pull.
- A policy/scope epoch or equivalent mechanism that detects a changed delivery entitlement.
- A server-issued invalidation or purge instruction for cached records that are no longer authorised.
- A fresh authorised snapshot/bootstrap when access expands and previously withheld records are now eligible.
- A maximum offline authorisation age and behaviour when cached permissions become too old. The duration remains an open security decision.
- Immediate server-side denial after device revocation or membership deactivation when the device reconnects.

The server cannot remotely erase a device that remains disconnected. This residual risk must be controlled through local encryption, device management, offline access expiry and lost-device procedures in SEC-001.

## 8. Inbound changes are a separate authority decision

A device being allowed to receive an entity does not automatically mean it may change that entity offline.

The inbound change-receipt endpoint is restricted to registered GM desktop devices. Android devices cannot submit inbound changes, including for entity types whose GM inbound-ledger policy is enabled. The current `received` status is only transport acceptance into the durable inbox; it is not business acceptance or permission to mutate the authoritative record. The central business-service processor remains unimplemented, and no inbound payload is applied directly to ORM models or tables.

Every inbound change must be revalidated centrally against:

- The authenticated user and active membership.
- Current permission and current record scope.
- The entity's explicit offline-write policy.
- Current business state and lifecycle.
- Base entity revision and conflict policy.
- Required approvals, separation-of-duty rules and technical authority.
- Referential integrity and all related records.

The server must apply accepted changes through the same domain service/business rules used by online APIs, in the same transaction as the outbox event. The sync transport must not write arbitrary client payloads directly into ORM models or tables.

origin_user_id is attribution data, not proof of authority. A client-supplied identity must never impersonate another employee or manager. When an inbound change is centrally accepted, the outbox actor remains the authenticated submitter recorded in `SyncChange.actor_user_id`; the originating identity remains available only through the linked `SyncChange.origin_user_id`. Any future delegated/offline identity mechanism requires its own signed credential and revocation design.

## 9. Payload and relationship integrity

- Every event producer must use a dedicated serializer with an explicit field allowlist.
- No serialisation of arbitrary ORM objects or echo of inbound payloads.
- Related entity references must be limited to records the receiving device is authorised to know about.
- Large media uses the separate attachment transfer mechanism. The outbox remains bounded JSON.
- Tombstones must be authorised using the same record policy as the corresponding entity and must trigger cache removal.
- Schema changes require explicit versioning and a tested upgrade/compatibility path.
- Event payloads must preserve actor, origin, event time and server-recorded time without treating a device clock as authoritative ordering.

## 10. Required tests before Android enablement

For every registered entity type:

1. Correctly authorised user receives the record.
2. User missing the domain read permission does not receive it.
3. Site-, department- and project-scoped users receive only records within scope.
4. Mixed-scope records are withheld as a whole.
5. Child events cannot leak inaccessible parent data.
6. Restricted fields are absent from the serialised payload.
7. Unknown entity types and unknown schema versions fail closed.
8. Permission revocation and scope changes invalidate previously delivered access.
9. Tombstones remove authorised cached records without leaking inaccessible record existence.
10. Retry, pagination, cursor advancement and acknowledgement do not lose or duplicate events.
11. Inbound writes are denied after permission revocation or lifecycle changes.
12. Two devices with different scopes receive independently correct feeds.

A route-level test that merely proves sync.connect is required is not adequate evidence of entity-level authorisation.

## 11. Company sequence lock and performance

record_sync_outbox_event currently locks one SyncCompanySequence row per company to allocate commit-ordered revisions. This is a deliberate correctness trade-off.

Project, Employee, EmploymentAssignment, Site, Department, Position and controlled reference-data category/item/version mutation paths now call this producer service transactionally, alongside the registered Task aggregate/history producers. Coverage is still too narrow to represent the eventual operational workload. Do not optimise the lock yet; benchmark after additional representative event producers and realistic concurrent write tests exist.

Once representative producers are integrated, benchmark concurrent writers across one company and multiple companies. Record transaction duration, sequence-row lock wait, p50/p95/p99 latency, throughput, deadlocks, rollback behaviour and outbox backlog. Preserve commit ordering, gap-free committed revisions, idempotency and atomic business-change/outbox writes in any future optimisation.

## 12. Implementation gates and decisions

The following gates apply:

1. Keep Android pull disabled.
2. Add outbox event producers only for entities whose registry entry, payload allowlist, tests and transaction integration have been reviewed. The current GM outbox producer coverage includes Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, Employee and the registered Task aggregate/history event types. Android delivery remains disabled for all types.
3. Preserve the current GM desktop full-replica path behind sync.replica.full.
4. Do not interpret sync.connect as domain data permission.
5. Do not enable broad employee, payroll, medical or security data delivery by convenience.
6. Implement the device-specific delivery cursor/ledger before Android pagination and acknowledgement.
7. Benchmark the company sequence lock only after representative event producers exist.

**Open decisions:** offline permission-cache lifetime; device delivery-ledger retention; exact Android entity/projection list; attachment transfer policy; policy-epoch invalidation protocol; and conflict-resolution authority for two independently writable GM replicas.

## 13. Initial executable policy-registry slice

A first fail-closed registry slice now exists in Backend:

- app/sync_policy.py registers Site, Department, Position, controlled reference-data category/item/version entities and EmploymentAssignment alongside Employee, Project and the approved Task aggregate/history event types. These are company-wide reference records; Android delivery and inbound writes are explicitly disabled.
- Each entry identifies separate delivery/read permissions, scope kind, create/update permissions, approved create/update fields and Android eligibility.
- Site, Department, Position, reference-data category/item/version and EmploymentAssignment policies explicitly keep android_enabled false and inbound_enabled false. All registered policies currently keep Android delivery disabled.
- Unknown entity types, unsupported operations, empty create/update payloads, non-string field names, null characters, nested values and fields outside the allowlist are rejected.
- Inbound SyncChangeSubmission validation and record_sync_outbox_event both use the registry. This prevents unregistered entity names or unapproved fields entering the inbound ledger/outbox through those paths.
- sync.delivery.site, sync.delivery.department, sync.delivery.position, sync.delivery.employment_assignment and the three sync.delivery.reference_* permissions are in the access-control catalogue and global company_admin template alongside the existing entity-specific delivery permissions. Catalogue and template regression tests cover these entries.

A second executable slice now exists in app/services/sync_delivery.py and is consumed by the filtered Android delta HTTP endpoint:
- build_sync_entity_scope_statement requires the entity's company-level sync.delivery permission and then applies its separate domain read permission. The mandatory build_android_delivery_statement entry point also rejects every entity whose android_enabled flag remains false, before attempting any database query.
- Project delivery uses a database-side company/active filter plus the existing authorised project-ID resolver. Out-of-scope projects are excluded before materialisation.
- Employee delivery uses a database-side current-membership and current-assignment resolver. A company-level employees.read grant covers the company; otherwise every current assignment must be covered by at least one of the user's combined site/department/project grants. An employee with one in-scope and one out-of-scope current assignment is withheld as a whole. Employees with no current assignments require company-level read authority.
- resolve_sync_entity returns only a record within the caller's current scope and deliberately returns the same not-found response for absent and inaccessible records.
- serialize_sync_entity provides explicit JSON-compatible employee and project projections. Employee middle name and all other unlisted fields are excluded. The serializer checks that its emitted field set exactly matches the registry's delivery_fields.

Focused validation after this slice: **66 passed** across sync, policy and role-isolation tests. The full backend suite then passed: **281 passed in 238.23 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; git diff check clean.

This is still not a complete Android delivery implementation. Device policy epochs, the filtered delta ledger, snapshot recovery and the initial Project/Employee event producers are implemented. Parent/child visibility rules, individual tombstone/cache-purge delivery, inbound business-service processing and end-to-end Android client recovery remain outstanding. Android remains disabled for both registered types.

## 14. Initial device-ledger and bounded scanner implementation

The backend now has a per-device delivery ledger and filtered Android delta HTTP endpoints. Their existence does not enable Android entity delivery; the registry remains the controlling gate.

- `sync_device_delivery_states` stores a separate scanned-through global revision, next device delivery sequence, last acknowledged device sequence, policy epoch/fingerprint and snapshot-required state.
- `sync_device_delivery_entries` stores one device-local sequence per issued event, including a separately serialised projection and event metadata. The pending-delivery reader returns these entries only; it never joins or returns the raw outbox payload.
- The effective policy fingerprint covers the active membership-role permission/scope grants and the registered entity policy definitions, including Android eligibility, projection fields and delivery schema version. Any detected change retires the prior ledger and requires a cache-replacing snapshot.
- The bounded scanner evaluates global outbox events in company-revision order. Disabled entity types are scanned and withheld without blocking eligible later events. The scanned-through watermark advances only after every event in that batch has been evaluated in the same transaction as delivery-entry creation.
- Enabled entities are resolved through the mandatory Android-enabled query gate and current database scope before serialisation. If a previously delivered entity becomes inaccessible or is deleted, the device is forced into a fresh snapshot rather than silently retaining stale cached data. An unregistered event type fails closed.
- Delete/tombstone delivery is not yet represented as an individual purge entry. If a tombstone affects a previously delivered entity, the scanner invalidates the device feed and requires a complete replacement snapshot. This is intentionally conservative.
- A delivery schema version must be incremented whenever a projection's semantics or field contract changes. This forces old device caches through snapshot recovery.

The policy fingerprint does not independently detect arbitrary domain-row changes. Project and employee business mutations now emit outbox events atomically, including employee assignment changes that can alter current visibility. Calendar-driven assignment start/end boundaries are handled separately: `sync_device_delivery_states.last_scope_validation_date` records the last full identity-manifest validation date. On the first delta pull or acknowledgement after the database-local date changes, the server compares the complete current authorised identity set with the device cache manifest. Any addition or removal retires the epoch and requires a cache-replacing snapshot. This catches visibility changes at midnight even when no business row is written at that moment. Parent/child visibility and tombstone delivery remain outstanding.

### Snapshot cache manifest

A separate `sync_device_delivered_entities` register now records the entity identities present in a device's cache. This is distinct from the delta ledger because a snapshot can populate the device before any outbox event has been issued. Snapshot acknowledgement registers every entity included in the snapshot; subsequent delta delivery updates the same register. Scope-loss or policy invalidation clears both the delta ledger and this cache manifest, then requires a complete replacement snapshot. This is necessary to detect stale records that originally arrived in a snapshot rather than through a delta.

Snapshot acknowledgement is not a blind acknowledgement: it rechecks the registered device, active membership, sync.connect, the current policy fingerprint and the complete currently authorised entity manifest through its Android-enabled scope resolvers. If grants or record scope changed while the snapshot was being prepared, completion returns a restart-required result and invalidates the attempted snapshot. The eventual HTTP snapshot implementation must also use a consistent database snapshot/transaction isolation level while selecting the records and capturing the company revision; the service's before/after checks are an additional guard, not a replacement for that transaction boundary.

## 15. Snapshot consistency and client acknowledgement contract

The snapshot HTTP API must not be implemented as a simple query followed by an update to `scanned_through_revision`. Snapshot generation, delivery to the client, and client installation are separate events and must have separate durable states.

### 15.1 One PostgreSQL MVCC view for data and revision

A snapshot's company revision and every entity projection included in that snapshot must come from the same PostgreSQL `REPEATABLE READ` transaction.

The route's bearer-authentication dependency may already have queried through the request's SQLAlchemy session. PostgreSQL isolation therefore cannot safely be changed after that query. The required sequence is:

1. Perform ordinary preflight authentication and device-credential verification.
2. End the read-only preflight transaction. Refuse to do this if the session has pending ORM writes.
3. Start a new transaction with `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ` before its first data query.
4. Revalidate the bearer auth session, active user, device credential and revocation state, device-to-membership binding, active membership, `sync.connect`, and current policy fingerprint inside this new transaction.
5. Read the company sequence revision and all authorised entity rows/projections from this same MVCC view.
6. Persist the immutable snapshot material and its manifest in that transaction, then commit. Do not hold a database transaction open while the client downloads pages.

The first data query establishes the MVCC snapshot. A business transaction that commits before that point must be visible in both the entity rows and its outbox revision. A business transaction that commits after that point must be visible in neither; its outbox revision will be greater than the captured snapshot revision and will be eligible for later delta scanning.

This guarantee depends on every supported business mutation and its `record_sync_outbox_event` call committing atomically in the same transaction. Site, Department, Project and Employee producers now satisfy this for the mutation paths listed in Section 15.6, as do the registered Task aggregate/history producers. Other operational tables have no producer yet, so this guarantee is not established for them. Do not use `READ COMMITTED`, fetch the revision in a separate transaction, or compute a cursor from a later `MAX(company_revision)` query.

An internal `begin_consistent_sync_snapshot_transaction` primitive has been added to `sync_delivery_ledger.py`. The route must explicitly end its read-only preflight transaction before calling it; the helper refuses both pending ORM writes and any still-active transaction, so it cannot silently discard flushed writes. It then sets `REPEATABLE READ`. PostgreSQL MVCC regression tests prove that a business-row-plus-outbox commit made after snapshot start is absent from both the snapshot's row view and revision view, while a commit made before snapshot start appears in both. Snapshot routes must still perform all required authentication and authorisation rechecks after invoking the helper.

### 15.2 Snapshot staging and explicit client acknowledgement

Generating a snapshot must not itself clear `snapshot_required` or activate its cache manifest. A network interruption can occur after the server generates the data but before the device receives or installs it.

The implemented protocol uses a durable, immutable, device-bound snapshot run with:

- A random snapshot ID, device/company identity, policy epoch and policy fingerprint.
- The company revision captured by the repeatable-read transaction.
- A stable ordered collection of the exact serialised entity projections and entity identities included in the snapshot.
- An item count and deterministic manifest digest, plus creation and expiry times and a lifecycle status.
- Stable page retrieval by snapshot ID and ordinal cursor. Retrying a page returns the same stored projection, not a newly queried live record.

The Android client must install the complete snapshot as an atomic local cache replacement before acknowledging it. The acknowledgement must identify the snapshot and confirm its expected item count and manifest digest. The server then rechecks the current device/authentication state, active membership, `sync.connect`, policy epoch and current policy fingerprint. If any entitlement changed during download, the snapshot is invalidated and the device must start again.

Only after a valid acknowledgement may the server copy the staged snapshot identities into `sync_device_delivered_entities`, set `scanned_through_revision` to the snapshot revision, reset the delta acknowledgement baseline, clear obsolete delivery entries, and set `snapshot_required = false`. Repeating the same acknowledgement must be idempotent. Expired, superseded, invalidated, wrong-device, wrong-epoch or digest-mismatched snapshots must never activate a device cursor.

The existing `complete_device_snapshot` service remains a legacy internal validation primitive used by earlier ledger tests. It is not the staged snapshot protocol and must not be wired to an HTTP endpoint or treated as proof that a client installed a snapshot.

The staged snapshot storage, service layer and HTTP routes are implemented. All Android entity policies remain disabled:

- `sync_device_snapshots` stores a device/company-bound snapshot ID, policy epoch/fingerprint, captured company revision, immutable manifest digest, item count, status, creation/expiry and acknowledgement time.
- `sync_device_snapshot_items` stores each exact JSON projection with stable ordinal and entity identity. A composite foreign key binds every item to the same snapshot, device and company.
- Snapshot rows begin in an uncommitted `building` state. Snapshot items can only be inserted while their parent is building; the parent becomes `ready` only after every item is flushed. Item updates and late inserts are rejected by PostgreSQL triggers. Snapshot manifest identity, policy, revision, count, digest, creation and expiry fields are protected by another trigger. Only `building` to `ready`, then `ready` to `acknowledged`, `invalidated` or `expired` transitions are allowed; acknowledgement time can be set only on the acknowledgement transition.
- `stage_device_snapshot` requires an active `REPEATABLE READ` transaction, reads the company revision and all enabled authorised entity projections from that MVCC view, stores the exact manifest and returns only after the caller commits. It enforces a 100,000-item / 64 MiB ceiling and a 60–7,200 second expiry.
- `sync_device_snapshot_page_reads` records which fixed 500-item pages were requested. Acknowledgement is rejected until every expected page has been requested. Page retries are idempotent.
- `acknowledge_device_snapshot` requires a fresh `REPEATABLE READ` transaction, verifies stored item count and digest against the client acknowledgement, rechecks the current role/policy fingerprint, and re-queries the entire currently authorised projection set. This catches both loss of access and newly visible records caused by assignment changes that do not alter role grants. Only then does it activate the delta cursor and populate the delivered-entity cache manifest.
- Repeated acknowledgements are idempotent. A scope/data change detected on any page request invalidates the snapshot before returning that page; a change after the final page but before acknowledgement is caught by the acknowledgement recheck. Partial page requests cannot activate the cursor.
- `cleanup_device_snapshots` expires overdue staged snapshots and purges acknowledged/invalidated/expired payloads in bounded batches after a configurable retention period (default seven days). It is wired to a dedicated user-level systemd oneshot service and daily 03:00 timer on the development machine. The timer runs after the 02:30 database backup and requires the local PostgreSQL service. Production deployments need the equivalent trusted scheduled job.

The snapshot HTTP routes are now implemented for snapshot creation, fixed-page retrieval and acknowledgement. Each route ends the preflight authentication transaction, starts a fresh `REPEATABLE READ` transaction, revalidates the bearer session and device credential inside that transaction, and commits before returning. Page receipts are committed before page data is returned. Snapshot creation and acknowledgement are audit-logged without recording entity payloads. Route-level tests cover the complete successful workflow and a scope-loss attempt that is rejected before the affected page is sent.

All Android entity policies remain disabled, so snapshot creation currently fails closed with a conflict until an entity is deliberately enabled. The filtered delta endpoints are implemented but return 403 while no Android entity policy is enabled. The initial Project and Employee mutation paths now emit outbox events, and employee assignment visibility is revalidated at date boundaries. Remaining gates include complete mutation coverage beyond those two entities, tombstone/cache-purge semantics, inbound write authority, parent/child visibility rules, and full end-to-end device retry/recovery. No Android entity type is enabled yet.

### 15.3 Handoff from snapshot to deltas

Once a snapshot is acknowledged at revision `R`, the filtered delta pull endpoint invokes the device's outbox scanner strictly after `R`. Events committed after the snapshot MVCC point are therefore not lost, even if they committed while the client was downloading snapshot pages.

While a snapshot is pending, delta scanning and acknowledgement remain blocked. A policy change during transfer invalidates the pending snapshot. A scope change or deletion after acknowledgement is detected when the corresponding supported domain mutation emits an outbox event. Employee assignment start/end boundaries are also checked against the full authorised manifest on the first pull or acknowledgement after a database-local date change. If an already cached entity is no longer authorised, or a newly visible entity is missing from the cache, the scanner invalidates the feed and requires a new cache-replacing snapshot. Individual tombstone/purge delivery is not implemented.

### 15.4 Required regression and failure tests

The staged snapshot and delta APIs are present but Android entity delivery remains disabled. The following are acceptance criteria before enabling any Android entity. Existing backend tests cover a substantial subset of the server-side cases; full Android-client installation, retry and recovery tests remain outstanding:

1. A business mutation and outbox event committed before snapshot start appear together at or below the captured revision.
2. A business mutation and outbox event committed after snapshot start appear in neither snapshot rows nor its captured revision, and are available to the later delta scan.
3. A commit occurring during multi-page download is delivered after the acknowledged snapshot revision.
4. Partial page download never activates the device cursor.
5. A lost response can safely retry the same snapshot/page; a lost acknowledgement response can retry the same acknowledgement.
6. Permission or scope changes during download invalidate the snapshot before acknowledgement.
7. Expired, revoked-device, stale-epoch, wrong-device and digest-mismatched acknowledgements fail closed.
8. Snapshot acknowledgement and first delta scan cannot create a gap or allow an acknowledgement of a sequence the device did not receive.
9. Repeated delta pulls return the same pending device-local sequence until it is acknowledged.
10. Delta acknowledgement rejects stale policy epochs, backwards cursors, and sequences that were never issued.
11. A scope loss affecting a previously snapshot-delivered record invalidates the device epoch before any stale delta page is returned.
12. A date-boundary transition that makes an employee newly visible or no longer visible invalidates the device cache before further delta acknowledgement or delivery.

The staged snapshot API, cleanup scheduling, filtered delta pull/ack routes, Project/Employee event producers and employee date-boundary cache reconciliation are implemented and tested. Android remains disabled until event producers reliably cover every mutation for each enabled entity, parent/child visibility is defined, tombstone/cache-purge semantics and inbound write authority are complete, and the full end-to-end retry/recovery protocol is proven.

### 15.5 Filtered delta HTTP endpoints (implemented 2026-12-02)

The Android filtered delta API now exposes:

- `GET /api/v1/sync/devices/{device_id}/delta?limit=100` returns the stable pending per-device sequence, policy epoch, scan watermark and `has_more` state. The limit is 1–500. Repeated pulls return the same unacknowledged entries; the endpoint never returns raw outbox payloads.
- `POST /api/v1/sync/devices/{device_id}/delta/acknowledge` accepts `policy_epoch` and `through_sequence`. The server verifies the current epoch and that every sequence in the acknowledged prefix was issued. Repeated acknowledgement of the current cursor is idempotent.
- Both routes authenticate the bearer session and device credential inside a fresh `REPEATABLE READ` transaction. They require an Android device bound to the current membership and `sync.connect`.
- Both routes fail closed with HTTP 403 while every registry entry has `android_enabled = false`. A device that still requires a snapshot receives HTTP 409. A scope-loss invalidation is committed before the pull returns HTTP 409.
- Route-level tests cover the enabled-project test configuration, stable retry, safe projection delivery, stale-epoch and unissued-sequence rejection, contiguous acknowledgement, and scope-loss invalidation. A separate test verifies that both endpoints remain closed under the default all-disabled registry.

The Project, Employee and EmploymentAssignment business mutation paths, plus Site, Department, Position and reference-data category/item/version create/update paths, now call `record_sync_outbox_event` transactionally. Task and its approved child-event producers are also integrated. The application still has no producers for many other operational entities. Until each relevant supported mutation emits its event atomically, the outbox cannot be treated as a complete company change feed. No Android entity type is enabled.

### 15.6 Transactional Project, Employee, Assignment and reference-data event producers (implemented 2026-12-02; Site/Department/Position/reference values/assignments added 2026-12-04)

The GM outbox producer slice now covers Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, Employee and the registered Task aggregate/history event types:

- Site and Department creation, generic updates and deactivation are emitted by the shared organisation routes. Their event payloads are limited to code, name, description and active state. Position creation, generic updates and deactivation use the same transaction boundary; its allowlist additionally includes `rain_day_eligible`, a position-level operational/pay-eligibility flag, but no pay rates or employee compensation. Controlled reference-data categories emit create and active-state update events; stable item identities emit create events; effective-dated item versions emit append-only create events. Their payloads explicitly include stable parent/category/item IDs, effective date, version number, active state and change reason, while creator identity remains in outbox actor metadata. These reference-data event types are company-reference contracts only: Android delivery and inbound writes remain disabled, and no Android serializers/scope resolvers are implied by their registration. All events are recorded after the business rows are flushed and before the same transaction commits.
- Project creation and generic updates are emitted by the shared organisation routes. Project lifecycle-status and priority changes emit updates from their dedicated routes. Project code, name, description, dates, status, priority and active state are allowlisted as appropriate. Each event is recorded after the business row is flushed and before the same transaction commits.
- Employee creation, onboarding, delivered-field edits, activation and deactivation emit allowlisted employee events. Middle name and other non-projection fields are not copied into the outbox.
- Employment assignment creation, allowlisted edits and ending emit an `employment_assignment` event in the same transaction. The event carries stable employee/site/department/project/position IDs and effective dates; free-text notes are deliberately excluded. Position and notes-only changes do not emit an employee scope-refresh marker because they do not alter employee visibility. Site/department/project/start-date changes additionally emit the existing employee scope-refresh marker, whose payload contains only the employee active-state marker; the filtered delta scanner resolves the full current employee projection and scope from the database. Android delivery and inbound writes remain disabled for EmploymentAssignment.
- If an update event resolves to an authorised record that is not in the device's current cache manifest, the scanner invalidates the current epoch and requires a replacement snapshot. This prevents an update from being sent for an entity the client has never installed, including an employee that has only just become visible.
- Project register visibility is company/project scoped. Project-site and project-department relationship rows do not grant access to the project register and therefore do not trigger project visibility events.
- The date-boundary identity reconciliation uses the current authorised manifest for every Android-enabled entity policy, not only employees. It is performed once per device per database-local date, and a mismatch invalidates the old epoch before any further delta is returned or acknowledged. The new nullable date column is migration `d3c4b9e7a12f`.

The current event-producer slice is intentionally narrow. No Android entity policy has been enabled. Other operational entities, child/parent relationships, tombstones and inbound offline writes remain outside the delivery contract.


### 15.7 Project relationship and team appointment event producers (implemented 2026-12-04)

The GM replica outbox producer set now also covers three project relationship entities:

- `ProjectSiteAssignment`: creation and end-date changes emit explicit events containing project/site IDs, relationship type and effective dates.
- `ProjectDepartmentAssignment`: creation and end-date changes emit explicit events containing project/department IDs, relationship type and effective dates.
- `ProjectTeamAppointment`: creation and end-date changes emit explicit events containing project/employee IDs, responsibility, scope of responsibility and effective dates. Free-text notes and assigning-user identity are excluded from the business payload; the authenticated actor is preserved in outbox metadata.

Each entity has its own fail-closed policy and delivery permission. The event helper checks the exact ORM model/entity pairing and serializes only registry-approved fields. The API mutations flush the business row and append the outbox event before the same transaction commits. No hard-delete operation is exposed for these relationship records; ending an assignment/appointment is represented as an update.

Regression validation after this slice: focused sync/policy/catalogue/API selection **15 passed**; full backend suite **398 passed in 295.26 seconds**; Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No migration was required.

These are GM outbox producers only. Android delivery and inbound writes remain disabled. No Android serializer/scope resolver, local desktop replica client, inbound business processor, two-GM conflict authority or failover behaviour is implied by this work.


### 15.8 Inventory item catalogue producer and GM delivery projection (implemented 2026-12-05)

The first inventory-domain entity is registered as `inventory_item`. It has a dedicated `sync.delivery.inventory_item` feature permission and additionally requires the existing `inventory.items.read` domain permission. The resolver is company-bound because the inventory item catalogue is company-wide; it does not expose stock balances or location-scoped quantities.

The inventory item create API now writes an outbox event after flushing the item and before the transaction commits. The helper requires the exact `InventoryItem` model and uses the policy's create-field allowlist. The creator membership is represented only by the outbox actor metadata. The projection excludes `created_by_user_id` and all fields not explicitly registered. Decimal values for container capacity and minimum stock threshold are serialised at the database's three-decimal precision in both event payload and snapshot projection.

The policy is read-only from the inbound synchronisation perspective (`inbound_enabled=False`) and remains unavailable to Android (`android_enabled=False`). It supports only the create producer currently implemented; item update/deactivation events are not yet implemented and no update permission is exposed through this sync policy.

This is not yet an inventory replica feed. Location scope/visibility, stock transactions and lines, goods receipts, requests, issues, reservations, returns, transfers, counts, adjustments, container reclassifications, reorder alerts and tool custody remain outside the registered delivery feed. These should be introduced as coherent parent/child aggregates, with immutable posted stock movement evidence, not as loosely ordered individual row changes.

### 15.9 Inventory location catalogue producer and scoped GM projection (implemented 2026-12-05)

The GM replica registry now includes `inventory_location`, separate from the company-wide inventory item catalogue. A location is not universally visible merely because it belongs to the company. The delivery resolver requires the dedicated `sync.delivery.inventory_location` company-level feature grant and then applies the existing `inventory.locations.read` scope semantics:

- A company-scoped inventory-location read grant can see every location in the company.
- A site-scoped grant can see locations attached to that exact site.
- A project-scoped grant can see locations attached to that exact project.
- A location with neither a site nor project association requires a company-scoped read grant.
- If a location has both site and project associations, either matching site or matching project grant is sufficient, matching the inventory API's existing OR-based location visibility rule.

The serializer is an explicit allowlist containing stable location identity, code/name/type, parent ID, site/project IDs, description, active state and timestamps. Creator identity remains only in outbox actor metadata. No stock quantities, balances, reorder settings, supplier data or arbitrary ORM fields are included.

The location creation API appends its create event after flushing the location and before committing the location and audit record. The event and business record are therefore atomic. The policy has no update/delete event contract because no corresponding location mutation path has been added to this slice. Inbound writes and Android delivery remain disabled.

Regression coverage includes explicit serializer shape, company/site/project scope query construction, policy gates, permission catalogue registration and the API transaction/event assertion. Focused sync, sync-policy and access-control catalogue suite: **110 passed**. Full backend regression: **406 passed in 290.06 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed. No migration was needed because this slice adds policy, permissions, resolver, serializer and event producer over the existing location table.

This remains a GM replica producer/projection milestone only. It does not enable Android location delivery, local replica installation, inbound edits or stock transaction synchronisation. Stock transactions and their lines must be introduced as coherent immutable movement aggregates before receipt/issue/transfer workflows are added to the feed.

### 15.10 Immutable posted stock transaction aggregate producer and GM projection (implemented 2026-12-05)

The GM replica registry now includes `inventory_stock_transaction`. A stock transaction is emitted as one aggregate event containing its posted header and complete ordered movement-line set. Individual lines are never emitted as independent events, so a replica cannot observe a partial receipt, issue, transfer or adjustment.

The create producer is called after all lines have been flushed and the transaction has reached `posted`, but before the enclosing business transaction commits. It is wired into all eight posting paths: goods receipt, stock issue, stock return, transfer dispatch, transfer receipt, stock-count reconciliation, stock adjustment and container reclassification. A failed event append rolls back the stock ledger mutation and its source workflow together. The count workflow emits no stock transaction event when there is no variance and therefore no movement transaction.

The aggregate payload is deliberately narrow:

- Header: transaction code/type, posted status, occurrence time, posting time and the complete `lines` array.
- Each line: stable line ID/number, item ID, movement type, source/destination location IDs, quantity at three-decimal database precision, unit, stock condition, source/destination container states and optional individual tool asset ID.
- Excluded: free-text notes, supplier/source reference strings, creator/poster identities, source workflow document IDs and arbitrary ORM fields.

The outbox validator now has a narrowly registered nested-field contract for `inventory_stock_transaction.lines`. It requires a non-empty array of objects whose keys exactly match the line allowlist; unknown line keys, additional nested values and other unregistered nested payloads remain rejected. This exception applies only to trusted outbox serialization. Inbound writes remain disabled.

Delivery requires `sync.delivery.inventory_stock_transaction`, company-level `inventory.items.read`, and `inventory.stock.read` at every non-null physical endpoint on every line. If any source or destination location falls outside the receiver's current company/site/project stock-read scope, the entire transaction aggregate is withheld. The resolver returns posted transactions only and requires at least one line. The serializer uses the same canonical line projection as the outbox helper, preserving exact event/snapshot representation.

A read-only ORM relationship exposes ordered transaction lines for projection. No schema migration was needed. Android delivery and inbound writes remain disabled. Voiding/update events are not part of this policy; no supported void route currently exists, and a future void workflow must add an explicit update event and cache semantics before being exposed.

Regression coverage includes serializer shape, exact nested outbox allowlist, location-scope query construction and an API workflow assertion that the set of events exactly matches every posted transaction created by the API workflow, with each event containing the complete persisted line count. Focused stock-transaction policy tests: **3 passed**; full backend regression: **409 passed in 332.69 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; `git diff --check` passed.

This completes the immutable stock movement journal producer only. It does not yet synchronise goods receipt/request/issue/return/transfer source documents, reservations, reorder thresholds/alerts, individual tool asset records or custody investigations. Those entities need their own visibility and lifecycle contracts. Android delivery remains disabled.


### 15.11 Individually tracked tools, custody handovers and missing investigations (implemented 2026-12-05)

Four tool entities now have explicit GM replica policies and serializers:

- `inventory_tool_asset`: stable item/asset identity, serial number, current physical location or project/custodian, condition/status and timestamps.
- `inventory_tool_event`: append-only custody/condition transition, with source references to stock transaction lines, handover lines or missing investigations.
- `inventory_tool_custody_handover`: project-level outgoing/incoming Team Clerk handover, including the complete ordered snapshot of tools included in the handover.
- `inventory_tool_missing_investigation`: project-scoped missing-tool case state and stable links to the last issue/custodian, including recovered or confirmed-lost outcome.

The DB remains authoritative for tool custody transitions. Existing PostgreSQL triggers create immutable `InventoryToolEvent` rows and project the corresponding current asset state. After those trigger effects are flushed, the API appends the resulting asset and event records to the GM outbox in the same transaction. Current producer coverage includes tool registration, stock issue, stock return, handover acknowledgement, missing report and missing-investigation resolution. Handover create/acknowledge/cancel and investigation create/resolve also emit parent lifecycle events. A failure to append any required event rolls back the originating business operation.

Visibility follows the current API boundary. A tool at a physical location is delivered only when the receiver has `inventory.tools.read` at that location's company/site/project scope. An issued or missing tool without a current location follows its exact project scope. A tool with neither location nor project (including retired assets) requires company scope. Historical tool events follow the current visibility of their parent asset. Handover and missing-investigation records follow exact project scope. Each entity also requires its own `sync.delivery.*` feature permission.

The allowlists exclude asset notes, tool-event notes and actor IDs; handover notes, acknowledgement notes and cancellation reason; missing-investigation report/reason/resolution free text and reporter/resolver identities. Handover lines have an exact nested allowlist; arbitrary nested payloads remain rejected. Outbox actor metadata retains the authenticated actor separately.

The access-control seeder now adds new `sync.delivery.*` grants to existing company-owned `company_admin` roles only when the role retains the full admin boundary (`users.manage`, `roles.manage`, `sync.connect`). Custom/ordinary roles are not widened. The global company-admin template includes the new permissions.

Validation: focused access-control, sync-policy and sync suites **117 passed**; full backend suite **413 passed in 367.66 seconds**; Python compileall passed; Alembic check reported no schema drift; `git diff --check` passed. No migration was required.

The policy covers only currently implemented producers. No repair/retirement API routes were added. Investigation progress notes are not replicated. Android delivery and inbound writes remain disabled; this does not implement the local GM replica client, inbound business-rule processor, two-GM conflict authority or failover.


### 15.12 Internal stock requests and approval lifecycle (implemented 2026-12-05)

`inventory_stock_request` is now a GM-only aggregate entity. The ordered header/line snapshot contains request code, requester employee reference, project/project-location references, requested/needed timestamps, lifecycle status, approval timestamp and line item/quantity/unit/container state. The projection excludes free-text purpose, technical specification, approval notes and creator/approver user IDs. Authenticated actor identity remains in outbox metadata.

Record visibility follows the existing API: exact project-scoped `inventory.requests.read` when `project_id` is set, otherwise company-scoped `inventory.requests.read`. The separate entity feature gate is `sync.delivery.inventory_stock_request`. Android delivery and inbound writes remain disabled.

Transactional events cover create, submit, approval/partial approval/rejection and full fulfilment. Decision deltas include the complete ordered approved line set under an exact nested allowlist. Outbox validation now permits exact allowlisted nested collections on both create and update; an update may omit a nested collection when it has not changed.

`stock_request_line_id` is now included in the stock transaction line projection. This stable reference lets the GM replica derive partial issue/fulfilment totals from immutable posted stock transactions. The request header emits a `fulfilled` status delta only after the posted stock transaction and related tool custody events have been appended in the same database transaction. No mutable fulfilled-quantity counter is introduced.

Validation: focused access-control, sync-policy, sync and stock/tool API workflow tests **119 passed**; full backend suite **414 passed in 377.79 seconds**; compileall passed; Alembic check clean; diff check clean. No migration was required.
