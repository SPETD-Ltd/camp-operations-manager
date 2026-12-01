# Backend Audit Consolidation

**Date:** 1 December 2026
**Review baseline:** `ba70093e413e907eb6ae93eb943324306c423ab2`
**Working source during verification:** `5b188a8` (`Implement project-issued missing-tool investigations and recovery`)

This document consolidates the Grok, Gemini and Claude reviews in `07_Implementation/Ai audit.txt` with direct inspection of the source and the live development database. Findings below distinguish confirmed defects, false positives, design decisions and workflow gaps.

## Verified findings and changes made

### N1: Inventory list endpoints loaded company-wide data before filtering

**Confirmed and corrected.** The inventory list helper previously accepted an already-loaded Python list, so location-scoped users caused every matching company row to be loaded before site/project filtering. The helper now builds a correlated SQL `EXISTS` scope predicate and applies filtering before materialisation. Pagination (`limit` 1–200, default 100; `offset` default 0) is now applied to seven physical inventory collection endpoints: locations, reorder alerts, goods receipts, stock issues, stock reservations, stock returns and container reclassifications.

### N2: Stock-count line edits had no edit audit trail

**Confirmed and corrected.** Updating a draft count line now records an immutable audit event with actor, count/location/item identity, previous and new counted quantities, and previous and new variance. The permission check is performed before taking the count/line mutation locks; the count and line are then locked and their lifecycle rechecked. A no-op update does not create a misleading event.

### N3: Full company sync stream had no explicit full-replica permission

**Confirmed as a permission-boundary weakness and corrected.** Device connection permission alone is no longer sufficient to pull or acknowledge the company-wide change stream. A new company-level permission, `sync.replica.full`, is required in addition to the registered GM-desktop device gate and `sync.connect`. The global company-admin template includes it. Catalogue seeding also adds it to existing company-owned `company_admin` roles that still hold `users.manage`, `roles.manage` and `sync.connect`; ordinary/custom roles are not modified.

This preserves the intended General Manager full-replica model while making the grant explicit. Android remains blocked pending scoped delivery design. Before emitting payroll, medical, safety or other sensitive domain events, each entity type still needs an explicit delivery policy and tests.

### N5 and M9: Event-history tables were mutable by the application role

**Confirmed in the live development database and corrected at schema level.** `campops_app` had UPDATE and DELETE privileges on `sync_outbox_events`, `attendance_review_events` and `overtime_review_events`, and none of the three tables had an append-only trigger. A new migration adds database triggers that reject UPDATE and DELETE on all three tables. The production role script now revokes UPDATE/DELETE and grants only SELECT/INSERT for these histories, in addition to trigger enforcement.

### N4: Concurrent sync pulls could move the delivery cursor backwards

**False positive for this source version.** `pull_changes` calls `authenticate_sync_device`, which loads the device row using `SELECT ... FOR UPDATE` before cursor values are read or changed. The row lock serialises pulls and acknowledgements for that device. No code change was necessary.

## Other Grok findings

- **Last active company administrator can be deactivated:** not reproduced. Membership deactivation, role permission changes and membership-role changes serialize on the company row and recheck that at least one active company administrator retains both `users.manage` and `roles.manage`. Regression tests already cover deactivation, assignment revocation and permission removal.
- **Concurrent assignment update/end race:** not reproduced. Both mutation endpoints fetch the target assignment with `SELECT ... FOR UPDATE` before checking its state/history and mutating it.
- **Inventory permission consistency:** the concern is reasonable, but Grok did not identify a concrete bypass. Existing tests cover granular-vs-legacy permission behaviour and location-scoped access. A systematic endpoint-by-endpoint authorization matrix remains worthwhile before live inventory deployment.
- **Soft-delete/revision columns:** architectural readiness item for the offline pilot, not a confirmed current defect. Define the exact sync-participating aggregate set and tombstone/revision contract before adding columns indiscriminately.
- **Permission catalogue size:** maintainability concern. Fine-grained enforcement codes should remain; practical role bundles and permission-set documentation are needed.
- **Nullable audit actor:** current explicit null actor uses are system catalogue/bootstrap events and unauthenticated login-failure events. Those are legitimate cases where there is no authenticated actor; continue prohibiting null actors for authenticated operational API mutations.

