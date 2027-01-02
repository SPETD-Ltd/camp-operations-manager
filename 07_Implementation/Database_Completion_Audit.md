# CampOps Database Completion Audit

> **Historical-status clarification (2 January 2027):** This document preserves dated implementation snapshots. The baseline figures in section 1 and any statement that a migration is the "current Alembic head" describe the historical checkpoint recorded in that subsection, not the accumulated branch state today. The current audit baseline and reconciliation status are maintained separately in `00_Project_Control/Audit_Reconciliation_20270102.md`. Do not use this historical document alone to determine the current branch graph, migration heads or test status.


**Date:** 1 December 2026
**Status:** Active implementation control document
**Purpose:** Track the gap between the approved/working logical data models and the live PostgreSQL/FastAPI implementation. This is an engineering status document, not a declaration of formal model approval.

## 1. Verified baseline

- Git branch: `main`
- Audit baseline commit: `e4e2ab3`
- Prior verified checkpoint: ba70093. At inspection, origin/main also pointed to ba70093. The assistant did not issue a git push. This missing-tool investigation milestone and its documentation are committed locally as one commit. Main is one commit ahead of origin/main. No push was issued.
- PostgreSQL database: `camp_operations`
- Current Alembic revision: a4e5ad53a3ae
- Public database tables: 136
- Inventory tables: 33
- Granular inventory permissions: 49
- Full backend regression suite: **232 passed in 188.63 seconds**
- Alembic model/schema check: **No new upgrade operations detected**
- Python compile check: passed
- Tracked-file `git diff --check`: passed
- Development database is healthy and reachable through the local PostgreSQL socket.

The live database contains test-company records as well as the SPETD bootstrap company. SPETD currently has zero sites, employees and projects. This is consistent with the initial decision to enter company operational records manually rather than migrate historical payroll/attendance data. Existing test-company records and audit history must not be deleted as part of routine development.

The current implementation is a substantial foundation, not a completed operational database. Passing tests and matching Alembic metadata prove the current implementation is internally consistent; they do not prove that all 25 logical data models have been implemented.

## 2. Data-model implementation matrix

| Model | Domain | Current implementation status | Remaining database work |
|---|---|---|---|
| DM-001 | Core company and organisational structure | Partial | Complete organisational classifications, cost-centre boundaries, person identity relationships and remaining core invariants |
| DM-002 | Employees and employment | Partial | Employment-period lifecycle, emergency contacts, complete effective-dated assignments, leave/absence foundations, sensitive-data separation and remaining employee requirements |
| DM-003 | Projects and work assignments | Substantial partial | Complete project closeout/acceptance, remaining governance relationships and evidence links |
| DM-004 | Machinery, equipment and maintenance | Partial: machinery identity/history, assignments, meter readings, maintenance plans/events, inspections, defects, breakdown reports, repair work packages, mechanic assignments and progress history | Due calculation/automation, inspection templates, workflow APIs, post-clearance readiness workflow, parts/fuel integration, contractor master, telematics and synchronisation integration |
| DM-005 | Inventory and warehouse | Partial: central item catalogue and location APIs, immutable ledger and derived balances, goods receipt create/post API, stock request create/submit/decision API, per-location thresholds, request-linked reservations, reserved-vs-available balances, persistent reorder alerts, physical issue posting and separate receipt acknowledgement, controlled returns with condition-based disposition, controlled inter-location transfers with partial receipt and derived in-transit balances, independently reviewed in-transit loss/discrepancy closure, physical count snapshots with independent review and exact variance reconciliation, reviewed standalone stock adjustments with reason/direction and exact ledger linkage, independently reviewed full-to-opened/part-used drum reclassification, granular permissions and complete site/project-scoped physical-record read/write checks, full/empty diesel drum control, individually tracked reusable-tool identity register, immutable registration/issue/return/handover history, exact-asset issue/return custody, independent Team Clerk acknowledgement and complete project-level custody handover | Missing-tool investigation/recovery, repair clearance/retirement, tool-aware transfers/counts/adjustments, supplier/PO integration, delegated monetary approval limits, notification delivery/escalation, offline sync and operational UI |
| DM-006 | Purchasing and suppliers | Not yet implemented | Supplier register, requests, quotations/proformas, approvals, purchase orders, deliveries, discrepancies and supplier history |
| DM-007 | Kitchen, food and camp rations | Not yet implemented | Kitchen operations, food requests, meal/consumption records, ration planning, delivery/quality checks and links to inventory/purchasing |
| DM-008 | Health, safety and incidents | Partial: hazard reporting, stop-work actions, typed target scopes, operational restrictions and machinery safety interlocks; company-scoped incident register and API; lifecycle transitions; assignment and timeline history; investigation findings/reviews/supersession/conclusions; corrective-action register, assignment/due-date/progress/completion/effectiveness history; overdue register; resolution and formal closure-review gates; emergency contacts, operator-verified landing-zone register, provider-confirmed evacuation arrangements and versioned emergency response procedure register with explicit approval evidence | Clinical privacy domain, notifications/escalation, role-authorised restriction clearance workflows and remaining operational safety integrations |
| DM-009 | Facilities and camp infrastructure | Not yet implemented | Facility/building/infrastructure register, inspections, defects, maintenance and service interruptions |
| DM-010 | Communications, instructions and reporting | Partial foundations only | Authoritative communication records, instruction lifecycle/acknowledgement, messages, report records and delivery-independent history |
| DM-011 | Financial management and accounting | Deliberately deferred | Do not implement the accounting ledger until the accountant's requirements and review are available; preserve future integration boundaries |
| DM-012 | Productive operations | Not yet implemented | Initial rice-farming operational records and productive activity foundations, without duplicating specialist external systems |
| DM-013 | Production traceability and quality | Not yet implemented | Batch/lot traceability, inspections, quality results, non-conformances and provenance |
| DM-014 | Documents, attachments and records management | Partial: metadata and attachment APIs, target policy, private filesystem provider, resumable quarantine upload, bounded cleanup and durable malware-scan queue implemented | Trusted promotion into verified primary storage, authenticated download, retention/holds, derived representations, search, complete backup/restore verification and offline transfer remain outstanding |
| DM-015 | Notifications, alerts and event management | Not yet implemented as a complete domain | Durable event/notification records, recipients, acknowledgement, delivery attempts, escalation, reminders and deduplication |
| DM-016 | User accounts, roles and permissions | Substantial foundation | Complete role templates, delegated authority, scope review and alignment of every module's permission model |
| DM-017 | System configuration and reference data | Partial: company-scoped reference categories and effective-dated item versions implemented | Generic configuration items/business rules, scope overrides, approvals, user preferences, global categories and offline configuration distribution remain outstanding. The logical document remains a working draft |
| DM-018 | Training, competency, qualifications and authorisations | Substantial partial | Controlled reference values, evidence attachments, remaining scoped delegation, equipment-specific authorisations and future suitability integration |
| DM-019 | Workforce planning, skills allocation and availability | Early partial | Availability sources, planning periods, proposed/approved allocations, transfers, split-day allocation, conflicts and machinery/operator coordination. Current demand report is read-only |
| DM-020 | Operational scheduling, plans and tasks | Substantial partial | Remaining recurrence, instruction/evidence links, schedule/resource impact, complete closeout and cross-module requirements |
| DM-021 | Transport and fleet operations | Not yet implemented | Vehicle/fleet identity, journey requests, approvals, dispatch, trip records, fuel/usage and driver/vehicle constraints |
| DM-022 | Accommodation and residential facilities | Not yet implemented | Units/beds, occupancy, reservations, arrivals/departures, transfers, inspections, housekeeping and service status |
| DM-023 | Visitor management and site access | Not yet implemented | Visitor identity, hosts, entry/exit, access authorisation, restricted areas, escorts, deliveries and security events |
| DM-024 | Environmental management and resource monitoring | Not yet implemented | Observations, monitoring, waste, water/energy/fuel consumption, environmental incidents and corrective actions |
| DM-025 | Legal, regulatory, permits and contractual obligations | Not yet implemented | Obligation register, permits/licences, renewals, contracts, insurance, warranties and compliance calendar |

“Not yet implemented” means there is no complete authoritative backend/database domain for that model. It does not mean that no related field or helper exists anywhere in the current codebase.

## 3. Implemented foundation already present

The current schema and backend include:

- Company, site, department, project, position, employee and employment-assignment foundations.
- User accounts, roles, permissions, memberships, sessions and audit records.
- Attendance, work entries, pay rates, compensation settings and overtime review/reconciliation foundations.
- Project lifecycle and priority histories, site/department relationships, project locations, team appointments, formal team handovers and management decisions.
- Operational plans and revisions, stages, activities, milestones, tasks, task assignment history, contributors, dependencies, progress updates, completion reports and task workforce requirements.
- Competency and authorisation catalogues; employee competency assessments, qualifications, experience, operational authorisations and their histories.
- Training programmes, sessions, participation, session attendance, supervised practical-work records and programme/participation lifecycle history.
- Device registration and credential lifecycle plus secure inbound synchronisation batch foundations.
- Company-scoped reference-data categories, stable value identities, effective-dated immutable versions, historical/as-of lookup, hierarchy safeguards and separate reference-data permissions.
- Document identity/version metadata, company-scoped storage locations/copies, auditable soft-detachable attachments, target-scoped metadata/attachment APIs, a private filesystem provider, resumable quarantine uploads, bounded cleanup and a durable malware-scan queue. No verified primary-copy promotion or authenticated download is enabled.
- Durable synchronisation foundation: company/entity revisions, ordered outbox events, conflict records, GM device delivery/acknowledgement cursors and bounded GM desktop pull endpoint. Transactional event producers now cover Site, Department, Position, controlled reference-data categories/items/versions, EmploymentAssignment, Project, Employee and the registered Task aggregate/history event types. Coverage across the remaining operational domains is incomplete; local client replicas, bootstrap, inbound processing, conflict resolution and authority/failover remain outstanding.
- Machinery foundation: company-scoped categories/types/assets, type authorisation requirements, lifecycle/ownership/location/status histories, project/operator assignments, meter readings, maintenance plans/events, inspections, defects, breakdowns, repair work packages, mechanic assignments and append-only progress records. Operational APIs, due automation, inventory/fuel workflows and telematics remain outstanding.
- DM-008 safety foundation: company-scoped hazard reports, immediate stop-work actions, typed targets and operational restrictions. Database triggers block restricted machine project/operator assignment, return-to-service and available/assigned status; machine restrictions automatically append a restricted readiness event. Incident/investigation/corrective-action/emergency workflows remain outstanding.
- DM-005 inventory foundation: central item identity, storage hierarchy, immutable posted movement ledger, derived balance view, controlled physical count snapshots and reconciliation with independent review, reason-coded standalone stock adjustments with separate approval, independently reviewed full-to-opened/part-used drum reclassification, independently reviewed in-transit loss/discrepancy closure, goods receipts, approved stock requests, per-location reorder thresholds, request-linked reservations, reserved/available balances, full/empty 200 L drum tracking, persistent reorder alerts with append-only event history, physical issue headers and separate receipt acknowledgement, controlled returns linked to exact original issue lines with condition-based stock disposition, inter-location transfers with partial receipt and derived in-transit balances, plus reservation list/create/release and automatic fulfilment APIs. Individually tracked reusable tools have company-unique asset tags, stock-backed registration, immutable registration/issue/return/handover events, exact-asset issue/return lines, separate Team Clerk acknowledgements, project-level custody handovers with independent incoming acceptance and database-enforced custody state. Unsupported individual-tool transfers/counts/adjustments remain blocked. The item catalogue remains company-wide; all physical-location inventory reads and writes enforce company/site/project grants. Project-linked requests use exact project scope, and transfer reads require access to both endpoints. Negative stock, reservation overcommit, request issue limits, count staleness, adjustment reason/direction, container reclassification source linkage, transfer loss/receipt quantity limits and post-posting edits are guarded at the database boundary. Delegated monetary approval limits, remaining reusable-tool lifecycle workflows and supplier/PO integration remain outstanding.

## 4. Engineering principles for completing the schema