## Other Claude findings

- **M3: Attendance, assignments and overtime use company-only permission checks:** confirmed. Attendance and assignment route helpers call `require_company_permission`; overtime read/manage also use company-level checks, while overtime review alone matches saved work scope. Site/project/department-scoped operational roles therefore cannot use these workflows at their assigned scope. This needs a coherent record-level policy, especially because attendance may contain multiple work entries across scopes. Do not patch this by checking only the employee's current assignment, which could expose historical or cross-site work entries. Prioritise a shared scope policy and integration tests before delegating these permissions to camp-level clerks.
- **M7: SBD and 7.50 rain-rate defaults:** confirmed. These are current fallback/model defaults. They match the present Solomon Islands operating context but are not suitable as universal assumptions for a reusable multi-company product. Keep as explicit company bootstrap defaults, not hidden business-rule constants; ensure settings are created and reviewed during company setup.
- **M8: Global permission-template changes do not generally propagate to existing company-owned roles:** confirmed. This is partly intentional because company roles are editable copies and blindly replacing their permissions would overwrite deliberate customisation. The new full-replica permission has a narrow, explicit migration/seed rule for qualifying company-admin roles only. A broader role-template version/diff/reconciliation workflow remains a design task.
- **M10: Attendance lacks a return-for-correction transition and draft-edit workflow:** confirmed as a workflow capability gap. It is not an authorization defect, but it should be resolved before the attendance workflow is treated as operationally complete.
- **N6: Company-wide sync sequence lock serialises event-emitting writes:** accurate design trade-off. It provides commit-ordered, gap-free company revisions. Measure contention when real event emitters are introduced; do not replace it with a weaker sequence strategy without preserving cursor correctness.

## Gemini review

Gemini's findings are useful audit themes (transaction atomicity, concurrency, immutability, boundary validation, timezone handling, auditability and query efficiency), but the review did not supply enough code-specific evidence to classify them as additional confirmed defects. Treat them as an ongoing test/review checklist, not as a list of established bugs.

## Current implementation state

Changes committed locally in `Harden inventory and synchronization audit controls`; this commit has not been pushed:

1. SQL-side scope filtering and pagination for seven inventory list endpoints.
2. Before/after audit event for stock-count line corrections.
3. Explicit `sync.replica.full` permission for GM desktop full-replica pull/acknowledgement.
4. Append-only migration for sync outbox and attendance/overtime review histories.
5. Production grants script hardening for those event-history tables.
6. Regression tests for the new audit, append-only and sync permission boundaries.

Migration head is `d7c3a91e5b42`. The new missing-tool investigations work in commit `5b188a8` is preserved and has not been reset or rewritten. The three reviewer files and source snapshots are also preserved and are not part of the application changes.

## Remaining priority order

1. Design and implement record-level site/department/project scope for attendance, assignments and overtime (M3).
2. Define a safe role-template version/diff/reconciliation process (M8).
3. Complete attendance draft editing and return-for-correction workflow (M10).
4. Make SBD and rain-rate defaults explicit company-setup values (M7).
5. Expand inventory permission integration coverage to every high-impact mutation endpoint.
6. Define per-entity sync delivery permissions before adding operational event emitters or enabling Android pull.
7. Measure company-sequence lock contention once event emitters are active (N6).


## M3: Record-level operational scope implemented — 1 December 2026

The previously confirmed company-only authorization gap for attendance, employment assignments and overtime has been addressed in the working tree. No schema migration was required.