1. Logical data models and actual business procedures remain authoritative. Do not add tables merely because a generic framework makes them easy to create.
2. Preserve existing entities and identifiers. Extend or correct them; do not create parallel employee, project, site or company records.
3. Use company-safe foreign keys and constraints wherever a relationship must not cross company boundaries.
4. Use effective dates and append-only event/history records for decisions, approvals, transfers, status changes and corrections where history matters.
5. Separate current state from historical evidence. Do not overwrite approved records or silently erase earlier decisions.
6. Treat permissions and data scope as part of schema/API design, not a later user-interface feature.
7. Keep clinical medical records separate from operational fitness restrictions.
8. Keep financial accounting deferred; operational quantities and evidence may be recorded without prematurely building a general ledger.
9. Avoid dynamic executable business rules. Configuration must be typed, validated, versioned and auditable.
10. Do not turn every fixed lifecycle state into editable reference data. Stable state machines remain code-enforced; reusable classifications may be company-configurable.
11. Design the durable synchronisation journal, event identity, revisions, idempotency, tombstones and conflict records alongside the data model. The current inbound sync foundation is not a multi-master offline synchronisation engine.
12. Files and document metadata must be treated as one recoverable records system. A database-only backup is not a complete attachment backup.
13. No production data migration, historical attendance/payroll migration or destructive cleanup is authorised by this audit.
14. Each implementation slice requires migration review, targeted tests, full regression tests and schema drift checks. Create a backup checkpoint for materially destructive/irreversible changes and before production rollout; avoid unnecessary duplicate archives during routine additive development.
15. Local milestone commits are permitted under the user's delegated technical-lead authority after verification. Nothing is pushed without explicit user approval.

## 5. Recommended implementation order

### Stage A — Shared foundations

1. Continue DM-017 from the delivered reference-value foundation into typed, effective-dated company configuration only after its remaining scope and approval rules are resolved.
2. Implement DM-014 document identity, version metadata, attachment relationships and storage abstraction. Keep actual binary storage outside PostgreSQL.
3. Integrate the durable outbox service into every in-scope business mutation in the same transaction; implement record-specific conflict resolution and Android scope filtering. Only then proceed to local client journals and replica reconciliation. Do not claim full offline replica support until authority/failover and recovery are also implemented.
4. Finish the DM-016 permission/scope matrix for the operational roles before enabling delegated module actions.

### Stage B — Physical operations and safety

5. Complete DM-004 machinery, equipment, maintenance and readiness, including inspections, defects, breakdowns and repairs.
6. DM-008 hazards, stop-work, incidents and operational restrictions.
7. DM-009 facilities and infrastructure.
8. DM-005 inventory and warehouse.
9. DM-006 purchasing and supplier/delivery records.
10. DM-007 kitchen, food requests and rations.

### Stage C — Workforce and operational coordination

11. Complete DM-018 controlled reference values and DM-014 evidence links.
12. Complete DM-019 availability, planning periods, allocations, transfers, split-day work and conflict detection using authoritative sources from employment, attendance, training, safety and machinery.
13. Complete remaining DM-020 task/plan/instruction/evidence and schedule-impact relationships.
14. DM-010 formal instructions, communications and reporting.
15. DM-015 durable events, notifications, acknowledgements and escalation.

### Stage D — Additional operating domains

16. DM-021 transport and fleet.
17. DM-022 accommodation and residential facilities.
18. DM-023 visitor management and site access.
19. DM-012 initial rice-farming productive operations.
20. DM-013 production traceability and quality.
21. DM-024 environmental/resource monitoring.
22. DM-025 legal, regulatory and contractual obligations.

DM-011 accounting remains a separately authorised future phase after accountant review. The sequence may be adjusted where a verified dependency requires it, but foundational ownership and cross-module boundaries must be preserved.

## 6. Reviewer readiness gate

Do not send the database for external review until:

- The logical models have been checked for contradictions, duplicated ownership and unresolved business rules.
- All in-scope physical tables, keys, constraints, indexes and migrations exist.
- Company isolation and role/scope access have regression coverage.
- Effective dates, history, correction and lifecycle behaviour are covered.
- Synchronisation and document-storage limitations are explicitly documented.
- A clean database can be created from migrations and seeded safely.
- The full backend test suite passes.
- Alembic reports no model/schema drift.
- Backup and restore have been verified.
- Reviewers receive a clean, reproducible source snapshot and a focused review brief.

The reviewer gate is about database and domain-model readiness, not completion of all user interfaces or production deployment.


## 7. Latest DM-005 reusable-tool handover implementation