**Authorization policy**
- `has_scoped_permission` / `require_scoped_permission` now provide a shared check against company, site, department and project grants. Company grants cover all work allocations; a scoped grant must match one of the saved non-null dimensions on the target allocation.
- Employment assignment reads and mutations use the assignment's own saved scope. Creating an assignment checks the proposed scope. Updating an assignment requires authority over both its existing scope and its proposed new scope, preventing a site clerk from transferring an assignment out of their authority. Ending an assignment checks its existing scope. Assignment lists filter historical assignments individually rather than exposing the employee's entire assignment history.
- Attendance reads, review history, submission, approval and correction use the saved work entries. A record is visible/actionable only when every work entry is within the user's permission scope. Mixed-site or mixed-project attendance is all-or-nothing; no partial entry redaction is attempted. The department dimension is resolved through the referenced employment assignment, whose defining scope cannot be changed after attendance/overtime history exists. Missing assignment references fail closed.
- Creating or correcting present attendance checks every proposed work entry. Absence/leave records have no work allocation to scope against, so those operations require company-wide permission; an empty work-entry list cannot bypass authorization. Empty attendance records likewise require company-wide authority for record-level actions.
- Overtime create checks the proposed allocation. Read/list/history, actual-hours management, approval, rejection and attendance reconciliation use the overtime record's saved site, department and project.
- Collection endpoints first verify that the user holds the relevant permission somewhere in the company, then filter returned records by their individual saved scope. This preserves a 403 when a user has no such permission at all while returning no out-of-scope records.

**Regression coverage**
- A site-scoped attendance reader cannot see a record containing one work entry at their site and another at a different site; direct record and review-history reads are denied.
- A site-scoped assignment manager sees only assignments in their site, cannot read or edit another site's assignment, and cannot move an in-scope assignment to an out-of-scope site.
- Site-scoped overtime tests cover both permitted and denied approval and actual-hours updates.
- Attendance permission tests cover ordinary creation, absence creation with no work entries, and collection reads when the permission is absent.
- Existing project-scoped overtime approval coverage continues to pass.

**Validation after final code changes**
- Full backend suite: **237 passed in 190.14 seconds**.
- Python compileall passed for application and tests.
- `alembic check`: no new upgrade operations detected; migration head remains `d7c3a91e5b42`.
- `git diff --check` clean.
- No database migration was required.

M3 is no longer an implementation blocker for scoped attendance/assignment/overtime access. Before enabling camp/site roles operationally, review the actual role permission bundles and perform a role-by-role access review. Attendance intentionally remains all-or-nothing for mixed-scope records.

## Updated remaining priority order

1. Expand inventory write-endpoint authorization integration coverage systematically.
2. Define per-entity sync delivery permissions before adding operational event emitters or enabling Android pull.
3. Measure company-sequence lock contention once event emitters are active (N6).

## M8: Safe company-role template reconciliation implemented — 1 December 2026

M8 now has an explicit template-baseline and reconciliation workflow. The design does not infer the history of existing company-owned roles and does not replace their permission sets wholesale.

**Tracking model**
- Company-owned roles may record template_code, a SHA-256 template_version, and the exact permission-code baseline from that template version.
- System template roles remain the source of truth. Company roles remain independently editable copies.
- Newly bootstrapped company administrators record their template baseline at creation.
- Existing roles are deliberately left unlinked by migration. Their historic permission intent cannot be reconstructed safely from their current permission set.

**Reconciliation policy**
- A preview compares the recorded template baseline, current company-role permissions and current global template.
- Newly introduced template permissions are listed as additions. Applying reconciliation adds them while preserving local grants and local revocations.
- Permissions removed from the global template are never silently revoked from company roles. Any such grants are retained and reported; after the baseline advances they remain visible as local grants.
- Local grants and local revocations are preserved when the template baseline advances.
- Baseline adoption is explicit and treats the current global template as the baseline, making all existing role deviations visible as local grants/revocations.
- Adoption and reconciliation write system audit events.

**Operational command**
- Dry run (default): PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py
- Apply tracked-role changes: PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py --apply
- Adopt matching legacy roles after reviewing the dry-run output: PYTHONPATH=. .venv/bin/python scripts/reconcile_role_templates.py --apply --adopt-legacy
- --adopt-legacy requires --apply. Unlinked roles are never changed by ordinary reconciliation.

**Validation**
- Three new regression tests cover preservation of local grants/revocations, retention of permissions removed from the template, explicit legacy adoption and refusal to auto-reconcile unlinked roles.
- Focused catalogue/template suite: **6 passed**.
- Full backend suite after final changes: **240 passed in 214.23 seconds**.
- Python compileall passed. alembic check reports no new upgrade operations after applying migration e3a7b9c21d45.
- Development dry run identified the existing company-admin copy as unlinked and left it untouched.
- No production role was adopted or reconciled. M8 was committed locally. No push was issued.

M8 is implemented as a controlled administrative workflow. A future management UI may call the same service, but must preserve the explicit preview/apply/adopt boundary.

## M10: Attendance draft editing and return-for-correction implemented — 1 December 2026

M10 completes the ordinary attendance review loop without allowing submitted or approved records to be silently edited.

**Workflow states**
- draft: editable by an authorised attendance manager.
- submitted: locked for editing and awaiting review.
- returned: a reviewer has sent the submission back with a mandatory reason. The original submission metadata is retained for traceability.
- approved: final approved revision. Existing approved-record correction remains a separate reasoned correction path and requires reapproval.

**Operations**
- PUT /api/v1/employees/{employee_id}/attendance/{record_id}/draft updates a draft or returned record. It requires attendance.manage over the saved record scope and every proposed work allocation. A mandatory reason is recorded with a before/after snapshot in the append-only review history and audit log. A no-op does not increment the revision.
- POST /api/v1/employees/{employee_id}/attendance/{record_id}/return-for-correction returns a submitted record to returned. It requires attendance.review over the saved record scope and a mandatory reason. The reviewer action is recorded in review history and audit log.
- Returned records can be edited by an authorised attendance manager and remain returned until explicitly resubmitted through the existing submit endpoint. Only then can a reviewer approve them.
- Draft edits preserve unchanged historical rain-rate snapshots, validate proposed assignments and scope, and flag related overtime for reconciliation whenever the attendance revision changes.
- Submitted records cannot be draft-edited; approved records cannot be draft-edited or returned. The existing approved correction endpoint remains distinct and still requires a reason and fresh approval.

**Database and audit**
- Migration a7b3c9d2e4f6 expands the attendance workflow check constraint with returned and the immutable review-event action constraint with draft_updated.
- The existing append-only database trigger continues to protect attendance review history from UPDATE/DELETE.
- Revision numbers advance only when draft content actually changes. Return-for-correction does not alter the underlying attendance revision.

**Validation**
- Regression coverage exercises no-op draft save, changed draft save, submitted-record edit denial, reviewer permission enforcement, return reason, returned-record edit, resubmission, reapproval, review-history sequence and audit events.
- Attendance-focused API tests: **35 passed** before final hardening.
- Full backend suite after final M10 changes: **244 passed in 224.19 seconds**.
- Python compileall passed; alembic check reports no new upgrade operations; git diff check clean.
- Migration head: a7b3c9d2e4f6. Migration applied to the development database.
- No push issued.

M10 is implemented. M7 explicit company payroll settings has since been implemented; the next priority is systematic inventory write-endpoint authorization coverage.

## M7: Explicit company payroll currency and rain-rate configuration implemented — 1 December 2026

M7 removes the hidden SBD and 7.50 assumptions from the active application and database schema. Payroll settings are now an explicit company setup requirement.