- Migration 86cb1ee06190 adds project-level custody handover headers and immutable tool lines, and links handed_over events to the exact handover line.
- The outgoing employee must have held a Team Clerk appointment on the project; the incoming employee must have a current or future Team Clerk appointment, rechecked at acceptance. Handover preparation snapshots every issued individual tool on the project and rejects mixed or inconsistent current custody. Acceptance is independent of the preparer and rechecks the full project tool set and every tool's current state.
- Database triggers enforce immutable handover identity/lines, lifecycle evidence, complete tool-set coverage and exact custody-event linkage. Acknowledgement updates the custodian projection only; it creates no stock movement or quantity change.
- Project advisory locks serialize issue, return and handover. Pending handovers can be cancelled by their preparer with a reason; terminal handovers are immutable.
- Permissions added: inventory.tools.handover and inventory.tools.handover.acknowledge; the SPETD company administrator role received them with an audit record.
- Validation: 232 backend tests passed in 178.32 seconds; migration downgrade/re-upgrade passed; Alembic check no drift; Python compile and git diff check passed.
- Current revision 86cb1ee06190; 134 public tables, 31 inventory tables, 46 granular inventory permissions. Test data cleaned; all inventory user triggers enabled.
- Local commits dc01aa7 and 4a8569d; branch is twenty-four commits ahead of origin/main. Nothing pushed.

**Next DM-005 work:** missing-tool investigation/recovery, repair clearance/retirement, tool-aware transfers/counts/adjustments, then supplier/PO integration and remaining inventory requirements. Delegated monetary approval remains blocked pending Q-INV-003.


### 7.1 Final tool-handover authorization hardening

Handover preparation now requires an outgoing employee with a prior Team Clerk appointment on the project and an incoming employee with a current/future Team Clerk appointment on that project. Incoming acknowledgement revalidates the appointment. The focused integrated test passed (1 test); the full backend suite passed again: **232 passed in 181.15 seconds**. No schema change or migration was required; Alembic head remains 86cb1ee06190.


## 8. Latest DM-005 missing-tool investigation and recovery implementation

- Migration a4e5ad53a3ae adds inventory_tool_missing_investigations and append-only inventory_tool_missing_investigation_notes, and links tool events through missing_investigation_id.
- Only issued tools with a project and recorded custodian can be reported missing through this workflow. Warehouse/in-stock discrepancies remain the responsibility of physical count and stock-adjustment workflows.
- Reporting appends missing_reported and marks the asset missing without creating a stock transaction or changing quantity.
- Notes are append-only and allowed only while the case is open. The reporting user cannot resolve their own case.
- Recovered appends recovered and restores issued status with the same project/custodian; any later return uses the existing return workflow.
- Confirmed lost appends missing_confirmed_lost and leaves the asset missing. No second stock decrease is posted because the original issue already reduced stock. No payroll deduction or employee punishment is triggered.
- Permissions added: inventory.tools.missing.report, inventory.tools.missing.investigate, inventory.tools.missing.resolve. The SPETD company administrator role received them with an audit event.
- Validation: focused workflow 1 passed in 7.61 seconds; full backend suite 232 passed in 188.63 seconds; migration downgrade/re-upgrade passed; Alembic check no drift; Python compile and git diff check passed.
- Current revision a4e5ad53a3ae; 136 public tables, 33 inventory tables, 49 granular inventory permissions. Test data cleaned; all inventory user triggers enabled.
- At checkpoint inspection HEAD and origin/main both pointed to ba70093; the assistant did not issue a git push. This milestone and its documentation are committed locally as one commit; no push was issued.

**Next DM-005 work:** damaged-tool inspection and repair clearance/retirement, exact-identity tool-aware transfers/counts/adjustments, then supplier/PO integration and remaining inventory requirements. Delegated monetary approval remains blocked pending Q-INV-003.


## 9. DM-014 document storage initial baseline — 3 December 2026

The following records the state before D1/D2 implementation. Current implementation status is recorded in subsections 9.1–9.3.

A focused design baseline is recorded in Document_Storage_and_Attachment_Design_20261203.md.

- Confirmed the existing Document, DocumentVersion, DocumentStorageLocation, DocumentStorageCopy and DocumentAttachment metadata schema is present.
- At the initial baseline there was no document API, binary provider, upload/download service, attachment-target resolver, document permission catalogue, retention-hold model or offline binary-transfer path.
- The design keeps file bytes outside PostgreSQL and defines an explicit storage-provider boundary. Physical storage roots remain server configuration, never client input or database paths.
- Document access is the intersection of document permission, confidentiality classification and target-record scope. A Task attachment cannot bypass tasks.read/project scope or document confidentiality.
- The upload design requires durable resumable sessions, server-side MIME/hash verification, quarantine, malware-scanning integration, atomic storage finalisation and authenticated downloads.
- Physical purge remains disabled until retention/hold rules and approval controls exist.
- Android document/attachment delivery remains disabled until encrypted device cache, revocation purge, resumable upload and restore integrity are proven.
- No backend code, schema, migration or production data was changed by this design pass.