**Configuration contract**
- CompanyPayrollSettings has no ORM-side or database-side default for currency_code or rain_day_hourly_rate.
- GET /api/v1/companies/{company_id}/payroll-settings returns HTTP 409 when the company has not configured these values. It no longer fabricates SBD and 7.50 as if they were saved settings.
- PUT on the same endpoint creates or updates the company settings and records a before/after audit event. The first configuration requires both an explicit three-letter currency code and explicit non-negative rain-day hourly rate.
- Position and employee pay-rate list/create/end operations require a saved company payroll settings record. This prevents monetary amounts being managed or returned without a known currency context.
- Rain-hour attendance already requires the settings row and snapshots the configured rain rate onto each work entry. Existing snapshots remain historically stable when the configured rate changes.

**Currency integrity**
- Currency can be corrected before any monetary history exists.
- Once position/employee pay rates or rain-hour attendance snapshots exist, changing the company currency is rejected with HTTP 409. No conversion workflow exists yet; silently reinterpreting historical amounts in another currency would be unsafe.
- Rain-day hourly rate can still be updated. Existing attendance entries retain their original rain-rate snapshots.

**Migration**
- Migration b4e1a7c9d203 removes the SBD and 7.50 server defaults while preserving any existing saved company settings rows.
- It does not backfill or create settings for existing companies. Each company must explicitly configure its own values.
- Development database verification: both columns are NOT NULL and have NULL column_default; company_payroll_settings currently has zero rows. No company settings were silently seeded.

**Validation**
- Focused payroll/settings/pay-rate suite: **14 passed**.
- Full backend suite after M7 and M10 changes: **246 passed in 270.93 seconds**.
- Python compileall passed; alembic check reports no new upgrade operations; git diff check clean.
- Current Alembic head: b4e1a7c9d203. Migration applied to development database. M10 and M7 migrations successfully downgraded to e3a7b9c21d45 and re-upgraded; no returned attendance records or draft-update review events existed during the round-trip.
- No push issued.

M7 is implemented. Before operational payroll or pay-rate setup, a company administrator must explicitly save the correct currency and rain-day rate. A future currency-conversion feature must be a controlled migration, not an ordinary settings edit.

## Inventory mutation authorization coverage expanded — 1 December 2026

This pass adds a maintained authorization contract for all inventory write routes and broadens API-level denial tests. No inventory business logic or database schema change was required.

**Route contract**
- A source-level authorization manifest covers all **43 inventory mutation endpoints** (POST, PUT, PATCH and DELETE routes).
- Each endpoint is mapped to its exact granular inventory permission. Conditional cancellation routes explicitly declare both allowed permissions for draft and reviewed states.
- The contract test fails if a mutation route is added/removed or if its permission helper/code changes without deliberate review of the manifest.
- The manifest recognizes the four inventory authorization paths: company permission, project permission, location permission and stock-request permission.

**Integration coverage**
- Existing tests continue to verify item-management permission separation from the legacy broad inventory.manage grant, stock-request approval permission separation, and the distinction between requester/approver and physical storekeeper issue authority.
- New tests verify denial of location creation without inventory.locations.manage and goods receipt creation without inventory.receipts.receive.
- New project-scope test verifies tool custody handover creation is denied without inventory.tools.handover.
- New high-impact write tests verify receipt, transfer, stock-count and adjustment creation each require their own action permission, and that denied writes leave no documents behind.
- Site-scope integration coverage verifies a user scoped to Site A cannot receive stock, create transfers into Site B, count stock or create adjustments at Site B.
- Existing workflow tests continue to cover handover self-acceptance, issue acknowledgement separation, missing-tool investigation separation and stock-return acknowledgement separation.

**Validation**
- Full backend suite: **250 passed in 266.78 seconds**.
- Python compileall passed; Alembic check reports no new upgrade operations; git diff check clean.
- Inventory authorization contract manifest: **43 mutation endpoints**.
- No migration or production data change. No push issued.

Inventory mutation authorization coverage is now guarded against route drift. Next priority: define per-entity sync delivery permissions before adding more operational event emitters or enabling Android pull; then measure company-sequence lock contention under realistic event volume.

## Synchronisation entity-delivery policy design — 1 December 2026

A dedicated implementation-gate design is now recorded in 07_Implementation/Sync_Entity_Delivery_Policy_Design_20261201.md and SYNC-001.

**Confirmed current boundary**
- The GM desktop full-replica path remains a deliberate company-wide exception protected by sync.replica.full, authenticated membership and registered gm_desktop device type.
- Android pull remains explicitly blocked. sync.connect is transport/device authority, not a domain data permission.
- No business API currently calls record_sync_outbox_event. The durable outbox and cursor are foundations, not a complete change feed.
- The company sequence row lock therefore has no representative business-event contention to measure yet.

**Required before Android pull or new event producers**
- A deny-by-default, versioned entity policy registry with device eligibility, exact domain read permission, authoritative record-scope resolver, explicit field serializer, parent/child relationship rules, tombstone policy, offline-write policy and tests.
- Per-record authorisation against current company/site/department/project relationships. Multi-allocation records are all-or-nothing; query filtering must happen before pagination.
- Explicit Android data classifications. Payroll/compensation, medical/private employee data, credentials and security administration are excluded by default. Binary media remains on a separate transfer path.
- A device-specific delivery ledger or equivalently rigorous filtered cursor design. The current company-wide cursor must not be reused naively for a filtered feed; skipped revisions, acknowledgement, permission expansion/revocation, cache invalidation and snapshot recovery must be addressed.
- Inbound writes must be revalidated against the authenticated actor's current permission/scope, lifecycle, base revision, separation of duties and domain service rules. A client-supplied origin identity is attribution, not authority.
- Benchmark company-sequence lock wait and throughput only after representative event emitters exist.

No sync code, migration or production data was changed in this design pass. Android remains blocked and no operational outbox producers were enabled.

## Initial executable sync policy registry added — 1 December 2026

A first fail-closed entity/payload registry slice is now implemented in app/sync_policy.py.

- Only employee and project are registered initially.
- Each has separate sync delivery and domain read permission codes, scope-kind metadata, create/update permission codes and explicit create/update field allowlists.
- Android eligibility is explicitly false for both entity types.
- Unknown entity types, unsupported operations, empty create/update payloads, non-string keys, null characters, nested values and unapproved fields are rejected.
- Inbound SyncChangeSubmission and record_sync_outbox_event both validate against the registry.
- sync.delivery.employee and sync.delivery.project were added to the access-control catalogue/global company_admin template, seeded into the development database and verified on the global template.

This is deliberately not Android delivery. The registry still lacks executable scope resolvers, dedicated field serializers, parent/child visibility, tombstone delivery, policy epochs, cache invalidation and device-specific delivery cursors. No business event producers were enabled. No schema migration was required. Full backend suite: **274 passed in 280.15 seconds**; Python compileall passed; Alembic check reported no new upgrade operations; git diff check clean.


## Sync delivery scope resolvers and serializers added — 1 December 2026

A second executable slice now exists in app/services/sync_delivery.py. It remains an internal service module; no Android pull endpoint was exposed and both entity policies remain android_enabled=false.

**Authorisation**
- Every scope resolver first requires the entity's company-level sync.delivery permission. That permission is a feature gate, not a substitute for domain authority. The mandatory build_android_delivery_statement entry point also checks android_enabled and rejects disabled entities before any database query.
- Project delivery applies projects.read through the existing authorised project-ID resolver and filters by company and active status in SQL before materialisation.
- Employee delivery applies employees.read through a dedicated SQL scope predicate. Company-level read authority covers the company. Otherwise every current employment assignment must match at least one of the user's active site, department or project grants. A mixed-scope employee with one covered and one uncovered current assignment is withheld as a whole. A scoped user cannot receive an employee with no current assignment.
- Direct entity resolution returns the same 404 for missing and out-of-scope records.