**Next DM-014 implementation:** add durable upload sessions, quarantine and the trusted storage verification transition. Keep production binary upload/download disabled until the primary NAS, encryption, backup and malware-scanning decisions are resolved.

### 9.1 DM-014 D1 policy implementation — 3 December 2026

- Added twelve document permissions and synchronized them into the global company_admin template and local development catalogue. Existing company-owned roles were not silently changed.
- Implemented confidentiality checks, independent document-download permission and target resolvers for Project and Operational Task.
- Target checks enforce company ownership and the corresponding project/task permission. Missing and out-of-scope targets return the same 404.
- Focused document policy and catalogue tests: 6 passed.
- This is policy infrastructure only. No document API, upload/download endpoint, binary provider or schema migration has been introduced.

### 9.2 DM-014 D2 metadata and attachment API — 3 December 2026

- Added document metadata CRUD/lifecycle routes. Document-version identity and original metadata remain immutable; upload-state and upload-provenance fields follow a database-guarded lifecycle.
- Added attachment list/create/soft-detach routes for Project and Operational Task only.
- Attachment creation requires a verified document version and a checksum-verified primary storage copy in an active, healthy location. The version must belong to the selected document/company.
- Attachment purposes are a target-specific controlled enum; duplicate active links are rejected; detach requires a reason and preserves all file/document records.
- Document descriptions, actor identities and version change reasons are permission-redacted. Confidential/restricted metadata access and lifecycle changes are audited.
- Focused tests after D2: 9 passed. Full suite and Alembic check are currently running.
- No binary provider, upload/download service or database migration has been added. Android delivery remains disabled.
- Final D2 verification: **331 backend tests passed**; compileall and diff checks passed; alembic check reported no new upgrade operations.

### 9.3 DM-014 D3 provider foundation — 3 December 2026

- Added a provider Protocol and safe local filesystem implementation with existing-root/mount checks, descriptor-relative no-follow path handling, atomic no-overwrite writes, streaming size limits, SHA-256 verification and health checks.
- Ten isolated provider tests pass. Mount enforcement defaults to true when loaded from the environment; local non-mounted development storage requires an explicit false override. No DB schema or migration was introduced.
- Provider is not configured or wired into the API. Upload/download remains disabled until resumable session and quarantine workflow is implemented and infrastructure is approved.
- Attachment policy was tightened to require target read plus manage authority, target-specific purpose values, and a recently health-checked primary location with verified copy timestamps.
- Final D3 provider verification: **340 backend tests passed**; 15 focused document/provider tests passed; compileall and diff checks passed; Alembic reported no new upgrade operations.

### 9.4 DM-014 D3 resumable upload ledger schema — 3 December 2026

- Migration 61d2ff58feac applied locally. Adds company/document/version/user/device-bound upload sessions and immutable chunk receipts.
- Added a non-downloadable quarantined DocumentVersion state.
- Database triggers enforce sequential contiguous chunk insertion, one-chunk progress increments, immutable chunk receipts/session identity and allowed upload-session state transitions.
- Partial unique index prevents concurrent active upload sessions for the same document version.
- Focused upload-ledger trigger/state test passes. Alembic check reports no further model/schema drift.
- No chunk upload API, assembly, malware scanning, or download endpoint has been enabled yet.
- Focused D3 schema/provider/attachment suite after migration: **17 passed**.
- Follow-up migration 131e2d142ca6 tightens complete-before-assembly, full-size non-final chunk, expiry and session-delete guards. Applied locally; upload-ledger test passes; Alembic check reports no drift.


### 9.5 DM-014 D3 resumable quarantine intake and cleanup — 3 December 2026