**Serialisation**
- Employee and project use separate explicit JSON-compatible projections.
- Employee middle name and all other fields not in the delivery allowlist are excluded.
- The serializer verifies that its actual output keys exactly match the policy registry's delivery_fields.

**Validation**
- Focused sync, policy and role-isolation suite: **64 passed**.
- Python compileall passed.
- The full backend suite has not yet been rerun for this slice.
- No schema migration, event producer or HTTP delivery endpoint was added. Android remains disabled; the device-specific delivery ledger, policy epochs, invalidation/purge, snapshot recovery, parent/child rules and tombstone delivery remain open.

## Per-device filtered-delivery ledger foundation added — 1 December 2026

A first database/service slice for Android's independent delivery sequence is now implemented. It is intentionally not wired to an HTTP pull or acknowledgement endpoint; Android remains disabled.

**Database**
- New `sync_device_delivery_states` stores a device-local scanned-through company revision, next delivery sequence, last acknowledged delivery sequence, policy epoch/fingerprint and snapshot-required flag.
- New `sync_device_delivery_entries` maps an authorised outbox event to a monotonic per-device delivery sequence and policy epoch. Composite company-bound foreign keys prevent cross-company device/event references; uniqueness prevents duplicate event issuance or duplicate sequence numbers for a device.
- Migration `fa82c777e08c` adds both tables. It has been applied to the development database.

**Service primitives**
- `app/services/sync_delivery_ledger.py` fingerprints the authenticated user's active membership-role permission/scope grants.
- Device state creation starts in snapshot-required mode. A changed grant fingerprint retires the old ledger, increments the policy epoch, invalidates the previous acknowledgement range and requires a fresh snapshot before deltas resume.
- Snapshot completion establishes the global revision from which subsequent delta scanning may begin.
- Already-authorised events can be issued idempotently in a device-local sequence. A separate scanned-through watermark can advance across events withheld by the future scope evaluator.
- Pending entries are returned in stable device-sequence order. Acknowledgement is restricted to a contiguous prefix of entries actually issued in the current epoch.
- State access rechecks sync.connect and verifies the device is bound to the authenticated membership. This is a lower-level foundation, not a substitute for per-entity delivery permission and record-scope evaluation.

**Important remaining limits**
- No Android HTTP pull, acknowledgement or snapshot endpoint was added.
- The fingerprint currently detects membership-role permission/scope grant changes. It does not yet detect every domain-data change that can alter record visibility, such as an employee's assignments changing. Those scope-change invalidations, tombstones, parent/child integrity and local-cache purge instructions remain mandatory before Android enablement.
- Snapshot consistency, concurrent first-state creation, bounded outbox scanning and end-to-end retries still need route-level design and tests.
- The existing GM desktop company-wide cursor is unchanged and remains separate from the new Android ledger.
- No business event producers were enabled.

**Validation so far**
- Focused sync/policy suite: **45 passed** before the final permission-binding hardening; latest policy suite: **23 passed**.
- Full backend suite: **283 passed in 212.87 seconds**.
- Python compileall passed; Alembic check reported no new upgrade operations; git diff check clean.
- Migration applied successfully to the development database.
- No push issued. Android remains blocked.

## Device delivery payload isolation strengthened — 1 December 2026

The device delivery ledger now stores its own immutable, pre-serialised projection rather than exposing the raw outbox payload through its pending-delivery reader.

- Each delivery entry stores the event identity/revisions, operation metadata, schema version, policy epoch and a JSONB projection.
- `record_device_delivery` requires the caller's currently scope-resolved ORM record, verifies that its ID/company match the outbox event, and invokes the registered entity serializer. It does not copy the outbox payload.
- `list_pending_device_deliveries` returns only device delivery entries, not joined raw outbox events.
- Delete/tombstone delivery is explicitly rejected for now. This prevents a future endpoint from accidentally emitting delete events before the prior-recipient/cache-removal policy exists.
- A test deliberately gives the outbox a different project name and verifies the device ledger contains the current serializer projection instead.

Migration `bb5c4c9e11b4` adds the delivery projection fields and is applied to the development database. Focused sync/policy tests: **45 passed**. Full backend suite: **283 passed in 215.51 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; git diff check clean. Android remains disabled and no HTTP endpoint or operational event producer is enabled.

## Bounded Android outbox scanner and scope-loss invalidation added — 1 December 2026

An internal scanner now connects the per-device ledger to the existing entity scope resolvers, while keeping Android disabled in production policy.

- The device policy fingerprint now includes the registered entity policy, Android eligibility, projection allowlist and explicit delivery schema version, in addition to current membership-role grants and scopes. A policy change forces a new snapshot.
- The bounded scanner processes global outbox events in company-revision order. It advances the separate scan watermark across events withheld by policy, so filtered records do not cause endless rescanning or consume device delivery sequence numbers.
- Entity types that are not enabled for Android are skipped. Eligible records are resolved through `resolve_android_sync_entity`, which uses the mandatory Android-enabled guard and database-side current scope query before the serializer is invoked.
- The scanner stores only the safe per-device projection. It never returns raw outbox payloads.
- If a previously delivered record is now inaccessible, missing, or deleted, the scanner retires the device's old delivery epoch and requires a cache-replacing snapshot. It does not silently skip the event and leave stale data on the device.
- Unknown entity policies fail closed. A tombstone for a never-delivered entity can be skipped; one affecting a previously delivered entity triggers snapshot recovery because individual purge/tombstone delivery is not yet implemented.
- The registry fingerprint includes delivery schema version. Increment this version whenever serializer semantics or fields change.

Focused sync/policy tests: **46 passed** for the ledger and safe projection slice, then **24 passed** for the scanner/policy suite. After adding the snapshot cache manifest and snapshot revalidation, the focused sync/policy suite passed **46 tests** and the full backend suite passed **284 tests in 267.69 seconds**. Python compileall passed; Alembic check reported no new upgrade operations; git diff check clean. No Android HTTP route, production enablement or operational event producer was added.

## Snapshot cache manifest added — 1 December 2026

A third per-device persistence layer now tracks the entity identities actually present in each Android cache, including records delivered in the initial snapshot.

- New `sync_device_delivered_entities` records device/entity identity, current policy epoch and last delivered company revision.
- Snapshot completion now requires an explicit list of included entity records, validates each against the Android-enabled policy and serializer, and registers every cached entity.
- Delta delivery updates the same register. The scanner consults it, not just the delta ledger, when deciding whether an inaccessible/deleted entity requires cache invalidation.
- Permission/policy or record-scope invalidation clears both delta entries and the snapshot cache manifest. The next connection must perform a full replacement snapshot.
- Regression coverage specifically verifies that an entity present only in the initial snapshot is still detected and purged from the device's entitlement epoch after it leaves scope.

Migration `fc13f8cdeb9b` adds the cache manifest table and is applied to the development database. Focused sync/policy suite: **24 passed** before snapshot-completion revalidation; the final focused suite passed **46 tests** and the full backend suite passed **284 tests in 267.69 seconds**. Android remains disabled; no HTTP route or operational event producer is enabled.

Snapshot completion was further hardened after review: it now rechecks the device binding and active sync.connect membership, compares the policy fingerprint before and after resolving the supplied snapshot manifest, and resolves every entity again through the Android-enabled current-scope query. If any included entity is no longer authorised or grants change during generation, the snapshot is invalidated and the caller must restart rather than deliver stale contents. It also rejects a snapshot revision ahead of the current company outbox sequence. The eventual HTTP snapshot route must still use a consistent database snapshot/transaction isolation boundary; before/after checks alone do not make a multi-query snapshot serialisable.