- Added authenticated resumable upload-session/status, bounded chunk upload and finalisation routes. Uploads are assembled from immutable chunk receipts, independently hashed, MIME-sniffed and placed only in quarantine.
- Added database-backed sequential chunk receipts, one-way cleanup markers and bounded cleanup processing for expired/stuck sessions, staging chunks and deterministic orphan quarantine objects.
- Registered quarantine objects are preserved by cleanup, including after a later failure state. Cleanup service/timer exists locally but remains disabled because approved storage is not configured.
- Quarantine remains non-downloadable and cannot be attached. No primary storage copy is created.
- The full backend suite reached 358 passed after the ClamAV Unix-socket transport adapter was added and tested. No production storage root or ClamAV daemon is configured.

### 9.6 DM-014 D4 durable malware-scan queue — 3 December 2026

- Migration 48ffe5c922a0 adds document_scan_jobs and immutable document_scan_attempts; it was applied to the local development database and was the Alembic head at this 3 December 2026 checkpoint. Later migrations superseded that historical head.
- Upload finalisation creates the idempotent scan job in the same database transaction as the quarantined upload record.
- The worker claims jobs with FOR UPDATE SKIP LOCKED, commits the lease before scanning, reclaims expired leases, marks exhausted crashed attempts failed and uses bounded exponential retry for scanner/storage failures.
- The worker verifies quarantine size/SHA-256 before scanning and hashes the exact stream consumed by the scanner. A mismatch cannot be recorded as clean.
- Attempt rows are append-only by database trigger. scripts/production_database_roles.sql now revokes UPDATE/DELETE on document_scan_attempts for campops_app.
- Clean and infected outcomes update only the scan job. They do not promote files, mark versions verified, create primary copies or enable downloads. Promotion remains a separate gated workflow.
- Added a bounded worker script and systemd service/timer templates. They pass systemd validation but are not installed or enabled. No ClamAV daemon, scanner socket, approved storage root, signature freshness policy or production storage configuration exists.
- Full backend suite after the stream-integrity hardening: 366 passed in 284.36 seconds. Python compileall, git diff --check, alembic check and systemd unit verification passed.
- Current branch main and origin/main both point to 6d0106d; implementation and documentation changes remain uncommitted at this checkpoint. Untracked audit/reviewer artifacts are intentionally excluded.


## 10. January 2027 audit consolidation checkpoint

- The current audit branch has one Alembic head, `b7d2e4f6a8c1`. It extends the reconciled migration graph, adds optional employee attribution for user-initiated machinery defect lifecycle transitions, and replaces the generic `document_versions` append-only trigger with a dedicated upload-lifecycle guard. The downgrade refuses to discard machinery attribution history and restores the generic document-version guard. The guarded test database was upgraded using `scripts/migrate_test_database.sh`; the runner confirmed `DATABASE SAFETY CHECK PASSED` for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No production database was used.
- The protected-history inventory contains 58 tables: 57 strict append-only histories plus one lifecycle-guarded `document_versions` table. Version identity and original metadata, DELETE and TRUNCATE remain protected; only valid upload-state transitions and the associated upload-provenance columns are mutable. The runtime role receives column-level UPDATE grants for those six lifecycle columns only.
- Migration-integrity tests passed **10/10**. The document API selection passed **29 tests**, and the one remaining state-ledger test passed after its fixture was aligned with the valid `uploading` to `quarantined` transition. The upload pipeline and promotion paths were included in the document API selection. Model/database table, foreign-key and check-constraint parity tests remain part of the final validation.
- Machinery repair mutations now use deterministic linked-breakdown, linked-defect, repair-row locking; defect transitions lock linked repairs in stable ID order. Repair-created `repair_planned` transitions are recorded in append-only history, and additional repair creation preserves an already `in_repair` defect. Inspection checklist versions remain immutable; the API derives the active version from the latest version record rather than updating historical rows.
- Focused validation recorded on this branch: **18 passed** across migration, schema and repair-history/lock-order tests; **8 passed in 29.27s** across machinery regression fixes and repair-state coverage; and **18 passed in 16.61s** across Android snapshot policy gating, sync-device existence-oracle protection, safety incident event-type parity, sync serialization retry and migration-integrity checks. A broader machinery selector previously reported 46 passed and six failures; all six failing cases were subsequently included in the eight-test follow-up and passed. These are focused and split-run results, not a complete backend-suite pass.
- Production migration execution, production-role application, backup/restore verification and the full backend suite remain release-gate work. No production migration, PR, CI run or merge to `main` has been initiated.
