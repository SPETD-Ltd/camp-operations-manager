
# Camp Operations Manager
# Project Progress Log

**Document ID:** PROG-001  
**Version:** 0.2  
**Status:** Working document  
**Created:** 22 November 2026  
**Last updated:** 22 November 2026

---

## 1. Purpose

This log records the progress of the Camp Operations Manager project.

It provides a chronological record of:

- Work completed.
- Documents created and reviewed.
- Requirements and decisions consolidated.
- Architecture work still outstanding.
- Field validation and operational feedback.
- Testing and implementation milestones.
- Important changes to project direction.

This document records project progress. It does not replace the Requirements Register, Decision Register or Open Questions Register.

## 2. Project status overview

| Area | Current status |
|---|---|
| Overall project | Architecture consolidation |
| Project directory structure | Created |
| Project README | Initial working draft complete |
| Requirements Register | Initial working draft complete |
| Decision Register | Initial working draft complete |
| Progress Log | Version 0.2 |
| Open Questions Register | Initial working draft complete |
| Architecture review | Beginning |
| Data model consolidation | Pending |
| Module specifications | Existing requirements to be consolidated |
| Technical stack selection | Pending |
| Application development | Not started |
| Field validation | Ongoing operational discovery |
| Production deployment | Not started |

## 3. Completed work

### 22 November 2026 — Project documentation structure

**Status:** Completed

Created the main project directory:

`Operation management software project`

Created the documentation structure covering:

- Project control.
- Architecture.
- Shared data model.
- Operational modules.
- User experience and design.
- Reports and manuals.
- Testing and field validation.
- Future implementation.
- References.
- Archive.

The directory structure was checked using the Linux filesystem.

### 22 November 2026 — README

**Status:** Completed — Working Version 0.1

Created the main project README.

It records:

- Project purpose.
- Core architecture principles.
- Supported platforms.
- Planned operational modules.
- User experience requirements.
- Infrastructure and security direction.
- Development philosophy.
- Initial scope boundaries.
- Documentation organisation.
- Project governance.

The document was saved and checked in the project directory. An initially incomplete copy was replaced with the complete version.

### 22 November 2026 — Requirements Register

**Status:** Initial working draft completed

Created the first consolidated requirements register.

It covers:

- Overall system architecture.
- Infrastructure and security.
- Company and organisational structure.
- Employees and workforce.
- Attendance and payroll.
- Projects and planning.
- Machinery and workshop.
- Inventory and purchasing.
- Communications and reporting.
- Dashboards and user experience.
- Safety and facilities.
- Contractors.
- Implementation and testing.
- Deferred future capabilities.

The register remains subject to detailed consistency and completeness review.

### 22 November 2026 — Decision Register

**Status:** Initial working draft completed

Created the first consolidated decision register.

It records the established architectural and operational direction, including:

- One company-wide system.
- Central authoritative database.
- Complete local management replicas.
- Offline-first operation.
- Secure infrastructure and backups.
- Shared employee identity and data.
- Organisational roles and authority.
- Project and workforce management.
- Machinery and workshop responsibilities.
- Inventory and purchasing boundaries.
- Communications and reporting.
- Dashboard and interface principles.
- Development and transition approach.

Open and provisional technical matters remain explicitly identified.

### 22 November 2026 — Progress Log

**Status:** Version 0.2

Created and updated this chronological progress record.

### 22 November 2026 — Open Questions Register

**Status:** Initial working draft completed

Created the first consolidated open questions register.

It separates genuinely unresolved matters from established working decisions.

It covers:

- Architecture and infrastructure.
- Data model and organisational structure.
- Employees, attendance and payroll.
- Projects and workforce.
- Machinery and workshop.
- Inventory and purchasing.
- Communications and user experience.
- Safety and facilities.
- Future financial management and integrations.

The register identifies matters requiring technical validation, legal confirmation, operational review or future decisions.

## 4. Current work

### Architecture consolidation

**Status:** Beginning

The immediate objective is to consolidate the accumulated operational requirements and architectural discussions into a coherent, internally consistent project specification.

The work must identify:

- Confirmed business requirements.
- Confirmed architectural decisions.
- Technical recommendations requiring validation.
- Unresolved questions.
- Dependencies between modules.
- Risks and possible contradictions.
- Matters requiring field validation.

### Foundational project-control documentation

**Status:** Initial set completed

The five foundational documents are:

1. `README.md`
2. `Requirements_Register.md`
3. `Decision_Register.md`
4. `Progress_Log.md`
5. `Open_Questions_Register.md`

All five have been created and checked by the project owner.

They are initial working documents, not a final approved specification.

## 5. Next planned work

1. Create the Architecture Overview.
2. Consolidate the overall system architecture and component relationships.
3. Review the central server and local management replica design.
4. Define the offline operation and synchronisation architecture.
5. Consolidate security, access control and administration requirements.
6. Review the shared company data model and module boundaries.
7. Review deployment requirements across Linux, macOS, Android and web.
8. Cross-check the architecture against the Requirements and Decision Registers.
9. Update the Open Questions Register as technical questions are answered or discovered.
10. Proceed to detailed module specifications only after the architectural foundations are sufficiently clear.

## 6. Development status

No new application code has been written for Camp Operations Manager.

No production server has been installed or purchased.

No changes have been made to the existing attendance and payroll tools as part of this project.

The current phase is documentation, architecture consolidation and operational validation.

## 7. Important project constraints

The following constraints remain in force:

- Existing attendance and payroll tools must remain untouched.
- No premature application coding before architecture agreement.
- No unnecessary operating-system or laptop configuration changes.
- No production deployment before proper testing.
- No confidential company data in public repositories.
- Both General Managers must retain complete company database replicas.
- Linux and macOS remain first-class desktop platforms.
- Offline operation and safe synchronisation are foundational.
- Operational procedures must guide software design, not the other way around.
- The finished system must be maintainable and transferable.

## 8. Progress update format

Future progress entries should use this structure:

### Date — Work description

**Status:** Completed / In progress / Blocked / Deferred

**Work performed:**

Brief description of the work completed.

**Result:**

What was produced, verified or learned.

**Outstanding matters:**

Remaining work, dependencies or questions.

**Related references:**

Relevant requirement IDs, decision IDs, documents or test references.

## 9. Project history and version control

This log is chronological.

Older entries must not be silently rewritten to make historical progress appear different.

Corrections and changes should be recorded as new entries.

A completed document does not automatically mean the underlying architecture has been approved.

A completed design does not automatically mean the software has been implemented or tested.

---


## 18 December 2026 — Task decimal domain minimum validation

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Added payload-level minimum validation for optional `task.expected_duration_hours` and `task_workforce_requirement.estimated_hours_per_person`.
- Both fields must be strictly greater than zero when supplied; nullable values remain valid.
- Added regression coverage for zero, negative, positive-minimum and null values.
- Updated Replica Engine documentation.

**Validation:**

- Focused `tests/test_payload_validation.py`: 149 passed.
- Full Replica Engine suite: 953 passed.
- Cumulative `git diff --check` against `fix/replica-fixed-quantity-domain-bounds`: clean.

**Implementation impact:** Replica Engine payload validation and tests/documentation only. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Related reference:** Draft PR #120, `fix/replica-task-decimal-domain-minimums`.


## 18 December 2026 — Task schedule date-order validation

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Compared delivered Task and Task workforce-requirement payloads against their backend model CHECK constraints.
- Identified two date-order invariants not enforced by payload validation or the existing cross-document validator:
  - A Task target completion date cannot precede its planned start date when both are present.
  - A workforce requirement end date cannot precede its required start date when both are present.
- Confirmed both field pairs are included in the approved GM delivery contracts.

**Implementation:**

- Added entity-specific payload validation for both schedule-date pairs.
- Reversed endpoints are rejected; equal dates and nullable endpoints remain valid.
- Added regression tests and updated the Replica Engine README.
- No backend schema or production sync changes were required.

**Validation:**

- Focused `tests/test_payload_validation.py`: 155 passed.
- Full Replica Engine suite: 959 passed.
- Cumulative `git diff --check` against `fix/replica-task-decimal-domain-minimums`: clean.

**Related reference:** Draft PR #121, `fix/replica-task-date-order-constraints`.


## 18 December 2026 — Task assignment employee-change validation

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Audited the backend `OperationalTaskAssignmentHistory` CHECK constraint requiring `previous_employee_id` to be null or different from `new_employee_id`.
- Confirmed both employee references are delivered in the approved GM payload and are already subject to visibility validation.
- Confirmed neither payload validation nor Task cross-document validation previously enforced the distinct-employee rule.
- Added entity-specific payload validation and regression coverage for identical IDs, different IDs, and an initial assignment with no previous employee.
- No backend schema, migration, API, or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 158 passed.
- Full Replica Engine suite: 962 passed.
- Cumulative `git diff --check` against `fix/replica-task-date-order-constraints`: clean.

**Related reference:** Draft PR #122, `fix/replica-task-assignment-employee-change`.

## 18 December 2026 — Task dependency end-state validation

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Audited the backend `OperationalTaskDependency` end-state CHECK against the approved GM delivery projection.
- Confirmed the projection includes `is_active` and `ended_at`, but intentionally excludes end-actor and end-reason fields.
- Added payload validation requiring active dependencies to have a null `ended_at`, and inactive dependencies to have a non-null `ended_at`.
- Applied the invariant to complete delivery payloads and update payloads.
- Added regression tests for valid and invalid lifecycle states in both paths, and updated the Replica Engine README.
- No backend schema, migration, API, or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 166 passed.
- Full Replica Engine suite: 970 passed.
- Cumulative `git diff --check` against `fix/replica-task-assignment-employee-change`: clean.

**Related reference:** Draft PR #123, `fix/replica-task-dependency-end-state`.


## 18 December 2026 — Task dependency identity and relationship-type validation

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Continued the backend CHECK-constraint audit for `OperationalTaskDependency`.
- Confirmed the GM delivery projection includes both task references and `relationship_type`.
- Added rejection of self-referential dependencies and unsupported relationship types, matching the backend CHECK constraints.
- Added regression coverage for all four supported relationship types, invalid relationship types, self-reference and distinct task references.
- Corrected the synthetic dependency fixture to use a supported default relationship type.
- No backend schema, migration, API, or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 173 passed.
- Full Replica Engine suite: 977 passed.
- Cumulative `git diff --check` against `fix/replica-task-dependency-end-state`: clean.

**Related reference:** Draft PR #124, `fix/replica-task-dependency-identity-type`.

## 18 December 2026 — Delivered Task status invariant validation

**Status:** Implemented; local validation pending.

**Work performed:**

- Audited the backend `OperationalTask` status, priority and status-dependent CHECK constraints against the approved GM delivery projection.
- Confirmed the projection includes status, priority, acknowledgement/verification requirement flags and relevant lifecycle timestamps, while withholding responsible-user visibility in some cases and all private actor/reason fields.
- Added complete-projection validation for supported Task statuses and priorities, plus the delivered timestamp/flag requirements for acknowledged, in-progress, blocked, suspended, cancelled, completed and verified states.
- Added validation of `task_status_history.new_status` against the backend Task status domain.
- Partial Task updates validate a supplied status value only; state-dependent checks remain on complete projections.
- Added regression tests and updated the Replica Engine README. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 215 passed.
- Full Replica Engine suite: 1,019 passed.
- Cumulative `git diff --check` against `fix/replica-task-dependency-identity-type`: clean.

**Related reference:** Draft PR #125, `fix/replica-task-status-delivery-invariants`.

## 18 December 2026 — Task workforce-requirement delivery invariants

**Status:** Implemented; local validation pending.

**Work performed:**

- Audited `OperationalTaskWorkforceRequirement` CHECK constraints against the registered GM delivery projection.
- Added current/superseded timestamp parity validation using `is_current` and `superseded_at`; actor and reason fields remain excluded from the projection.
- Added conditional catalogue-level validation: competency and authorisation levels require a genuinely present corresponding reference. A restricted reference is not treated as absent because its ID is redacted by permission policy.
- Partial updates validate current/superseded parity only when both fields are supplied together.
- Added regression tests and updated the Replica Engine README. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 227 passed.
- Full Replica Engine suite: 1,031 passed.
- Cumulative `git diff --check` against `fix/replica-task-status-delivery-invariants`: clean.

**Related reference:** Draft PR #126, `fix/replica-task-workforce-requirement-invariants`.

## 18 December 2026 — Task accountable-owner delivery invariant

**Status:** Completed — Backend constraint parity implemented and locally validated.

**Work performed:**

- Audited the backend `ck_operational_task_owner_required` constraint against the Task GM projection.
- Enforced accountable-owner presence for `assigned`, `acknowledged`, `in_progress`, `blocked`, `suspended`, `completed` and `verified` statuses using `responsible_employee_visibility`.
- Preserved permission-restricted employee references: a redacted UUID with `restricted` visibility is not treated as a missing owner.
- Partial updates reject an explicitly null owner for an owner-required status, while an omitted owner remains unknown and is not inferred to be null.
- Added regression tests and updated the Replica Engine README. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 262 passed.
- Full Replica Engine suite: 1,070 passed in 5.46s.
- Cumulative `git diff --check` was run against `fix/replica-task-active-contributor-owner-separation`; no errors were reported in the pasted terminal output.

**Related reference:** Draft PR #127, `fix/replica-task-owner-delivery-invariant`.


## 18 December 2026 — Active Task contributor and accountable-owner separation

**Status:** Completed — Backend rule parity implemented and locally validated.

**Work performed:**

- Audited the backend Task contributor and assignment API rules: an employee cannot be both the accountable owner and an active contributor on the same Task.
- Confirmed the GM projections expose both employee IDs with explicit visibility markers, while permission-restricted IDs are redacted.
- Added cross-document validation that rejects an active contributor matching the accountable owner when both references are visible.
- Restricted references are not compared, and ended contributor history does not block later assignment as accountable owner.
- Added regression tests and documented the visibility boundary. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_task_cross_document_validation.py`: 14 passed.
- Full Replica Engine suite: 1,051 passed in 6.43s.
- Cumulative `git diff --check` against `fix/replica-task-owner-delivery-invariant`: clean.

**Related reference:** Draft PR #128, `fix/replica-task-active-contributor-owner-separation`.


## 18 December 2026 — Project status and priority domain validation

**Status:** Complete — local validation passed.

**Work performed:**

- Compared the backend `Project` model CHECK constraints with the registered GM delivery and update fields.
- Confirmed `status` and `priority` are both delivered and updateable.
- Added complete-projection and partial-update validation for the backend status and priority domains.
- Added regression coverage for accepted and rejected values. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 335 passed in 0.61s.
- Full Replica Engine suite: 1,143 passed in 6.34s.
- Cumulative `git diff --check` against `fix/replica-stock-reservation-domain-invariants`: completed with no errors reported.

**Related reference:** Draft PR #129, `fix/replica-project-domain-validation`.


## 18 December 2026 — Project assignment domain and date invariants

**Status:** Complete — local validation passed.
**Work performed:**

- Audited backend CHECK constraints and GM projections for project site assignments, project department assignments, and project team appointments.
- Added validation for site relationship types (`primary`, `supporting`), department relationship types (`responsible`, `supporting`), and team appointment responsibilities (`team_leader`, `team_clerk`).
- Added delivered date-order checks requiring optional `end_date` to be on or after `start_date` for all three entities.
- Added accepted/rejected domain and date-boundary regression tests. No backend schema, migration, API or sync-policy changes. These assignment entities remain outbound-only in the sync policy.

**Validation:**

- Focused `tests/test_payload_validation.py`: 274 passed in 0.52s.
- Full Replica Engine suite: 1,082 passed in 6.13s.
- Cumulative `git diff --check` against `fix/replica-project-domain-validation`: clean (no output or errors).


**Related reference:** Draft PR #130, `fix/replica-project-assignment-invariants`.


## 18 December 2026 — Project assignment invariant validation results

**Status:** Completed — local validation passed.

**Validation:**

- Focused `tests/test_payload_validation.py`: 274 passed in 0.52s.
- Full Replica Engine suite: 1,082 passed in 6.13s.
- Cumulative `git diff --check` against `fix/replica-project-domain-validation`: completed with no errors reported.

**Related reference:** Draft PR #130, `fix/replica-project-assignment-invariants`.


## 18 December 2026 — Reference data casing and parent identity validation

**Status:** Completed — local validation passed.

**Work performed:**

- Audited the backend reference category, reference item and reference item version CHECK constraints against their registered GM delivery projections.
- Added uppercase-code validation for reference categories and items, lowercase owner-module validation for reference categories, and rejection of reference-item versions whose parent item is the item itself.
- Added regression coverage and documented the projection boundary.
- Corrected a misplaced pytest parametrization decorator discovered during the first local test collection; the corrected branch was retested successfully.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 282 passed in 0.47s.
- Full Replica Engine suite: 1,090 passed in 5.55s.
- Cumulative `git diff --check` against `fix/replica-project-assignment-invariants`: command completed; no diff-check errors were reported.

**Related reference:** Draft PR #131, `fix/replica-reference-data-domain-invariants`.


## 18 December 2026 — Employment date-order validation

**Status:** Completed — local validation passed.

**Work performed:**

- Audited the backend `EmploymentAssignment` and `EmploymentPeriod` date CHECK constraints against the registered GM delivery contracts.
- Confirmed both entities deliver `start_date` and nullable `end_date`.
- Added date-order validation requiring `end_date` to be on or after `start_date` for complete delivered employment assignments and periods.
- Employment-assignment partial updates enforce the comparison when both dates are supplied. The employment-period update allowlist does not expose `start_date`, so its comparison is limited to complete projections.
- Added regression coverage for reversed dates, equal dates and the employment-assignment partial-update path.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 287 passed in 0.47s.
- Full Replica Engine suite: 1,095 passed in 5.52s.
- Cumulative `git diff --check` against `fix/replica-reference-data-domain-invariants`: completed with no errors reported.

**Related reference:** Draft PR #133, `fix/replica-employment-period-date-invariants`.



## 18 December 2026 — Inventory stock-reservation domain validation

**Status:** Completed — locally validated.

**Work performed:**

- Audited the `InventoryStockReservation` backend CHECK constraints against its registered GM delivery and update projections.
- Added validation for uppercase reservation codes, strictly positive reserved quantity, non-empty unit, available stock condition, valid optional container states and supported reservation statuses.
- Released and cancelled complete projections require the delivered `released_at` timestamp. The backend additionally requires release actor and reason evidence, but those private fields are excluded from the GM projection and are not inferred.
- Partial updates validate supplied status values and reject an explicitly null release timestamp when setting a released/cancelled status. An omitted timestamp remains unknown.
- Added regression tests and updated the Replica Engine README.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 305 passed in 0.62s.
- Full Replica Engine suite: 1,113 passed in 6.48s.
- Cumulative `git diff --check` against `fix/replica-employment-period-date-invariants`: completed with no errors reported.

**Related reference:** Draft PR #134, `fix/replica-stock-reservation-domain-invariants`.

## 18 December 2026 — Reusable tool asset domain validation

**Status:** Completed — locally validated.

**Validation:** Focused machinery API selection from `tests/test_api.py`: **8 passed, 201 deselected in 18.51s**. The test runner's database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Work performed:**

- Audited the InventoryToolAsset backend CHECK constraints against the registered GM delivery projection and update allowlist.
- Confirmed the complete projection includes asset tag, status, stock condition and all three current custody references. The entity permits partial updates to status, condition and custody references.
- Added complete-projection validation for uppercase/non-empty asset tags, supported status and condition domains, and the backend's status-dependent custody shape.
- Partial updates validate supplied status and condition domains. The cross-field custody rule is enforced only when all five dependent fields are supplied together; omitted state is not inferred.
- Added regression coverage for every supported status, valid and invalid custody combinations, domain failures and partial-update boundaries.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 398 passed in 0.72s.
- Full Replica Engine suite: 1,206 passed in 5.77s.
- Cumulative `git diff --check` against `fix/replica-tool-custody-event-domain-invariants`: completed with no errors reported.

**Related reference:** Draft PR #135, fix/replica-tool-asset-domain-invariants.


## 18 December 2026 — Tool custody event and investigation domain validation

**Status:** Implemented — local validation pending.

**Work performed:**

- Audited the backend CHECK constraints for InventoryToolEvent, InventoryToolCustodyHandover and InventoryToolMissingInvestigation against their registered GM delivery projections and update allowlists.
- Added the supported tool-event domain and exclusive source-reference shape validation for stock movement, custody handover and missing-investigation events.
- Added handover code/status validation, outgoing/incoming employee distinctness, and the delivered acknowledgement/cancellation timestamp relationships.
- Added missing-investigation code/status validation and the delivered resolution/finder relationships.
- Partial handover and investigation updates validate only supplied facts; omitted timestamps and references are not inferred.
- Actor IDs, cancellation reasons, report reasons, resolver identities and resolution notes are excluded from the GM payload and are not inferred or validated.
- Added regression tests and updated the Replica Engine README.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 382 passed in 0.70s.
- Full Replica Engine suite: 1,190 passed in 6.49s.
- Cumulative `git diff --check` against `fix/replica-tool-asset-domain-invariants`: completed with no errors reported.

**Related reference:** Draft PR #136, fix/replica-tool-custody-event-domain-invariants.

## 18 December 2026 — Tool custody and inventory master-data validation results

**Status:** Completed — expanded PR #136 locally validated.

**Work performed:**

- Extended the existing tool custody event validation slice to cover the delivered `InventoryItem` and `InventoryLocation` CHECK constraints.
- Inventory items now validate uppercase item codes, non-empty name/category/base unit, supported stock methods, and the required drum unit/container capacity combination for full/empty-container stock.
- Inventory locations now validate uppercase location codes, non-empty names, supported location types, no self-parent reference, and a required project reference for project-site locations.
- Updated synthetic inventory payload defaults in the reference-index tests so they satisfy the newly enforced domains.
- These checks apply only to fields delivered in the GM projections. Foreign-key existence, company scope and uniqueness remain enforced by their existing backend/reference-index responsibilities.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 397 passed in 0.66s.
- Full Replica Engine suite: 1,205 passed in 5.80s.
- Cumulative `git diff --check` against `fix/replica-tool-asset-domain-invariants`: completed with no errors reported.
- The first full-suite run exposed one outdated synthetic fixture using lowercase/unsupported inventory defaults; the fixture was corrected and the complete suite rerun successfully.

**Related reference:** Draft PR #136, `fix/replica-tool-custody-event-domain-invariants`.

## 18 December 2026 — Tool custody handover-line employee identity audit

**Status:** Implemented — local validation pending.

**Work performed:**

- Continued the backend CHECK-constraint audit for `InventoryToolCustodyHandoverLine` against the registered nested GM delivery contract.
- Identified a delivered line-level invariant distinct from the already validated handover-header rule: `from_employee_id` and `to_employee_id` must differ on every handover line.
- Added per-line payload validation and regression coverage for identical source/destination employee IDs.
- Updated the Replica Engine README. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:** Pending focused and full Replica Engine test runs.

**Related reference:** Draft PR #137, `fix/replica-tool-handover-line-employee-invariant`.

## 18 December 2026 — Tool custody handover duplicate-asset invariant

**Status:** Completed — locally validated.

**Work performed:**

- Continued the audit of the delivered `InventoryToolCustodyHandoverLine` aggregate against backend uniqueness constraints.
- Added aggregate-local validation rejecting repeated `tool_asset_id` values within a single handover, matching the backend unique constraint on `(company_id, handover_id, tool_asset_id)`.
- Added regression coverage and documented the constraint. No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_payload_validation.py`: 399 passed in 0.71s.
- Full Replica Engine suite: 1,207 passed in 5.76s.
- Cumulative `git diff --check` against `fix/replica-tool-handover-line-employee-invariant`: clean (exit 0).

**Related reference:** Draft PR #138, `fix/replica-tool-handover-duplicate-assets`.

## 18 December 2026 — Tool event partial-unique-index validation

**Status:** Completed — locally validated.

**Work performed:**

- Audited the four partial unique indexes on the append-only InventoryToolEvent ledger against the event GM projection and delivery scope.
- Confirmed the event projection includes company, asset, event type and all three optional source references. Event delivery follows visible tool assets, providing the complete event history for each delivered asset.
- Added cross-document duplicate-key validation for:
  - One registration event per company/tool asset.
  - One event per company/stock transaction line/event type.
  - One event per company/custody handover line.
  - One event per company/missing investigation/event type.
- Added regression tests for each duplicate key and company-scoped isolation. Updated the Replica Engine README.
- No backend schema, migration, API or sync-policy changes. Production sync remains disabled.

**Validation:**

- Focused `tests/test_tool_custody_cross_document_validation.py`: 12 passed in 0.08s.
- Full Replica Engine suite: 1,212 passed in 5.94s.
- Cumulative `git diff --check` against `fix/replica-tool-handover-duplicate-assets`: clean (exit 0).

**Related reference:** Draft PR #139, fix/replica-tool-event-unique-source-invariants.


## 18 December 2026 — Machinery and equipment register API foundation

**Status:** Implemented — local validation pending.

**Work performed:**

- Began development of the Machinery & Workshop module using the existing machinery data model and database tables.
- Added company-scoped API endpoints to list and create machinery categories and machinery types.
- Added company-scoped asset register endpoints with filtering by machinery type and lifecycle status.
- Added asset registration validation for canonical asset codes, required names, manufacture-year bounds and acquisition/commissioning date order.
- Added append-only lifecycle event recording. Each lifecycle change locks and updates the asset and writes its history event in the same transaction; event timestamps must be timezone-aware and later than the preceding event.
- Added dedicated `machinery.read` and `machinery.manage` permissions and audit events for register mutations.
- Added focused API tests and implementation documentation.
- No database migration was required because the machinery register tables already exist. No sync-policy changes; production sync remains disabled.

**Related reference:** Draft PR #140, `feat/machinery-equipment-register-api`.


## 18 December 2026 — Preventive machinery maintenance planning

**Status:** Completed — focused local API validation passed.

**Work performed:**

- Added preventive maintenance plans scoped to exactly one machinery type or one asset.
- Added positive interval rules for calendar days, operating hours and distance, including whole-day calendar intervals and effective-date validation.
- Added scheduled maintenance occurrences with calendar due dates and/or hour-meter or odometer triggers.
- Enforced company ownership, active asset/type/plan requirements, plan effective dates and meter compatibility with the machinery type.
- Added company-scoped plan and event listings, dedicated permission checks and audit events.
- Added focused API tests and implementation documentation.
- Reused existing maintenance tables. No database migration or sync-policy changes; production sync remains disabled.

**Validation:**

- Focused `tests/test_api.py -k machinery_maintenance -q`: **5 passed, 208 deselected in 11.06s**.
- Test runner database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #141, `feat/machinery-preventive-maintenance-planning`.


## 18 December 2026 — Machinery maintenance execution workflows

**Status:** Completed — focused local API validation passed.

**Work performed:**

- Added controlled start, defer, complete and cancel transitions for scheduled maintenance events.
- Added timezone-aware transition evidence, required deferral reasons and company-scoped performer validation.
- Completion records the performed meter value as an append-only service-report meter reading, checks it against the latest same-type reading, and records the next due date and/or meter threshold.
- Added append-only asset meter-reading creation and history retrieval, with company/type validation and non-decreasing values and timestamps.
- Added read-time due/overdue projection using calendar deadlines and latest compatible meter readings. Deferred events remain deferred until their deferral timestamp; projected status does not mutate persisted workflow state.
- Added permission checks, row locking, audit events, focused API tests and documentation.
- Corrected an undefined duplicate router registration in `app/main.py`; the execution endpoints are registered through the existing maintenance router.
- Reused existing maintenance-event and meter-reading tables. No database migration or sync-policy changes; production sync remains disabled.

**Validation:**

- Focused `tests/test_api.py -k "machinery_maintenance_execution or machinery_maintenance_completion or machinery_maintenance_due_status" -q`: **3 passed, 213 deselected in 7.20s**.
- Test runner database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #142, `feat/machinery-maintenance-execution-workflows`.

**Work performed:**

- Added controlled start, defer, complete and cancel transitions for scheduled maintenance events.
- Added timezone-aware transition evidence, required deferral reasons and company-scoped performer validation.
- Completion records the performed meter value as an append-only service-report meter reading, checks it against the latest same-type reading, and records the next due date and/or meter threshold.
- Added append-only asset meter-reading creation and history retrieval, with company/type validation and non-decreasing values and timestamps.
- Added read-time due/overdue projection using calendar deadlines and latest compatible meter readings. Deferred events remain deferred until their deferral timestamp; projected status does not mutate persisted workflow state.
- Added permission checks, row locking, audit events, focused API tests and documentation.
- Reused existing maintenance-event and meter-reading tables. No database migration or sync-policy changes; production sync remains disabled.

**Validation:** Focused local API validation passed: **3 passed, 222 deselected in 10.17 seconds**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #142, `feat/machinery-maintenance-execution-workflows`.


## 18 December 2026 — Machinery inspections, defects, breakdowns and repair work orders

**Status:** Implemented — focused local validation pending.

**Work performed:**

- Added asset inspection recording and history retrieval, including inspector, inspection type, condition, readiness outcome, findings and operational restrictions.
- Added operator/field breakdown reporting and history retrieval, capturing machine-stopped state, safety concern, symptoms, location and operational impact.
- Added persistent defect reporting and history retrieval, with category, severity, safety relevance, operation restriction, immediate action and optional employee assignment.
- Enforced operation restriction for critical safety-related defects and explicit restrictions for ready-with-restrictions inspection outcomes.
- Added repair work-order creation and listing, with links to one same-asset breakdown and multiple same-asset defects.
- Added guarded repair lifecycle transitions with employee, timezone-aware timestamp and progress notes. Each transition appends a repair progress event.
- Captured diagnosis, work performed, accumulated time, test results and readiness evidence. Return to service requires a ready or ready-with-restrictions outcome.
- Linked defects progress through repair planned, in repair and resolved. A linked breakdown is resolved when the repair is returned to service.
- Added company-scoped employee validation, permission checks, audit events, focused API tests and implementation documentation.
- Reused existing machinery inspection, breakdown, defect and repair tables. No database migration or sync-policy changes; production sync remains disabled.

**Validation:** Pending focused local API tests.

**Related reference:** Draft PR #143, `feat/machinery-inspections-defects-repair-work-orders`.


## 18 December 2026 — Machinery inspections, defects, breakdowns and repair work orders

**Status:** Completed — Focused local API validation passed.

**Work performed:**

- Added asset inspection recording and history, including condition, outcome, findings, restrictions and recommended action.
- Added breakdown reporting and history, including symptoms, safety concerns, operational impact and stopped-machine state.
- Added defect recording with severity, safety relevance, operating restrictions and optional inspection/breakdown links.
- Added repair work orders linked to same-asset breakdowns and defects, guarded lifecycle transitions, progress events, diagnosis, work performed, time spent, test results and return-to-service evidence.
- Added company-scoped employee checks, permissions, audit events, API tests and workshop workflow documentation.

**Validation:**

- Local focused API tests: 2 passed, 216 deselected in 9.02 seconds.
- Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- No database migration or sync-policy changes. Production sync remains disabled.

**Related reference:** Draft PR #143, `feat/machinery-inspections-defects-repair-work-orders`.


## 18 December 2026 — Machinery operational overview dashboard API

**Status:** Completed — focused local API validation passed.

**Work performed:**

- Added a company-scoped read endpoint combining active machinery assets, unresolved breakdowns, open defects, repair work orders and due maintenance occurrences.
- Added summary counts for active assets, recorded operational restrictions, critical safety defects, open repairs, repairs awaiting parts and maintenance due/overdue.
- Added separately limited operational lists, priority ordering, a configurable calendar due window and explicit truncation indicators.
- Documented that recorded restrictions are an operational signal, not a live telemetry availability calculation; meter-triggered scheduled work is only predictable when a due status has already been recorded.
- Reuses existing records and permissions. No migration or sync-policy changes. Production sync remains disabled.

**Validation:** Local focused API test passed: 1 passed, 218 deselected in 7.75 seconds. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR for `feat/machinery-operational-overview-dashboard`.


## 18 December 2026 — Machinery repair workforce assignments and progress history

**Status:** Implemented and locally validated.

**Work performed:**

- Added employee-attributed, date-ranged mechanic assignments to repair work orders using the existing assignment model.
- Added active/all assignment history, controlled assignment end timestamps, duplicate-active assignment protection and audit events.
- Added a paginated read endpoint for append-only repair progress history.
- Enforces company scope, active employee validation, repair lifecycle restrictions and timezone-aware assignment timestamps.
- Reuses existing tables and permissions. No migration or sync-policy changes. Production sync remains disabled.

**Validation:** Focused local API validation passed: 1 passed, 219 deselected in 7.53 seconds. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR for `feat/machinery-repair-labour-records`.


## 18 December 2026 — Machinery meter-reading operations

**Status:** Completed — focused local validation passed.

**Work performed:**

- Added company-scoped API endpoints to record and retrieve append-only hour-meter, odometer and other meter observations.
- Validates meter type against the registered machinery type and enforces the correct units for hours and kilometres.
- Rejects duplicate timestamps and readings that break chronological monotonicity, including backdated entries inconsistent with later readings.
- Captures timezone-aware observation time, source, recording user and notes; records audit events.
- Reuses the existing meter-reading table. No migration or sync-policy changes. Production sync remains disabled.

**Validation:** Focused local API test passed: 1 passed, 220 deselected in 4.98 seconds. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR for `feat/machinery-meter-reading-operations`.


## 18 December 2026 — Meter-aware machinery operational overview

**Status:** Implemented — focused local validation pending.

**Work performed:**

- Updated the machinery overview read model to evaluate open maintenance events against the latest matching hour-meter or odometer reading, without relying on a prior maintenance-events list request.
- Includes meter-triggered due and overdue work in summary counts and the prioritised maintenance list.
- Exposes the latest meter value used for each displayed maintenance projection.
- Preserves calendar due-window handling, future deferrals and in-progress maintenance.
- Uses a correlated indexed reading lookup and read-only projection. No status writes, new tables, migrations or sync-policy changes.

**Validation:** Focused local API test passed: **1 passed, 220 deselected in 7.45 seconds**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #147, `feat/machinery-meter-aware-overview`.


## 18 December 2026 — Machinery project allocation and physical location history

**Status:** Completed — focused local validation passed.

**Implementation:**
- Added API operations for assigning active machinery assets to active projects, listing current or historical assignments, and ending assignments.
- Prevented overlapping project assignments for an asset and preserved assignment actor, purpose, notes and audit history.
- Added append-only physical location events using existing `ProjectLocation` records, including arrival, transfer, departure and external-service records.
- Derived each event's previous location from the preceding event and rejected backdated location changes.
- Added timezone, company-scope, lifecycle, destination, and project-state validation.
- Reused existing machinery and project-location tables. No migration, new table, or sync-policy change.
- Added focused API coverage and API documentation.

**Validation:** Focused local API test passed: **1 passed, 221 deselected in 8.01 seconds**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #148, `feat/machinery-project-location-operations`.


## 18 December 2026 — Machinery operator assignment operations

**Status:** Implemented and locally validated.

**Work performed:**
- Added current and historical operator-assignment listing, assignment creation and assignment ending using the existing MachineryOperatorAssignment table.
- Enforced active asset, machinery type and employee checks; prevented overlapping assignments for an employee across machinery assets.
- Validated every configured required machinery-type authorisation at its exact required level, including effective dates, expiry, active status and active authorisation definition.
- Added supervised and trainee assignment rules requiring a different active supervisor with current machinery-type authorisation.
- Captured assigning user and audit events; added focused API test and documentation.
- No new tables, migrations or sync-policy changes. Production sync remains disabled.

**Validation:**
- Focused local API test: **1 passed, 222 deselected in 5.51 seconds**.
- Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Initial collection exposed missing imports for the operator-assignment models and schemas; corrected in commit `3fcfd6e`, then reran the test successfully.

**Related reference:** Draft PR #149, `feat/machinery-operator-assignment-operations`.

## 18 December 2026 — Machinery operator-aware operational overview

**Status:** Implemented and locally validated.

**Work performed:**
- Extended the existing workshop overview with a bounded list of operator assignments active at the overview generation timestamp.
- Added current operator assignment count to the summary and a per-list truncation indicator.
- Included asset identity, employee number/name, assignment type, supervisor employee ID and assignment start timestamp.
- Reused the existing operator-assignment and employee records; no new tables, migrations, or sync-policy changes.
- Extended the operator-assignment API test to verify the overview reflects a newly created current assignment, and updated the overview API documentation.

**Validation:** Focused local API test passed: **1 passed, 222 deselected in 8.34 seconds**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. Corrected the test fixture to derive its effective authorisation date from the UTC assignment timestamp.

**Related reference:** Draft PR #150, `feat/machinery-operator-aware-overview`.


### 2026-12-19 — Machinery operational status and readiness history
- Added company-scoped API operations to record append-only machinery operational status events, retrieve the effective current status and page through full status history.
- Restricted status requires a linked, current safety restriction explicitly targeting the same machine; non-restricted statuses cannot carry a restriction link.
- Added timezone-aware payload validation, tenant/asset scoping, audit events and API coverage for current status, history and invalid restriction payloads.
- Reused existing machinery status-event and safety restriction tables. No migration or sync-policy changes.


## 2026-12-19 — Machinery readiness-aware operational overview

**Status:** Implemented; focused local validation pending.

**Work performed:**
- Extended the workshop overview to project each active asset's latest effective operational status event as at the overview generation time.
- Added current status counts and a priority-ordered readiness list, including the linked safety restriction reference, effective timestamp and recorded reason.
- Preserved the distinction between recorded status events and inferred availability; assets without a status event remain unclassified rather than being assumed available.
- Added bounded list handling and a truncation indicator. Reused the existing append-only status event and asset records; no migration or sync-policy changes.

**Validation:** `tests/test_api.py -k "machinery_operational_overview_summarises_workshop_backlog or machinery_operational_status_history_and_current_status"`: 2 passed, 222 deselected in 8.71s.

**Related reference:** Draft PR for `feat/machinery-readiness-aware-overview`.


## 2026-12-19 — Machinery maintenance plan retirement

**Status:** Implemented; focused local validation pending.

**Work performed:**
- Added a company-scoped retirement operation for preventive maintenance plans.
- Retirement records an effective end date and mandatory reason, deactivates the plan without deleting it, and preserves all existing maintenance events and history.
- Added row locking, company permission checks, date-boundary validation and an audit event.
- Added API regression coverage for active-list exclusion, historical visibility and duplicate retirement.
- Reused the existing maintenance-plan table. No migration, new table or sync-policy change.

**Validation:** Focused local API test passed: **1 passed, 224 deselected in 8.28 seconds**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #152, `feat/machinery-maintenance-plan-retirement`.

## 2026-12-19 — Preventive maintenance plans remain inactive by default

**Status:** Completed — focused local API validation passed.

**Work performed:**
- Aligned maintenance-plan creation with confirmed DEC-050: new preventive maintenance schedules are retained as inactive designs until activation is explicitly approved in a future workflow.
- Inactive plans are excluded from the default active-plan listing and remain visible through historical/inactive listing.
- Prevented inactive plans from being used to generate scheduled maintenance events.
- Kept the existing manual maintenance-event workflow available for actual operational records.
- Updated retirement handling so an inactive, not-yet-retired plan can still be formally retired; a plan with an effective end date cannot be retired twice.
- No migrations, new tables or sync-policy changes.

**Validation:**
- Focused `tests/test_api.py -k "machinery_maintenance_plan_creation_and_scope or machinery_maintenance_plan_retirement_preserves_history or machinery_maintenance_event_scheduling_and_meter_type"`: **3 passed, 222 deselected in 10.17s**.
- Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #153, `fix/machinery-maintenance-plans-inactive-by-default`.


## 2026-12-19 — Attributable machinery repair labour records

**Status:** Implemented; focused local API validation passed.

**Work performed:**
- Added append-only, company-scoped mechanic labour entries linked to repair work packages, recording mechanic, authenticated recorder, work timestamp, minutes and work description.
- Added permission-checked API operations to record and list entries, with mechanic filtering and bounded pagination.
- Enforced repair lifecycle and work-time boundaries, plus a date-ranged mechanic assignment covering the recorded work.
- Added audit evidence and company-safe database relationships.
- Kept payroll, wage calculations, overtime, contractor costing and inventory/parts integration outside this operational capture feature. Existing aggregate repair time is not modified, avoiding double counting.
- Added migration `c2f7a9e31b64`.

**Validation:** Focused local API test: **1 passed, 225 deselected in 7.10s**. Test database migration applied successfully; database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR for `feat/machinery-repair-labour-time-recording`.


## 2026-12-19 — Repair return-to-service operational status synchronization

**Status:** Implemented; focused local API validation passed.

**Work performed:**
- Connected repair return-to-service to the machine's append-only operational-status history.
- A completed repair with technical readiness `ready` now records the machine as `available`; `ready_with_restrictions` records it as `restricted`.
- Restricted return requires a same-company, active/review-pending safety restriction whose target is the repaired machine and whose effective dates cover the return timestamp.
- Validates the return timestamp against repair completion, locks the restriction during validation, and rejects invalid or mismatched restriction references.
- Emits the machinery operational-status audit event with the repair and restriction references.
- Reuses existing status and safety-restriction records. No additional migration, new table or sync-policy change.

**Validation:** Focused local API test `tests/test_api.py -k machinery_inspection_defect_and_repair_return_to_service -q`: **1 passed, 225 deselected in 7.40s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related reference:** Draft PR #154, `feat/machinery-repair-labour-time-recording`.


## 2026-12-19 — Multi-repair defect close-out protection

**Status:** Implemented; focused local API validation passed.

- Corrected repair return-to-service so a defect linked to multiple repair work orders is not resolved by the first completed repair.
- Defect remains `in_repair` when another linked repair is in progress/testing, or `repair_planned` when other linked repairs remain planned/assessed/awaiting action.
- Resolution evidence is written only when no other non-terminal linked repair remains. Terminal `returned_to_service`, `cancelled` and `superseded` repairs are excluded.
- Added coverage for two separate repair work orders linked to one defect, verifying that the first close-out leaves the defect unresolved and the final close-out resolves it.
- Reuses existing repair-defect relationships and records; no migration, inventory/payroll integration or sync-policy change.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q`: **1 passed, 226 deselected in 7.90s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related:** Draft PR #155, defect lifecycle foundation; this change is stacked on that branch.


## 2026-12-19 — Defect reassessment after repair cancellation

**Status:** Implemented; broader machinery API suite passed locally.

- Corrected repair cancellation so it does not leave a defect incorrectly marked as repair-planned or in-repair after all linked repair work orders have become terminal.
- If another linked repair remains in progress/testing, the defect stays `in_repair`; if other non-terminal repairs remain without active work, it stays `repair_planned`.
- When the cancelled repair is the final outstanding repair, the defect returns to `assessed` and resolution timestamp/notes are cleared. Cancellation is not treated as proof of rectification.
- Added regression coverage for cancellation of the only linked repair.
- Fixed an existing machinery meter-reading test payload to include its required `unit` field.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery -q`: **26 passed, 201 deselected in 34.01s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

**Related:** Draft PR #155 (defect lifecycle foundation) and PR #156 (multi-repair close-out protection); this change is stacked on the multi-repair branch.


## 2026-12-19 — Multi-repair breakdown close-out protection

**Status:** Implemented; focused local API validation passed.

- Corrected repair return-to-service and cancellation so a breakdown linked to multiple repair work orders remains open until every linked repair is terminal.
- While another non-terminal repair remains, the breakdown stays `repair_created` and resolution evidence is cleared.
- If the final linked repair is cancelled, the breakdown returns to `assessed`; cancellation is not treated as rectification.
- If the final linked repair returns to service, the breakdown is resolved with return-to-service evidence.
- Added regression coverage for two repairs linked to one breakdown, verifying both partial close-out and final cancellation behavior.
- Reuses existing relationships and status constraints; no migration or sync-policy change.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_breakdown_remains_open_until_all_linked_repairs_are_terminal -q`: **1 passed, 227 deselected in 7.93s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Structured machinery inspection checklist evidence

**Status:** Implemented; focused local API validation pending.

- Added structured checklist results to machinery inspections: stable item code, item label snapshot, pass/fail/not-applicable/not-checked result and optional notes.
- Enforced a maximum of 100 items, case-insensitive unique item codes and consistency between failed checklist items and the overall inspection outcome.
- Returned checklist details through the inspection read schema and included checklist/failure counts in the inspection audit event.
- Existing inspections receive an empty checklist by migration. No template-management assumptions or category-specific checklist defaults were introduced.
- Added migration `d4a7b91e2c63` and a focused API regression test covering successful capture, failed-item outcome validation and duplicate item codes.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_inspection_records_structured_checklist_evidence -q`: **1 passed, 228 deselected in 7.18s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`; migration `d4a7b91e2c63` applied successfully.


## 2026-12-19 — Explicit machinery maintenance plan activation

**Status:** Implemented; focused local API validation pending.

- Added a management-controlled activation endpoint for maintenance plans, with a mandatory reason and audit event.
- Plans remain inactive when created. Activation is explicit and permitted only while the plan's machinery type or asset target remains active.
- Retired plans cannot be reactivated; a replacement plan must be created instead.
- Activation does not bypass the plan's effective dates when scheduling maintenance occurrences.
- Added regression coverage for activation, duplicate activation, scheduling against an activated plan, retirement and rejected reactivation.
- No schema migration or sync-policy change.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_plan_requires_explicit_activation -q`: **1 passed, 229 deselected in 7.54s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433.


## 2026-12-19 — Versioned machinery inspection checklist templates

**Status:** Implemented; focused local API validation pending.

- Added company-managed checklist templates scoped to one machinery category or type and one inspection type.
- Template codes identify a versioned series. Creating a new version deactivates the prior active version and preserves its historical definition.
- Prevented template-code reuse across different scopes or inspection types.
- Inspections can apply an active, applicable template. Template items are snapshotted into the inspection as `not_checked` results, with template ID/version retained.
- Historical inspection snapshots are independent of future template versions.
- Added company-scoped list/create APIs, audit events, database constraints and regression coverage.
- Added migration `7b2e9d4a61c8`; no sync-policy change.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_inspection_checklist_templates_are_versioned_and_snapshotted -q`: **1 passed, 230 deselected in 7.27s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`; migration `7b2e9d4a61c8` applied successfully.


## Machinery external service and dealership records

- Added append-only, company-scoped external service records for dealer, manufacturer, workshop and mobile-mechanic work.
- Captures provider contacts, service/job and invoice references, service dates, meter evidence, work performed, findings, recommendations, follow-up dates and recorded costs with ISO currency codes.
- Added asset-level external service history and a unified timeline combining completed internal maintenance with external provider records.
- Added audit events and company/asset/creator database constraints. Payments and accounting integration remain out of scope.


## 2026-12-19 — Machinery fuel issue attribution

**Status:** Implemented; focused local API validation passed.

- Added a company-scoped machinery fuel attribution record linked to an exact posted inventory stock transaction line and its stock issue.
- Fuel quantity, item, issue timestamp, source location, camp/site and project are derived from the authoritative inventory issue records; the operator must match the employee receiving the issue.
- Restricted eligible stock lines to inventory items categorised as `Fuel` and measured in litres.
- Captures optional hour-meter/odometer readings and distinguishes metered from manual issue recording.
- Added append-only attribution, unique stock-line linkage, company-scoped foreign keys, audit events and asset-level history endpoints.
- No duplicate stock transaction or stock balance is created. Future pump integration is not required for this workflow.

**Implementation:** `MachineryFuelIssue`; migration `4d8b6a2c91ef`; `app/api/machinery_workshop.py`; `app/schemas/machinery_workshop.py`; machinery data model section 17.5.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q`: **1 passed, 232 deselected in 7.84s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`; migration `4d8b6a2c91ef` had been applied successfully.


## 2026-12-19 — Machinery repair parts issue attribution

**Status:** Implemented; focused local API validation passed.

- Added a company-scoped repair parts attribution record linked to an exact posted inventory stock transaction line and its stock issue.
- Repair and machinery identity are enforced together by a company-scoped composite foreign key.
- Item, quantity, unit, source location, issue timestamp, receiving employee, issuing user and project context are derived from the authoritative inventory issue records.
- Fuel-category items are excluded and must use the separate machinery fuel attribution workflow.
- Added append-only attribution, unique stock-line linkage, company-scoped foreign keys, audit events and repair-level history endpoints.
- No duplicate inventory movement, valuation or stock balance is created. Returns and unused parts continue through the existing inventory return workflow.

**Implementation:** `MachineryRepairPartIssue`; migration `8a6d3c2e9f41`; `app/api/machinery_workshop.py`; `app/schemas/machinery_workshop.py`; machinery data model section 17.7.

**Validation:** Migration `8a6d3c2e9f41` applied successfully. Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_parts_issue_attribution_uses_posted_inventory_line -q`: **1 passed, 233 deselected in 11.91s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery fuel issue summary reporting

**Status:** Implemented; focused local API validation passed.

- Added an asset-level, date-filterable summary of posted machinery fuel issues.
- Reports issue count, total litres issued, and metered versus manually recorded issue counts.
- Explicitly labels the quantity as fuel issued, not fuel consumed; no unsupported consumption or operator-efficiency inference is made.
- Reuses the authoritative machinery fuel issue attribution and inventory ledger records; no additional stock movements or stored totals are introduced.

**Implementation:** `GET /companies/{company_id}/machinery/assets/{asset_id}/fuel-issues/summary`; `MachineryFuelIssueSummaryRead`; machinery data model section 17.5.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q`: **1 passed, 233 deselected in 8.49s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery meter reading correction and voiding

**Status:** Completed — focused local API validation passed.

- Added append-only correction/void records for immutable machinery meter observations.
- A correction requires a reason and records the authenticated user. The original reading is preserved.
- Effective meter history is checked for non-decreasing values and unique timestamps before a correction is accepted.
- Added a separate correction-history endpoint and regression tests for valid correction, monotonicity rejection, duplicate correction and voiding.
- Updated API test teardown to remove dependent correction records before their original meter readings, preserving the production foreign-key restriction.
- No telematics integration or automatic meter inference is introduced.

**Implementation:** `MachineryMeterReadingCorrection`; migration `9c3e7a1b5d20`; `app/api/machinery.py`; `app/schemas/machinery.py`.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_meter_reading -q`: **3 passed, 233 deselected in 9.60s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`; migration `9c3e7a1b5d20` applied successfully.


## 2026-12-19 — Effective machinery meter reading history

**Status:** Completed — focused local API validation passed.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_meter_reading -q`: **3 passed, 233 deselected in 9.80s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

- Added a separate effective-history endpoint that combines immutable original meter observations with their append-only correction/void records.
- Returns original and effective values, correction state, reason, correction reference and authenticated correcting user.
- Voided observations remain visible for audit traceability but have no effective value; corrected observations expose the corrected value without rewriting the original.
- Added meter-type filtering and bounded pagination, retaining company/asset scoping.
- Extended API tests to verify both corrected and voided projections.
- No migration or sync-policy change.


## 2026-12-19 — Machinery meter usage interval reporting

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report deriving usage deltas between consecutive effective meter observations.
- Approved corrections are applied and voided observations are excluded without deleting or rewriting their source records.
- Reports both reading references and timestamps, start/end values, usage delta, unit and elapsed seconds.
- Supports meter-type filtering, inclusive date bounds and bounded pagination. The prior valid observation is retained as the interval start when it predates the selected date range.
- Explicitly limits the result to measured meter-register change; it does not infer fuel consumption, productive hours, operator performance or availability.
- Reuses existing readings and append-only correction records. No migration or sync-policy change.

**Validation:** Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_meter_usage_intervals -q`: **1 passed, 236 deselected in 7.75s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery fuel issue operator summary reporting

**Status:** Completed — focused local API validation passed.

- Added an asset-level report grouping recorded machinery fuel issues by the receiving operator.
- Reports issue counts and litres issued per operator, metered/manual issue counts, and overall totals.
- Supports inclusive date bounds and bounded pagination over operator groups.
- Retains the explicit distinction between fuel issued and fuel consumed; no operator-efficiency or consumption inference is made.
- Reuses the existing fuel attribution and inventory issue ledger. No new table, migration or sync-policy change.

- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q`: **1 passed, 236 deselected in 8.50s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery fuel issue project summary reporting

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report grouping recorded machinery fuel issues by the project attached to the source inventory stock request.
- Reports issue counts and litres issued per project, metered/manual issue counts and overall totals.
- Keeps unassigned project issues visible as a separate null-project group; project totals count only identified projects.
- Supports inclusive date bounds and bounded pagination over project groups.
- Reuses company-scoped project identity and existing inventory/fuel records. No migration, duplicate ledger movement, cost valuation or fuel-consumption inference.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_labour_entries_are_attributable_and_time_bounded -q` — **1 passed, 239 deselected in 6.49s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery fuel issue project summary reporting

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report grouping recorded fuel issues by their inventory-derived project allocation.
- Reports issue counts, litres issued and metered/manual issue counts by project, alongside overall totals.
- Keeps fuel issues without a project allocation visible in an explicit unassigned group and separately totals them.
- Supports inclusive date bounds and bounded pagination over project groups.
- Explicitly reports fuel issued, not fuel consumed; no project cost allocation or productivity inference.
- Reuses existing machinery fuel issue and project records. No new table, migration, inventory movement or sync-policy change.


## 2026-12-19 — Machinery fuel issue meter-interval reporting

**Status:** Implemented; focused local API validation pending.

- Added an asset-level report comparing fuel issued between consecutive metered fuel issue observations for the same meter type.
- Includes all fuel issue quantities in the interval, including manual issue records between metered observations.
- Reports meter start/end values, meter delta, litres issued and litres issued per meter unit, rounded to three decimal places.
- Non-increasing meter intervals remain visible with an explicit status and no calculated rate.
- Supports meter-type filtering, inclusive date bounds based on the ending observation, and bounded pagination.
- Explicitly distinguishes fuel issued per recorded meter movement from measured fuel consumption. No consumption, productivity or operator-efficiency inference is made.
- Reuses existing machinery fuel issue and inventory records. No new table, migration, inventory movement or sync-policy change.

**Implementation:** GET /companies/{company_id}/machinery/assets/{asset_id}/fuel-issues/meter-intervals; MachineryFuelIssueMeterIntervalRead; app/api/machinery_workshop.py; app/schemas/machinery_workshop.py.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q`: **1 passed, 236 deselected in 7.98s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. Local guarded testing only.


### Machinery Maintenance Plan Event Generation
- Branch: `feat/machinery-maintenance-plan-event-generation`
- Base: `feat/machinery-fuel-issue-meter-interval-reporting`
- Added an explicit, permission-controlled operation to generate scheduled maintenance events from active plans, for individual assets or all active assets of a machinery type.
- Calendar intervals derive from the plan effective start date or the latest completed event; meter intervals derive from the latest effective meter reading or the previous completion's next-due threshold. Corrected readings are honoured and voided readings excluded.
- Generation skips assets without a reliable meter baseline, incompatible meter types, expired plan intervals, or an existing open event for the same plan and asset. Created events retain plan attribution and emit audit records.
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_plan_generation -q` — **2 passed, 237 deselected in 8.98s**.
- Draft PR: [#172](https://github.com/SPETD-Ltd/camp-operations-manager/pull/172), stacked on `feat/machinery-fuel-issue-meter-interval-reporting`.


### Effective-Meter Maintenance Due-Status Projection
- Branch: `feat/machinery-maintenance-effective-meter-due-status`
- Base: `feat/machinery-maintenance-plan-event-generation`
- Updated maintenance due-status projection to evaluate the latest effective meter observation, applying approved corrections and skipping voided readings in favour of the latest earlier valid observation.
- Calendar due evaluation remains independent; original meter observations and maintenance event records are not rewritten.
- Added focused regression coverage for a corrected latest reading followed by a voided later reading.
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_due_status_projects_calendar_and_meter_readings -q` — **1 passed, 238 deselected in 7.75s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#173](https://github.com/SPETD-Ltd/camp-operations-manager/pull/173), stacked on `feat/machinery-maintenance-plan-event-generation`; open, draft and unmerged.


## 2026-12-19 — Machinery maintenance labour records

**Status:** Implemented and locally validated; focused API test passed.

- Added append-only employee labour entries directly against machinery maintenance events, separate from repair work orders.
- Each entry records the employee, recording user, timezone-aware work timestamp, duration and work description.
- Enforced company-scoped employee/event relationships, a 1–1,440 minute duration, nonblank work descriptions, and timestamps within the maintenance execution window.
- Added event-level labour history with optional employee filtering and bounded pagination, plus audit events.
- No payroll cost calculation, repair work order creation or maintenance status changes are introduced.

**Implementation:** `MachineryMaintenanceLabourEntry`; migration `6d3f8a2c1b90`; maintenance execution API and schemas.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_labour_entries_are_attributable_and_time_bounded -q` — **1 passed, 239 deselected in 6.49s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.



## 2026-12-19 — Machinery maintenance parts issue linkage

**Status:** Implemented; focused local API validation pending.

- Added event-level parts attribution linked to exact posted inventory stock issue lines.
- Preserves item, source location, project, receiving employee, issuing user, issue timestamp, quantity and unit from the authoritative inventory records.
- Rejects draft/unposted movements, fuel issues, unit mismatches, invalid source locations, cancelled maintenance events and issue lines already attributed to another machinery record.
- Adds bounded event-level parts history and audit events.
- The quantity is explicitly reported as issued quantity, not consumption. Inventory issue and return transactions remain the sole stock ledger; no duplicate stock movement or consumption inference is created.
- Migration: `c84f1a7d9e20`; base: `feat/machinery-maintenance-labour-records`.

**Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance -q` — **14 passed, 227 deselected in 21.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. The feature migration `c84f1a7d9e20` was applied successfully to the test database before validation. The focused attribution test also passed: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 240 deselected in 6.52s**.


## 2026-12-19 — Machinery maintenance execution summary

**Status:** Implemented; focused local API validation pending.

- Added a read-only maintenance-event execution summary combining recorded labour and linked inventory parts issues.
- Labour is grouped by employee with entry counts and recorded minutes.
- Parts are grouped by inventory item and unit with issue counts and quantities issued. Different units are never added together.
- The response identifies parts quantities as issued, not installed or consumed.
- Requires both machinery-read and inventory-issue-read permissions; company-scoped joins retain tenant boundaries.
- No cost valuation, payroll calculation, stock movement, maintenance status change, migration or sync-policy change.
- Regression coverage extends the posted inventory issue attribution test to verify the combined labour/parts roll-up.
- Implementation: `GET /companies/{company_id}/machinery/maintenance-events/{event_id}/execution-summary`; `MaintenanceExecutionSummaryRead`; `app/api/machinery_maintenance_parts.py`; `app/schemas/machinery_maintenance_parts.py`.
- Branch: `feat/machinery-maintenance-execution-summary`; base: `feat/machinery-maintenance-parts-issue-linkage`.


## 2026-12-19 — Machinery maintenance execution summary

**Status:** Implemented and locally validated.

- Added a read-only maintenance-event execution summary combining recorded labour and linked inventory parts issues.
- Labour is grouped by employee with entry counts and recorded minutes.
- Parts are grouped by inventory item and unit with issue counts and quantities issued. Different units are never added together.
- The response identifies parts quantities as issued, not installed or consumed.
- Requires both machinery-read and inventory-issue-read permissions; company-scoped joins retain tenant boundaries.
- No cost valuation, payroll calculation, stock movement, maintenance status change, migration or sync-policy change.
- Regression coverage extends the posted inventory issue attribution test to verify the combined labour/parts roll-up.
- Implementation: `GET /companies/{company_id}/machinery/maintenance-events/{event_id}/execution-summary`; `MaintenanceExecutionSummaryRead`; `app/api/machinery_maintenance_parts.py`; `app/schemas/machinery_maintenance_parts.py`.
- Branch: `feat/machinery-maintenance-execution-summary`; base: `feat/machinery-maintenance-parts-issue-linkage`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 240 deselected in 5.92s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery maintenance completion findings

**Status:** Implemented and locally validated.

- Added structured observation, recommendation and follow-up records against completed maintenance events.
- Records are append-only, company-scoped and attributed to the recording user; event history is returned chronologically with bounded pagination.
- Database constraints enforce allowed finding types and nonblank titles/descriptions. Company-scoped foreign keys protect event and recorder ownership.
- Each addition emits an audit event. Findings remain distinct from formal defects and do not create work orders, change asset readiness, reopen maintenance or affect stock/labour records.
- Regression coverage exercises creation, history, blank/type validation and rejection against an unfinished event.
- **Validation:** `alembic upgrade heads` successfully applied migration `a91d6f4c2e80`. `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_completion_findings_are_append_only_and_scoped -q` — **1 passed, 241 deselected in 8.17s**. The regression test verifies database-level UPDATE and DELETE rejection by the append-only trigger. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Implementation: `MachineryMaintenanceFinding`; `POST/GET /companies/{company_id}/machinery/maintenance-events/{event_id}/findings`; migration `a91d6f4c2e80`.
- Branch: `feat/machinery-maintenance-completion-findings`; base: `feat/machinery-maintenance-execution-summary`.

## 2026-12-19 — Machinery maintenance completion verification

**Status:** Implemented and locally validated.

- Added independent supervisor decisions for completed maintenance: `accepted` or `rework_required`; rework decisions require a reason.
- Each decision records the authenticated company member and timestamp. Decisions are append-only and returned in chronological history, allowing later re-verification without overwriting prior sign-off.
- Company-scoped composite foreign keys protect both maintenance-event and verifier ownership. Database constraints enforce valid outcomes and the mandatory rework note.
- Write access requires `machinery.manage`; history access requires `machinery.read`. Each new decision emits a maintenance audit event.
- Verification does not reopen or mutate completed maintenance, alter machinery readiness, clear safety restrictions, create repair work orders, or affect inventory/labour records.
- Regression coverage checks acceptance, rework-note validation, chronological history, rejection of unfinished events, and database-level UPDATE/DELETE rejection.
- Migration: `b62e4a1c9d70`; base: `feat/machinery-maintenance-completion-findings`.
- **Validation:** `alembic upgrade heads` applied migration `b62e4a1c9d70`; `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_completion_verifications_are_append_only_and_scoped -q` — **1 passed, 242 deselected in 7.86s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Implementation: `MachineryMaintenanceVerification`; `POST/GET /companies/{company_id}/machinery/maintenance-events/{event_id}/verifications`.


## 2026-12-19 — Machinery inspection checklist completion rules

**Status:** Implemented and locally validated.

- Template-backed inspections now require a submitted result for every item in the active, applicable checklist template. The API rejects empty, incomplete, unknown, and altered-label submissions; duplicate item codes are rejected by request validation.
- Submitted template results are stored in template order with the original item code and label. `not_checked` is not accepted as a completed response; `pass`, `fail`, and `not_applicable` remain available.
- Failed checklist items require explanatory notes. Existing validation continues to prevent a failed item from being recorded alongside a ready or ready-with-restrictions inspection outcome.
- Manual checklist submissions remain available when no template is selected. No migration was required.
- Regression coverage verifies successful completed template submission and rejects missing items, extra items, label tampering, unchecked items, and failed items without notes.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_inspection_checklist_templates_are_versioned_and_snapshotted or machinery_inspection_records_structured_checklist_evidence' -q` — **2 passed, 241 deselected in 12.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Branch: `feat/machinery-inspection-checklist-completion-rules`; base: `feat/machinery-maintenance-completion-verification`.


## 2026-12-19 — Machinery inspection defect item linkage

**Status:** Implemented and locally validated.

- Machinery defects can now reference the specific failed checklist item from their source inspection. The API confirms the inspection belongs to the same company and asset, confirms the item was recorded, and only accepts an item whose result is `fail`.
- Checklist item matching is case-insensitive; the stored reference uses the canonical item code from the inspection snapshot. A checklist item reference without an inspection is rejected.
- General inspection-linked defects remain supported without an item-level reference. Existing defects and manual inspections remain compatible.
- The database adds a nullable, bounded `checklist_item_code` field and constraints requiring an inspection link and a nonblank code when present.
- Regression coverage verifies rejection of missing inspection, unknown checklist item and non-failed item; successful canonical linkage; and compatibility for general inspection defects.
- Migration: `e4b7c2d9a610`, merging the maintenance verification and inspection checklist migration heads.
- Branch: `feat/machinery-inspection-defect-item-linkage`; base: `feat/machinery-inspection-checklist-completion-rules`.
- **Validation:** `alembic upgrade heads` applied migration `e4b7c2d9a610` successfully. `./scripts/run_tests.sh tests/test_api.py -k machinery_defects_link_only_to_failed_items_on_their_inspection -q` — **1 passed, 243 deselected in 9.80s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery defect lifecycle history

**Status:** Implemented and locally validated.

- Added a company-scoped `machinery_defect_lifecycle_events` table recording previous/new status, event time, responsible employee, creating user and mandatory notes.
- Database trigger rejects UPDATE and DELETE, preserving lifecycle evidence as append-only history.
- Explicit defect transitions append lifecycle events in the same transaction as the defect update.
- Repair transitions that change linked defect status also append corresponding lifecycle events, including repair-driven resolution and cancellation reconciliation.
- Added a company-scoped, paginated read endpoint at `GET /companies/{company_id}/machinery/defects/{defect_id}/lifecycle-events`.
- Regression coverage checks ordered transition history and direct database rejection of UPDATE/DELETE. Test teardown explicitly removes the immutable history rows before deleting their parent defects.
- Migration: `f3c8a1d6b920`, based on `e4b7c2d9a610`.
- Branch: `feat/machinery-defect-lifecycle-history`; base: `feat/machinery-inspection-defect-item-linkage`.
- **Validation:** `alembic upgrade heads` applied migration `f3c8a1d6b920`; `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 243 deselected in 8.79s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery defect assignment history

**Status:** Implemented and locally validated.

- Added append-only, company-scoped assignment events preserving the previous and new responsible employees, recording employee, authenticated user, effective timestamp and mandatory notes.
- Initial assignments supplied when a defect is reported are captured in history. A dedicated assignment endpoint supports reassignment and unassignment while updating the current defect assignee.
- Added paginated assignment history and audit events. Same-company active employee validation, no-op rejection and chronological timestamp enforcement prevent backdated or out-of-order history.
- Database foreign keys protect defect, both assignees, recorder and authenticated company membership. A database trigger rejects UPDATE and DELETE.
- Regression coverage checks initial assignment, reassignment, unassignment, invalid/no-op/backdated changes, attribution and database-level immutability.
- Migration: `8d2f6a1c4b90`; base: `f3c8a1d6b920`.
- Branch: `feat/machinery-defect-assignment-history`; base: `feat/machinery-defect-lifecycle-history`.
- **Validation:** `alembic upgrade heads` completed successfully; `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_assignments_are_attributed_and_append_only -q` — **1 passed, 244 deselected in 5.17s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.



## 2026-12-19 — Machinery breakdown lifecycle history

**Status:** Implemented and locally validated.

- Added append-only, company-scoped `machinery_breakdown_lifecycle_events` with previous/new status, effective timestamp, authenticated user, optional employee attribution and explanatory notes.
- Initial breakdown reports create the first lifecycle event. Creating a linked repair records the transition to `repair_created`; repair return-to-service records resolution; cancellation returns an otherwise unserviced breakdown to assessment rather than falsely resolving it.
- Added a paginated chronological read endpoint. Repair-driven transitions are checked against the latest recorded breakdown event to reject out-of-order history.
- Database foreign keys enforce company ownership and a trigger rejects UPDATE and DELETE.
- Regression coverage verifies initial reporting, repair creation, repair-driven resolution, attribution and database-level immutability. Test teardown explicitly removes immutable events before parent breakdowns.
- Migration: `4c9e7a1d6b30`; base: `8d2f6a1c4b90`.
- Branch: `feat/machinery-breakdown-lifecycle-history`; base: `feat/machinery-defect-assignment-history`.
- **Validation:** `alembic upgrade heads` applied migration `4c9e7a1d6b30`; `./scripts/run_tests.sh tests/test_api.py -k machinery_breakdown_lifecycle_history_tracks_repair_resolution_and_is_append_only -q` — **1 passed, 245 deselected in 9.30s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-19 — Machinery breakdown-to-repair many-to-many linkage

**Status:** Implemented; focused local validation pending.

- Added the company-scoped `machinery_breakdown_repairs` association table. Composite foreign keys require each breakdown and repair to belong to the same company and machinery asset; a unique pair constraint prevents duplicate links. Migration backfills existing singular `machinery_repairs.breakdown_id` references.
- Repair creation now accepts multiple `breakdown_ids` while retaining the existing singular field for compatibility. Multiple repair attempts can remain linked to one breakdown, and one repair can address several breakdown reports.
- Added company-scoped read endpoints in both directions: `GET /repairs/{repair_id}/breakdowns` and `GET /breakdowns/{breakdown_id}/repairs`.
- Repair close-out reconciles every linked breakdown against all remaining active repair attempts. A single completed attempt cannot falsely resolve a breakdown while another attempt remains active; cancellation without another active attempt returns the breakdown to assessment, not resolved. Lifecycle transitions remain append-only and chronology-checked.
- Added API regression coverage for multi-breakdown association, duplicate input de-duplication, both read directions, and lifecycle resolution for each linked breakdown.
- Migration: `7e2c9a4b1d60`, based on `4c9e7a1d6b30`.
- Branch: `feat/machinery-breakdown-repair-linkage`; base: `feat/machinery-breakdown-lifecycle-history`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_links_multiple_breakdowns_and_preserves_each_history -q` — **1 passed, 246 deselected in 8.41s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#184 — Add many-to-many machinery breakdown repair linkage](https://github.com/SPETD-Ltd/camp-operations-manager/pull/184), targeting `feat/machinery-breakdown-lifecycle-history`; open, draft and unmerged.


## 2026-12-20 — Machinery repair completion test-evidence requirement

**Status:** Implemented and locally validated.

- Repair transitions to `completed` now require nonblank recorded test results in addition to the existing readiness outcome requirement. This prevents a repair from being marked complete without documenting the testing performed.
- Added API regression coverage proving completion without test results is rejected with HTTP 422 and completion with recorded results succeeds.
- No database migration or schema change was required.
- Branch: `feat/machinery-repair-clearance-safety-controls`; base: `feat/machinery-breakdown-repair-linkage`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.46s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.



## 2026-12-20 — Machinery repair execution summary

**Status:** Implemented and locally validated.

- Added a read-only repair execution summary combining recorded mechanic labour and linked posted inventory parts issues.
- Labour is grouped by employee with entry counts and recorded minutes. Parts are grouped by inventory item and unit with issue counts and quantities issued; different units are never combined.
- The response explicitly identifies parts quantities as issued, not installed or consumed, and includes repair status and lifecycle timestamps.
- Access requires both machinery-read and inventory-issue-read permissions. Company-scoped joins preserve tenant boundaries.
- Added regression assertions to the existing repair labour and posted-parts attribution tests, covering both sides of the summary.
- No migration, cost valuation, payroll calculation, stock movement or repair status mutation.
- Implementation: `GET /companies/{company_id}/machinery/repairs/{repair_id}/execution-summary`; `MachineryRepairExecutionSummaryRead`.
- Branch: `feat/machinery-repair-execution-summary`; base: `feat/machinery-repair-clearance-safety-controls`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_repair_labour_entries_are_attributable_and_assignment_scoped or machinery_repair_parts_issue_attribution_uses_posted_inventory_line' -q` — **2 passed, 246 deselected in 15.43s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Independent machinery repair completion verification

**Status:** Implemented; focused local API validation pending.

- Added an attributable completion-verification endpoint for completed machinery repairs.
- Verification must be recorded by an active company employee other than the employee who recorded the completion transition.
- Records an outcome of `approved` or `rework_required`, verifier identity, verification timestamp and explanatory notes as a repair progress event.
- Enforces company scope, completion state and chronological ordering against completion and previous verification events.
- Uses the existing repair progress-event model; no database migration required.
- Added API regression coverage for same-mechanic rejection and successful independent approval.
- Implementation: `POST /companies/{company_id}/machinery/repairs/{repair_id}/completion-verifications`.
- Branch: `feat/machinery-repair-completion-verification`; base: `feat/machinery-repair-execution-summary`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_cancellation_records_terminal_closeout_evidence -q` — **1 passed, 248 deselected in 12.29s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#194 — Prevent overlapping mechanic assignments](https://github.com/SPETD-Ltd/camp-operations-manager/pull/194), targeting `feat/machinery-repair-assignment-closeout`; open, draft and unmerged.

## 2026-12-20 — Independent machinery repair completion verification

**Status:** Implemented and locally validated.

- Added an attributable completion-verification endpoint for completed machinery repairs.
- Verification must be recorded by an active company employee other than the employee who recorded the completion transition.
- Records an outcome of `approved` or `rework_required`, verifier identity, verification timestamp and explanatory notes as a repair progress event.
- Enforces company scope, completion state and chronological ordering against completion and previous verification events.
- Uses the existing repair progress-event model; no database migration required.
- Added API regression coverage for same-mechanic rejection and successful independent approval.
- Implementation: `POST /companies/{company_id}/machinery/repairs/{repair_id}/completion-verifications`.
- Branch: `feat/machinery-repair-completion-verification`; base: `feat/machinery-repair-execution-summary`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.47s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#187 — Add independent machinery repair completion verification](https://github.com/SPETD-Ltd/camp-operations-manager/pull/187), targeting `feat/machinery-repair-execution-summary`; open, draft and unmerged.

## 2026-12-20 — Machinery repair return-to-service verification gate

**Status:** Implemented; focused local validation pending.

- Repair transition to `returned_to_service` now requires a recorded independent completion verification.
- The latest verification must have outcome `approved`; a latest `rework_required` decision blocks release even if an earlier verification was approved.
- Return-to-service timestamp cannot precede the latest approval. Existing readiness-outcome and formal safety-restriction checks remain in force.
- Added regression coverage for missing verification, rework-required blocking, subsequent approval and successful release.
- No database migration required; uses the existing append-only repair progress-event stream.
- Branch: `feat/machinery-repair-return-to-service-verification`; base: `feat/machinery-repair-completion-verification`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_cancellation_records_terminal_closeout_evidence -q` — **1 passed, 248 deselected in 12.29s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Machinery repair return-to-service verification gate

**Status:** Implemented and locally validated.

- Repair transition to `returned_to_service` requires an independent completion verification.
- The latest verification must have outcome `approved`; a latest `rework_required` decision blocks release even if an earlier verification was approved.
- Return-to-service must be recorded strictly after the latest approval timestamp. Equal or earlier timestamps are rejected.
- Existing readiness-outcome and formal safety-restriction checks remain in force.
- Regression coverage exercises missing verification, rework-required blocking, subsequent approval, strict timestamp ordering and successful release.
- No database migration required; uses the existing append-only repair progress-event stream.
- Branch: `feat/machinery-repair-return-to-service-verification`; base: `feat/machinery-repair-completion-verification`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 6.04s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Machinery repair rework cycle

**Status:** Implemented and locally validated.

- A completed repair may be reopened to `in_progress` only when the latest independent completion verification has outcome `rework_required`.
- Rework must start strictly after the rework decision timestamp. Attempts without a rework decision or at/before its timestamp are rejected.
- Reopening clears the current completion timestamp, readiness outcome, restrictions and test results so stale evidence cannot satisfy a later close-out. Earlier completion and verification records remain preserved in the append-only repair progress history.
- A fresh completion with new test results and a new independent verification is required before return to service. Existing readiness and safety-restriction controls remain in force.
- Regression coverage exercises premature reopen rejection, valid rework reopening, evidence reset, recommpletion, fresh approval and final release.
- No database migration required.
- Branch: `feat/machinery-repair-rework-cycle`; base: `feat/machinery-repair-return-to-service-verification`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Machinery repair parts return attribution

**Status:** Implemented; focused local validation pending.

- Extended the repair execution summary to reconcile each attributed posted inventory issue line with its linked stock returns.
- Per item and unit, the summary now reports quantity issued, quantity returned and outstanding quantity. Draft returns are excluded; posted and acknowledged returns count. Existing issue counts and unit separation remain intact.
- Returns are joined through the exact original inventory issue transaction-line identifier, preserving the inventory ledger as the source of truth. No repair-side stock movement or consumption assertion is created.
- Regression coverage extends `test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line` to create and post a usable return and verify the net outstanding quantity.
- No migration required.
- Branch: `feat/machinery-repair-parts-return-attribution`; base: `feat/machinery-repair-rework-cycle`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 247 deselected in 10.05s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Machinery repair fuel issue attribution

**Status:** Implemented and locally validated.

- Added optional repair-work-order linkage to existing machinery fuel issue records. The original asset-level fuel issue remains the inventory attribution record; linking it to a repair does not create another stock movement or duplicate fuel issue.
- The nullable repair relationship is constrained by company and machinery asset through a composite foreign key. One fuel issue can be attributed to at most one repair because the linkage is stored on the unique fuel issue record.
- Added `POST /companies/{company_id}/machinery/repairs/{repair_id}/fuel-issues` to link an existing fuel issue and `GET` on the same resource to list repair-linked issues. Closed repairs reject new links; company/asset mismatch and duplicate attribution are rejected. Linkage is audited.
- Extended the repair execution summary with fuel issue count and litres issued, grouped by inventory item and kept separate from parts and labour. The response explicitly continues to distinguish issued quantity from actual consumption.
- Migration `c61a8f3d2e90` adds nullable `repair_id`, the composite repair/company/asset foreign key and a repair-time index.
- Regression coverage extends `test_machinery_fuel_issue_attribution_uses_posted_inventory_line` with successful linking, listing, duplicate-link rejection, closed-repair rejection, cross-asset rejection and summary reconciliation.
- Branch: `feat/machinery-repair-fuel-issue-attribution`; base: `feat/machinery-repair-parts-return-attribution`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 247 deselected in 7.11s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.



## 2026-12-20 — Machinery repair cancellation close-out evidence

**Status:** Implemented; focused local validation pending.

- Added explicit `cancelled_at` and `cancelled_by_employee_id` fields to repair work orders and API responses. The cancellation transition records the event timestamp and active employee who authorised the cancellation.
- Database constraints require complete cancellation evidence for cancelled repairs, prohibit cancellation metadata on non-cancelled repairs, enforce same-company employee attribution and ensure cancellation does not precede repair start.
- Migration `d7a4c9e1b620` backfills existing cancelled repairs from their append-only status-change progress events and aborts rather than fabricating evidence if a legacy cancelled repair has no matching event.
- Regression coverage verifies the recorded cancellation timestamp and employee and confirms cancelled work orders cannot be reopened.
- Branch: `feat/machinery-repair-cancellation-closeout-evidence`; base: `feat/machinery-repair-fuel-issue-attribution`.
- **Validation:** Migration upgrade succeeded; `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_cancellation_records_terminal_closeout_evidence -q` — **1 passed, 248 deselected in 8.54s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#195 — Add append-only machinery repair assignment history](https://github.com/SPETD-Ltd/camp-operations-manager/pull/195), targeting `feat/machinery-repair-assignment-overlap-protection`; open, draft and unmerged.


## 2026-12-20 — Machinery repair mechanic assignment close-out

**Status:** Implemented; focused local validation pending.

- Terminal repair transitions to `cancelled` or `returned_to_service` now close every active mechanic assignment at the exact repair transition timestamp.
- Each automatically ended assignment receives a distinct audit event recording the repair, employee, close-out timestamp and terminal status. Assignment history is preserved rather than deleted.
- A terminal transition is rejected when an active assignment has a future start timestamp, preventing an invalid assignment interval.
- Regression coverage extends the repair cancellation close-out test to verify the assignment end timestamp.
- Branch: `feat/machinery-repair-assignment-closeout`; base: `feat/machinery-repair-cancellation-closeout-evidence`.
- **Validation:** Focused local API regression passed: 1 passed, 248 deselected.


## 2026-12-20 — Prevent overlapping mechanic assignments

**Status:** Implemented and locally validated.

- Mechanic assignment creation now serializes assignment attempts by locking the active employee row.
- Company-scoped assignment history is checked before a new assignment is created. An existing assignment with no end time, or an end time at/after the proposed start, blocks overlapping assignment to another repair work order with HTTP 409.
- Ended assignments remain reusable when their end timestamp precedes the proposed new start.
- Regression coverage verifies that the same mechanic cannot be assigned to two repair work orders at the same time.
- Branch: `feat/machinery-repair-assignment-overlap-protection`; base: `feat/machinery-repair-assignment-closeout`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 11.02s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#217 — Require independent review for machinery defect closeout](https://github.com/SPETD-Ltd/camp-operations-manager/pull/217), targeting `feat/machinery-defect-closeout-evidence-required`; open, draft and unmerged.


## 2026-12-20 — Machinery repair mechanic assignment history

**Status:** Implemented and locally validated.

- Added an immutable, company-scoped event ledger for repair mechanic assignment and release. New events capture the repair, assignment, employee, event type, event timestamp and acting company user.
- Assignment creation, explicit assignment ending and automatic terminal repair close-out now write append-only events in the same transaction as the assignment change.
- Added a paginated read endpoint at `GET /companies/{company_id}/machinery/repairs/{repair_id}/assignment-events`, ordered chronologically and protected by company-scoped `machinery.read` permission.
- Migration `e6b2c9a4d710` creates the event table, company-scoped foreign keys, event constraints, index and database-level append-only trigger. Existing assignment starts are backfilled with their recorded assigning user; historical ends are backfilled without inventing an ending actor.
- Regression coverage extends `test_machinery_repair_cancellation_records_terminal_closeout_evidence` to verify assignment and close-out events, actor attribution, chronology and database rejection of UPDATE/DELETE.
- Branch: `feat/machinery-repair-assignment-history`; base: `feat/machinery-repair-assignment-overlap-protection`.
- **Validation:** Pending focused local API test and migration upgrade.


## 2026-12-20 — Enforce complete repair labour assignment intervals

**Status:** Implemented; focused local validation pending.

- Labour entries now calculate their full time interval from `worked_at` and `minutes_spent`, and must fit within the mechanic's assignment window. A valid start timestamp alone is no longer sufficient if the recorded duration continues beyond assignment release.
- Labour duration must also finish no later than repair completion. Entries ending exactly at the assignment or repair boundary remain valid.
- Regression coverage verifies an entry ending exactly at assignment release and rejects an entry whose duration crosses that boundary.
- Branch: `feat/machinery-repair-labour-interval-boundaries`; base: `feat/machinery-repair-assignment-history`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_labour_entries_are_attributable_and_assignment_scoped -q` — **1 passed, 248 deselected in 6.22s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.

## 2026-12-20 — Prevent overlapping machinery repair labour entries

**Status:** Implemented; focused local validation pending.

- Labour entry creation now rejects any interval that overlaps another recorded labour interval for the same company employee, including entries recorded against different repair work orders.
- The employee row is locked before checking existing labour intervals, serialising concurrent entry attempts for the same mechanic. Adjacent intervals remain valid; overlapping intervals return HTTP 409.
- Existing labour duration limits bound the overlap lookup window, and interval comparisons use the complete recorded duration rather than start timestamps alone.
- Regression coverage verifies that a duplicate overlapping interval is rejected without adding another labour record.
- No migration required.
- Branch: `feat/machinery-repair-labour-overlap-protection`; base: `feat/machinery-repair-labour-interval-boundaries`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Prevent overlapping machinery repair labour entries

**Status:** Implemented and locally validated.

- Labour entry creation now rejects any interval that overlaps another recorded labour interval for the same company employee, including entries recorded against different repair work orders.
- The employee row is locked before checking existing labour intervals, serialising concurrent entry attempts for the same mechanic. Adjacent intervals remain valid; overlapping intervals return HTTP 409.
- Existing labour duration limits bound the overlap lookup window, and interval comparisons use the complete recorded duration rather than start timestamps alone.
- Regression coverage verifies that a duplicate overlapping interval is rejected without adding another labour record.
- No migration required.
- Branch: `feat/machinery-repair-labour-overlap-protection`; base: `feat/machinery-repair-labour-interval-boundaries`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_labour_entries_are_attributable_and_assignment_scoped -q` — **1 passed, 248 deselected in 9.67s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Protect machinery repair labour evidence from mutation

**Status:** Implemented; focused local validation pending.

- Added migration `f4c8a2d6e190` to reject direct database UPDATE and DELETE operations on `machinery_repair_labour_entries`, enforcing the model's append-only evidence contract below the API layer.
- Extended the focused repair labour API test to attempt both mutations through SQL and assert database rejection.
- Updated test fixture cleanup to disable user triggers while removing the protected labour rows, consistent with existing append-only event-history cleanup.
- Branch: `feat/machinery-repair-labour-approval`; base: `feat/machinery-repair-labour-overlap-protection`.
- **Validation:** Pending focused local API test and migration upgrade.


## 2026-12-20 — Independent machinery repair labour review

**Status:** Implemented and locally validated.

- Added append-only, company-scoped approval/rejection events for individual repair labour entries. Each decision records the labour entry, repair, independent reviewer employee, acting user, outcome, decision timestamp and nonblank notes.
- The mechanic who performed the work cannot review their own entry. A decision cannot predate the end of the recorded labour interval, and every subsequent decision must have a strictly later timestamp. Both approval and rejection remain in chronological history.
- Added POST and paginated GET endpoints under `/repairs/{repair_id}/labour-entries/{labour_entry_id}/approvals`.
- Migration `a8c4e2d9f610` adds a composite company-scoped labour-entry key, approval history table, foreign keys, checks, index and database-level append-only trigger.
- Regression coverage verifies independent review, self-review and early-review rejection, chronological approval/rejection history, and direct database UPDATE/DELETE rejection.
- Branch: `feat/machinery-repair-labour-approval-events`; base: `feat/machinery-repair-labour-approval`.
- **Validation:** Migration `a8c4e2d9f610` applied successfully; `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_labour_entries_are_attributable_and_assignment_scoped -q` — **1 passed, 248 deselected in 8.53s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#198](https://github.com/SPETD-Ltd/camp-operations-manager/pull/198), targeting `feat/machinery-repair-labour-approval`; open, draft and unmerged.


## 2026-12-20 — Require approved labour evidence before repair completion

**Status:** Implemented; focused local validation pending.

- Repair completion now requires every recorded labour entry to have a latest independent review decision of `approved`. An entry with no decision or a latest `rejected` decision blocks completion.
- Each approval must have a timestamp strictly earlier than the repair completion timestamp. A later approval cannot retroactively validate an already-attempted completion.
- Repairs without recorded labour entries retain the existing completion workflow. The existing repair row lock serialises labour entry creation and review decisions against completion.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to verify missing and rejected review blocks, subsequent independent approval, and completion only after approval.
- Branch: `feat/machinery-repair-labour-approval-gate`; base: `feat/machinery-repair-labour-approval-events`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Require approved labour evidence before repair completion

**Status:** Implemented and locally validated.

- Repair completion now requires the latest independent review decision for every recorded labour entry to be `approved`. Missing or latest-rejected decisions block completion with HTTP 409.
- Approval must be timestamped strictly before completion. Repairs without recorded labour entries retain the existing workflow.
- The regression scenario covers missing review, rejection, later independent approval, successful completion, rework reopening, fresh labour evidence and approval before recommpletion.
- No migration required. The repair row lock serialises completion against labour-entry and review writes.
- Branch: `feat/machinery-repair-labour-approval-gate`; base: `feat/machinery-repair-labour-approval-events`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 8.93s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.


## 2026-12-20 — Machinery repair parts disposition

**Status:** Implemented; focused local validation pending.

- Added a one-time append-only disposition record for each repair-attributed stock issue, splitting the non-returned balance into installed, scrapped and retained quantities.
- Disposition must exactly reconcile the original issue quantity less posted/acknowledged inventory returns. It records an active company employee, acting user, timestamp and nonblank explanation. It cannot be duplicated or recorded against a closed repair.
- Added POST and paginated GET endpoints under the repair work order. These records are operational accountability evidence only; they do not post or modify inventory movements.
- Migration `b2d7e4a91c60` creates the company-scoped table, constraints, index and database append-only trigger; based on `a8c4e2d9f610`.
- Regression coverage extends `test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line` with reconciliation, under-accounting and duplicate rejection, attribution, history read and direct database UPDATE/DELETE rejection.
- Branch: `feat/machinery-repair-parts-disposition`; base: `feat/machinery-repair-labour-approval-gate`.
- **Validation:** Pending migration upgrade and focused local API test.


## 2026-12-20 — Machinery repair parts close-out gate

**Status:** Implemented; focused local validation pending.

- Repair completion and cancellation now require each repair-attributed stock issue to be fully reconciled by posted/acknowledged stock returns plus its append-only disposition record.
- The reconciliation is exact: missing disposition, under-accounting, over-accounting or later returns that invalidate a prior disposition prevent terminal close-out with HTTP 409.
- Repair and part-issue rows are locked during the check. Existing repair status, labour approval, independent verification, readiness and safety gates remain in force.
- No migration or inventory movement is added; the inventory ledger remains authoritative.
- Regression coverage verifies that completion is blocked while an outstanding parts balance lacks disposition and succeeds once the disposition is recorded.
- Branch: `feat/machinery-repair-parts-closeout-gate`; base: `feat/machinery-repair-parts-disposition`.
- **Validation:** Pending focused local API test.


## 20 December 2026 — Machinery repair post-closeout write guard (implementation checkpoint)

- Branch: `feat/machinery-repair-post-closeout-write-guard`; base: `feat/machinery-repair-parts-closeout-gate`.
- Prevents new repair labour entries, labour approval decisions, mechanic assignments, parts issue attributions, parts disposition records and repair fuel-issue links while a repair is completed, returned to service, cancelled or superseded. The existing controlled rework transition reopens the execution write path; immutable historical evidence is retained.
- Regression coverage added to `test_machinery_repair_completion_requires_recorded_test_results` for post-completion labour approval and assignment rejection, alongside the existing successful rework cycle.
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected**; database safety check passed.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-closeout-meter-reading-gate`
- Base: `feat/machinery-repair-post-closeout-write-guard`
- Scope: require a trustworthy final machinery meter observation when a metered asset's repair is completed.
- Implementation: the repair completion payload accepts `final_meter_reading_value`. Metered machinery must supply a nonnegative final value; unmetered machinery rejects an unnecessary value. The API compares it with the latest valid company/asset/meter reading, applying recorded corrections and skipping voided observations, and rejects a decrease. A successful completion appends an immutable machinery meter reading at the repair completion timestamp, attributed to the acting user. Rework completion requires a fresh, nondecreasing final reading. Existing parts, labour, test-result, readiness, independent-verification and return-to-service controls remain in place. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` with missing-reading and regressive-reading rejection, persisted final readings across the rework cycle, and supplies final readings to the existing parts close-out completion test.
- **Validation:** Pending focused local API test.
- Draft PR: pending focused local validation; target `feat/machinery-repair-post-closeout-write-guard`.


## 20 December 2026 — Machinery repair close-out meter reading gate (validated)

- Branch: `feat/machinery-repair-closeout-meter-reading-gate`; base: `feat/machinery-repair-post-closeout-write-guard`.
- Repair completion for metered machinery requires a nonnegative final meter value. The API compares it with the latest valid company/asset/meter observation after applying corrections and excluding voided readings; a decrease is rejected. Successful completion appends an attributable meter observation at the completion timestamp. Rework requires a fresh nondecreasing final value. Unmetered machinery rejects unnecessary final values. Existing close-out controls remain active. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_repair_completion_requires_recorded_test_results or machinery_repair_parts_issue_attribution_uses_posted_inventory_line' -q` — **2 passed, 247 deselected in 11.39s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: #203, targeting `feat/machinery-repair-post-closeout-write-guard`; open, draft and unmerged.


## 20 December 2026 — Machinery repair handover acknowledgement (implementation checkpoint)

- Branch: `feat/machinery-repair-handover-acknowledgement`; base: `feat/machinery-repair-closeout-meter-reading-gate`.
- Added an independent receiving-employee acknowledgement after machinery has been returned to service. The recipient must be an active company employee other than the release employee; acknowledgement cannot predate release. The repair row is locked and duplicate acknowledgement is rejected. The acknowledgement is preserved in the existing repair progress event ledger and audit log. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` for recipient attribution, progress history and duplicate rejection.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 13.38s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#204](https://github.com/SPETD-Ltd/camp-operations-manager/pull/204), targeting `feat/machinery-repair-closeout-meter-reading-gate`; open, draft and unmerged.

- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 13.38s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: #204, targeting `feat/machinery-repair-closeout-meter-reading-gate`; open, draft and unmerged.


## 20 December 2026 — Machinery repair final inspection gate (implementation checkpoint)

- Branch: `feat/machinery-repair-final-inspection-gate`; base: `feat/machinery-repair-handover-acknowledgement`.
- Reuses the existing asset inspection ledger. Return-to-service now requires a `post_repair` inspection recorded after the latest repair completion and no later than the proposed release. The inspector must differ from the employee who recorded completion. The latest qualifying inspection must have a ready/ready-with-restrictions outcome and no failed checklist item.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` for missing inspection, completing-mechanic self-inspection rejection and successful independent final inspection. No migration or duplicate close-out ledger required.
- **Validation:** Pending focused local API test.


## 20 December 2026 — Defect resolution follows repair handover (implementation checkpoint)

- Branch: `feat/machinery-repair-defect-handover-resolution`; base: `feat/machinery-repair-final-inspection-gate`.
- Linked defects remain `in_repair` after return-to-service and resolve only after acknowledged handover. Multi-repair defects wait for every linked repair to become terminal and every returned repair to receive acknowledgement. Resolution records the receiving employee and acknowledgement timestamp.
- Focused regression extends `test_machinery_repair_completion_requires_recorded_test_results`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 12.02s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation against `feat/machinery-repair-final-inspection-gate`.


## 20 December 2026 — Machinery defect terminal assignment guard (implementation checkpoint)

- Branch: `feat/machinery-defect-terminal-assignment-guard`; base: `feat/machinery-repair-defect-handover-resolution`.
- Defect assignment changes remain available during active investigation and repair, but reassignment and unassignment are rejected with HTTP 409 when status is `accepted_risk` or `closed`. Resolved defects are not permanently locked because the lifecycle supports reopening them to `in_repair`.
- Regression coverage extends `test_machinery_defect_assignments_are_attributed_and_append_only` to transition a defect through accepted-risk and closed states and verify both assignment attempts are rejected.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Enforce chronological machinery defect lifecycle transitions

**Status:** Implemented; focused local validation pending.

- Defect lifecycle transitions now require a timestamp strictly later than the latest existing lifecycle event for that defect. Backdated and equal-timestamp transitions are rejected with HTTP 409.
- The check is company-scoped and runs while the defect row is locked. The initial report timestamp remains the lower boundary; assignment events remain a separate chronology stream.
- Regression coverage extends `test_machinery_defect_assignments_are_attributed_and_append_only` with a backdated transition rejection.
- No migration required.
- Branch: `feat/machinery-defect-lifecycle-chronology-guard`; base: `feat/machinery-defect-terminal-assignment-guard`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Block defect closure with active linked repairs

**Status:** Implemented; focused local validation pending.

- Defect closure now returns HTTP 409 while any linked repair work order remains active, including for formally accepted-risk defects. Returned-to-service, cancelled and superseded repairs are excluded from the active set.
- Added `test_machinery_defect_cannot_close_while_linked_repair_is_active`.
- No migration required.
- Branch: `feat/machinery-defect-closeout-active-repair-guard`; base: `feat/machinery-defect-lifecycle-chronology-guard`.
- **Validation:** pending focused local API test.


## 2026-12-20 — Preserve formal restrictions through safety-related accepted-risk closeout

**Status:** Implemented; focused local validation pending.

- Closing a safety-related defect in accepted-risk status now requires a current formal operational restriction targeting the same machine at the recorded closeout time.
- Expired or cleared restrictions no longer permit accepted-risk closure. Non-safety accepted-risk defects are unaffected.
- Added regression coverage for closure after the formal restriction expires. No migration required.
- Branch: feat/machinery-defect-accepted-risk-closeout-restriction-guard; base: feat/machinery-defect-closeout-active-repair-guard.
- **Validation:** pending focused local API test.


## 2026-12-20 — Require evidence when resolving machinery defects

**Status:** Implemented; focused local validation pending.

- Standalone transitions to `resolved` now require nonblank corrective-action or resolution evidence in the lifecycle notes. Empty and whitespace-only notes are rejected with HTTP 422 without changing defect state or appending an event.
- Repair-driven resolution after return-to-service and acknowledged handover remains unchanged and retains its existing attributable evidence.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify that blank resolution notes are rejected before a valid documented resolution.
- No migration required.
- Branch: `feat/machinery-defect-resolution-evidence-required`; base: `feat/machinery-defect-accepted-risk-closeout-restriction-guard`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Require rationale for machinery defect risk acceptance

**Status:** Implemented; focused local validation pending.

- Transitions to `accepted_risk` now require nonblank lifecycle notes documenting the rationale and mitigation. Empty and whitespace-only notes are rejected with HTTP 422 before the defect state or lifecycle history changes.
- Existing safety-related accepted-risk controls remain active: the defect must remain operationally restricted and a current formal restriction must target the same machine.
- Regression coverage verifies blank rationale rejection, unchanged state, and acceptance with documented rationale.
- No migration required.
- Branch: `feat/machinery-defect-risk-acceptance-evidence-required`; base: `feat/machinery-defect-resolution-evidence-required`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Require documented assessment findings for machinery defects

**Status:** Implemented; focused local validation pending.

- Transitions into `assessed` now require nonblank inspection findings in the lifecycle notes. Empty and whitespace-only findings are rejected with HTTP 422 before defect state or lifecycle history changes.
- Applies both to initial assessment and reassessment after a prior workflow state; existing chronology and repair workflow controls remain active.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify blank findings are rejected before a valid assessment.
- No migration required.
- Branch: `feat/machinery-defect-assessment-evidence-required`; base: `feat/machinery-defect-risk-acceptance-evidence-required`.
- **Validation:** Pending focused local API test.


## 2026-12-20 — Require documented assessment findings for machinery defects (validated)

- Transitions into `assessed` require nonblank inspection findings in lifecycle notes, including reassessment after another workflow state. Empty and whitespace-only findings are rejected with HTTP 422 before defect state or lifecycle history changes.
- Existing chronology, linked-repair and lifecycle controls remain in force. No migration required.
- Branch: `feat/machinery-defect-assessment-evidence-required`; base: `feat/machinery-defect-risk-acceptance-evidence-required`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 14.23s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#213 — Require documented assessment findings for machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/213), targeting `feat/machinery-defect-risk-acceptance-evidence-required`; open, draft and unmerged.


## 2026-12-20 — Require documented repair planning rationale for machinery defects

**Status:** Implemented; focused local validation pending.

- Transitions to `repair_planned` now require nonblank notes documenting the intended work scope and planning rationale. Empty and whitespace-only notes are rejected with HTTP 422 before state or lifecycle history changes.
- Existing requirement for a linked repair work order remains active.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` and verifies rejected planning leaves the defect in `assessed`.
- No migration required.
- Branch: `feat/machinery-defect-repair-planning-rationale`; base: `feat/machinery-defect-assessment-evidence-required`.
- **Validation:** Pending focused local API test.


## 20 December 2026 — Machinery defect repair-planning rationale

- Branch: `feat/machinery-defect-repair-planning-rationale`; base: `feat/machinery-defect-assessment-evidence-required`.
- Required nonblank work-scope and rationale notes when a defect enters `repair_planned`. Whitespace-only planning notes return HTTP 422 before defect state or lifecycle history changes. Existing linked repair work-order requirement is preserved. No migration required.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 13.13s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#214 — Require documented repair-planning rationale for machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/214), targeting `feat/machinery-defect-assessment-evidence-required`; open, draft and unmerged.

## 20 December 2026 — Machinery defect repair commencement evidence

- Branch: `feat/machinery-defect-repair-commencement-evidence`; base: `feat/machinery-defect-repair-planning-rationale`.
- Require nonblank commencement notes when a defect enters `in_repair`. Empty or whitespace-only notes return HTTP 422 before state or lifecycle-history mutation. The existing active linked repair work-order requirement remains in force.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` verifies rejection and unchanged `repair_planned` state.
- Validation: pending focused local API test.


## 20 December 2026 — Machinery defect repair commencement evidence

- Branch: `feat/machinery-defect-repair-commencement-evidence`; base: `feat/machinery-defect-repair-planning-rationale`.
- Defect transitions into `in_repair` require nonblank documented work-start evidence. Empty or whitespace-only notes return HTTP 422 before defect state or lifecycle history changes. Existing active linked repair requirement (`in_progress` or `testing`) is preserved. No migration required.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 14.13s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#215 — Require commencement evidence for machinery defect repairs](https://github.com/SPETD-Ltd/camp-operations-manager/pull/215), targeting `feat/machinery-defect-repair-planning-rationale`; open, draft and unmerged.


## 20 December 2026 — Machinery defect closeout evidence requirement

- Branch: `feat/machinery-defect-closeout-evidence-required`; base: `feat/machinery-defect-repair-commencement-evidence`.
- Machinery defect transitions to `closed` now require nonblank final review and disposition evidence. Whitespace-only notes are rejected with HTTP 422 before state or lifecycle-history mutation. Existing closure eligibility, active-repair and safety-restriction guards remain unchanged. No migration required.
- Regression: extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify rejection and preservation of the `resolved` state.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 12.94s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#216 — Require final review evidence before closing machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/216), targeting `feat/machinery-defect-repair-commencement-evidence`; open, draft and unmerged.



## 20 December 2026 — Independent machinery defect closeout review

- Branch: `feat/machinery-defect-independent-closeout-review`; base: `feat/machinery-defect-closeout-evidence-required`.
- Machinery defects cannot be closed by the original reporter or current assignee. An independent employee must record final review; the reviewer identity is preserved in append-only lifecycle history. Existing closeout evidence and eligibility controls remain active. No migration required.
- Regression: extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify same-person rejection, unchanged `resolved` state, successful independent closeout and reviewer attribution.
- **Validation:** Pending focused local API test.


## 20 December 2026 — Closed machinery defect immutability

- Branch: `feat/machinery-defect-closed-record-immutability`; base: `feat/machinery-defect-independent-closeout-review`.
- Prevent repair lifecycle transitions from mutating a repair linked to a closed machinery defect. The API returns HTTP 409 before changing repair state or appending a repair lifecycle event. Existing assignment, new-repair linking, and terminal defect-transition guards remain in force. No migration required.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` externally closes a linked defect, verifies the linked repair transition is rejected, then restores the fixture and continues linked-repair workflow checks.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 9.70s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.


## 20 December 2026 — Closed-defect linked repair execution lock (implementation checkpoint)

- Branch: `feat/machinery-closed-defect-repair-execution-lock`; base: `feat/machinery-defect-closed-record-immutability`.
- Added a shared closed-linked-defect guard to repair mutation paths covering transitions, completion verification, labour entries and approvals, mechanic assignment and unassignment, handover acknowledgement, parts issues and dispositions, and fuel-issue linkage. Read-only repair endpoints remain available. No migration required.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` with blocked mechanic-assignment and labour-entry attempts while a linked defect is closed.
- Local validation: `tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 11.79s**.


## 20 December 2026 — Machinery repair handover chronology (implementation checkpoint)

- Branch: `feat/machinery-repair-handover-chronology`; base: `feat/machinery-closed-defect-repair-execution-lock`.
- Handover acknowledgement now requires a timestamp strictly later than return-to-service and the latest recorded repair progress event. This closes the equal-timestamp/backdating gap while retaining independent recipient and duplicate acknowledgement checks. No migration required.
- Regression coverage adds an acknowledgement at the exact return-to-service timestamp and expects HTTP 422.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 18.23s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#220 — Enforce repair handover acknowledgement chronology](https://github.com/SPETD-Ltd/camp-operations-manager/pull/220), targeting `feat/machinery-closed-defect-repair-execution-lock`; open, draft and unmerged.


## 20 December 2026 — Independent machinery repair handover recipient (implementation checkpoint)

- Branch: `feat/machinery-repair-independent-handover-recipient`; base: `feat/machinery-repair-handover-chronology`.
- Repair handover acknowledgement now rejects employees recorded on the repair's mechanic assignments, labour entries, or completion event. The existing restriction against the employee who returned the machine to service remains. This separates repair execution from custody acceptance. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to verify that a repair crew member receives HTTP 409 while the independent receiving employee can still acknowledge handover.
- Local validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_project_and_operator_assignments_require_valid_links -q` — **1 passed, 250 deselected in 11.91s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#223 — Add current and historical machinery location lookup](https://github.com/SPETD-Ltd/camp-operations-manager/pull/223), targeting `feat/machinery-breakdown-handover-resolution`; open, draft, unmerged.


## 20 December 2026 — Independent machinery repair handover recipient (validated)

- Branch: `feat/machinery-repair-independent-handover-recipient`; base: `feat/machinery-repair-handover-chronology`.
- Repair handover acknowledgement rejects employees recorded on the repair's mechanic assignments, labour entries, or completion event. The existing restriction against the employee who returned the machine to service remains, ensuring custody acceptance is independent of repair execution. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to verify that a repair crew member receives HTTP 409 while the separate receiving employee can acknowledge handover.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 10.79s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: pending creation against `feat/machinery-repair-handover-chronology`.


## 20 December 2026 — Machinery breakdown handover resolution (validated)

- Branch: `feat/machinery-breakdown-handover-resolution`; base: `feat/machinery-repair-independent-handover-recipient`.
- Linked breakdowns remain in `repair_created` after repair return-to-service. The final independent handover acknowledgement resolves the breakdown only when all linked repairs are terminal and every returned repair has an acknowledgement. Resolution timestamp and append-only lifecycle event are attributed to the receiving employee. Cancellation returns the breakdown to `assessed`; multi-repair reconciliation remains active. No migration required.
- Regression: `test_machinery_repair_completion_requires_recorded_test_results` verifies the breakdown remains unresolved before handover and resolves at the independent acknowledgement timestamp, with lifecycle history attribution and chronology.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 11.92s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#222 — Resolve machinery breakdowns after independent handover](https://github.com/SPETD-Ltd/camp-operations-manager/pull/222), targeting `feat/machinery-repair-independent-handover-recipient`; open, draft and unmerged.


## 20 December 2026 — Machinery point-in-time location lookup (pending validation)

- Branch: `feat/machinery-location-as-of-lookup`; base: `feat/machinery-breakdown-handover-resolution`.
- Added a read-only current/as-of location endpoint backed by the existing append-only location event stream. It returns the latest event effective at or before a timezone-aware requested instant, or `null` before the first recorded location. Company scope and `machinery.read` permission are enforced. No migration required.
- Regression coverage verifies current location, historical location before a subsequent transfer, no location before first arrival, and rejection of a timezone-naive lookup.
- Local validation: pending.


## 20 December 2026 — Machinery operational-status history lookup (pending validation)

- Branch: `feat/machinery-operational-status-history-lookup`; base: `feat/machinery-location-as-of-lookup`.
- Added current/as-of operational status lookup and paginated newest-first history endpoints backed by the append-only status event table. Company scope and `machinery.read` permission enforced; timezone-naive as-of timestamps rejected. No migration required.
- Added regression coverage for current and historical status, no status before first event, timezone validation, history ordering and pagination.
- Local validation: pending.


## 20 December 2026 — Machinery operational-status history lookup (validated)

- Branch: `feat/machinery-operational-status-history-lookup`; base: `feat/machinery-location-as-of-lookup`.
- Added company-scoped current/as-of operational status lookup and paginated newest-first history endpoints backed by the append-only status event table. Company scope and `machinery.read` permission enforced; timezone-naive as-of timestamps rejected. No migration required.
- Regression: `test_machinery_operational_status_history_and_as_of_lookup` covers current and historical status, no status before first event, timezone validation, history ordering and pagination.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_operational_status_history_and_as_of_lookup -q` — **1 passed, 251 deselected in 5.88s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#224 — Add machinery operational status history lookup](https://github.com/SPETD-Ltd/camp-operations-manager/pull/224), targeting `feat/machinery-location-as-of-lookup`; open, draft and unmerged.


## 20 December 2026 — Machinery meter entry uses effective corrections (implementation checkpoint)

- Branch: `feat/machinery-meter-entry-uses-effective-corrections`; base: `feat/machinery-operational-status-history-lookup`.
- New meter readings are now checked against effective historical values: corrected readings use their correction value and voided observations are excluded from monotonicity comparisons. Original readings remain immutable, and duplicate timestamps remain prohibited.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values` verifies a valid insertion between corrected observations and rejects a decrease against the effective series.
- No migration required. Local validation pending.


## 21 December 2026 — Machinery meter entry uses effective corrections (validated)

- Branch: `feat/machinery-meter-entry-uses-effective-corrections`; base: `feat/machinery-operational-status-history-lookup`.
- New meter readings are validated against the effective chronological series: corrected readings use their correction values, voided observations are excluded from monotonicity comparisons, original observations remain immutable, and duplicate timestamps remain prohibited.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k new_meter_reading_validates_against_corrected_effective_values -q` — **1 passed, 252 deselected in 9.55s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation against `feat/machinery-operational-status-history-lookup`.


## 21 December 2026 — Machinery telematics meter-source gate (implementation checkpoint)

- Branch: `feat/machinery-meter-telematics-source-gate`; base: `feat/machinery-meter-entry-uses-effective-corrections`.
- The manual meter-reading endpoint now rejects `source=telematics` with HTTP 409. Telematics readings must enter through a dedicated ingestion process so that the source label cannot be asserted without ingestion provenance. Manual, service-report and import sources remain available.
- Regression: extends `test_new_meter_reading_validates_against_corrected_effective_values` to verify that a telematics-labelled manual submission is rejected.
- No migration required. Local validation pending.


## 21 December 2026 — Machinery telematics meter-source gate (validated)

- Branch: `feat/machinery-meter-telematics-source-gate`; base: `feat/machinery-meter-entry-uses-effective-corrections`.
- The manual meter-reading endpoint rejects `source=telematics` with HTTP 409. Telematics readings must enter through a dedicated ingestion process so that source attribution is backed by ingestion provenance. Manual, service-report and import sources remain available.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values`, including rejection of a telematics-labelled manual submission.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k new_meter_reading_validates_against_corrected_effective_values -q` — **1 passed, 252 deselected in 12.65s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation against `feat/machinery-meter-entry-uses-effective-corrections`.


## 21 December 2026 — Machinery operator safety restriction gate (implementation checkpoint)

- Branch: `feat/machinery-operator-safety-restriction-gate`; base: `feat/machinery-meter-telematics-source-gate`.
- Operator assignment creation rejects active/review-pending employee-targeted task restrictions and activity suspensions, and machine-targeted machinery-prohibited restrictions. Optional scope codes must match the machinery type; restriction dates must overlap the proposed assignment period.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with an employee-targeted restriction case.
- Local validation pending; no schema change or migration intended.


## 21 December 2026 — Machinery operator safety restriction gate

- Branch: `feat/machinery-operator-safety-restriction-gate`; base: `feat/machinery-meter-telematics-source-gate`.
- Operator assignment creation now blocks active/review-pending employee task restrictions, activity suspensions, and machinery-prohibited restrictions when their target, machinery-type scope, and effective dates overlap the proposed assignment. Returns HTTP 409.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- Test command: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q`.
- Result: **1 passed, 252 deselected in 9.15s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Draft PR target: `feat/machinery-meter-telematics-source-gate`.


## 21 December 2026 — Machinery operator independent supervisor gate

- Branch: `feat/machinery-operator-independent-supervisor-gate`; base: `feat/machinery-operator-safety-restriction-gate`.
- Supervised and trainee assignments reject self-supervision at request-schema validation with HTTP 422. The supervisor must still be a separate active employee with current machinery-type authorisation for the assignment period.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation`, supplying a valid supervisor authorisation so the self-supervision validator is reached and asserting the validation detail.
- Test command: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q`.
- Result: **1 passed, 252 deselected in 9.02s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Draft PR target: `feat/machinery-operator-safety-restriction-gate`.


## 21 December 2026 — Machinery supervisor safety restriction gate

- Branch: `feat/machinery-supervisor-safety-restriction-gate`; base: `feat/machinery-operator-independent-supervisor-gate`.
- Supervised and trainee machinery assignments now check the nominated supervisor against applicable employee-targeted safety restrictions before validating the supervisor's machinery authorisation. Active or review-pending employee task restrictions and activity suspensions, with matching machinery-type scope and overlapping assignment dates, block the assignment with HTTP 409. Asset-targeted machinery-prohibited restrictions remain enforced.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with a restricted supervisor who otherwise holds a valid current machinery authorisation.
- Test command: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q`.
- Result: **1 passed, 252 deselected in 9.15s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Draft PR target: `feat/machinery-operator-independent-supervisor-gate`.

## 21 December 2026 — Machinery operator assignment point-in-time lookup (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-as-of-lookup`; base: `feat/machinery-supervisor-safety-restriction-gate`.
- The asset-level operator-assignment read endpoint accepts an optional timezone-aware `as_of` timestamp. When history is not requested, it returns only assignments whose recorded interval contains that instant. Omitting the parameter preserves the current-assignment view; `include_history=true` returns the full history regardless of `as_of`. Invalid timezone-naive timestamps return HTTP 422.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover an instant during the assignment, before its start, after its end, and a timezone-naive timestamp.
- No migration required. Focused local validation pending.


## Machinery operator assignment history filtering — 21 December 2026

**Status:** Implemented; focused local validation pending.

- Added a company-wide, read-only operator assignment endpoint across machinery assets.
- Supports employee filtering, timezone-aware point-in-time lookup, and half-open effective date-range overlap.
- The default view returns assignments active now; `include_history=true` returns all matching history irrespective of temporal filters.
- Preserves the distinction between an assignment record and actual attendance, physical presence, project allocation or work performed.
- Reuses existing assignment records. No new table or migration.

**Implementation:** `GET /companies/{company_id}/machinery/operator-assignments`; `list_company_machinery_operator_assignments`; regression in `test_machinery_operator_assignment_requires_current_equipment_authorisation`.



## Machinery operator assignment roster filters — 21 December 2026

**Status:** Implemented; focused local validation pending.

- Extended company-wide operator assignment history filtering with machinery asset and assignment type.
- Asset IDs are validated within the company before filtering; assignment type accepts only the four persisted assignment categories.
- Filters combine with employee and effective-time filters without changing assignment lifecycle or implying attendance.
- No migration required.

**Implementation:** `GET /companies/{company_id}/machinery/operator-assignments`; regression in `test_machinery_operator_assignment_requires_current_equipment_authorisation`.



## Machinery operator assignment supervisor roster filter — 21 December 2026

**Status:** Implemented; focused local validation pending.

- Extended the company-wide operator assignment roster with an optional nominated-supervisor employee filter.
- Supervisor identifiers are validated within the company before query execution; the filter combines with existing operator, asset, assignment-type and effective-time filters.
- The result remains an assignment record and does not prove physical presence or actual direct supervision.
- No migration required.

**Implementation:** GET /companies/{company_id}/machinery/operator-assignments; regression in test_machinery_operator_assignment_requires_current_equipment_authorisation.

## 21 December 2026 — Machinery operator roster machinery-type filter (implementation checkpoint)

- Branch: `feat/machinery-operator-type-roster-filter`; base: `feat/machinery-operator-supervisor-roster-filter`.
- Extended the company-wide operator assignment roster with an optional company-scoped `machinery_type_id` filter. Assignments are selected through their linked asset, allowing a type-wide view across multiple assets.
- The filter composes with operator, nominated supervisor, asset, assignment type and effective-time filters. Unknown or foreign machinery types return HTTP 404. Historical types are not required to remain active for history lookup.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover matching type, non-matching type, unknown type and combined type/assignment-type filtering.
- Updated the shared data model, machinery interface design and operator assignment API documentation.
- No schema change or migration. Local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-type-roster-filter`; base: `feat/machinery-operator-supervisor-roster-filter`.
- Added an optional company-validated machinery type filter to the company-wide operator assignment roster. It composes with existing operator, supervisor, asset, assignment-type and effective-time filters; inactive historical machinery types remain queryable. No migration required.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation` covers matching and non-matching types, unknown/foreign type rejection, and combined filtering.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 9.88s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#234 — Add machinery type filter to operator assignment roster](https://github.com/SPETD-Ltd/camp-operations-manager/pull/234), targeting `feat/machinery-operator-supervisor-roster-filter`; open, draft and unmerged.


## 21 December 2026 — Machinery operator current activity roster filter (validated)

- Branch: `feat/machinery-operator-active-roster-filter`; base: `feat/machinery-operator-type-roster-filter`.
- Added optional `operator_is_active` filtering to the company-wide machinery operator assignment roster. The filter validates the employee against the company and uses the employee's current active/inactive status. It composes with the existing operator, supervisor, asset, machinery-type, assignment-type and effective-time filters. When `include_history=true`, it remains a current employee-status filter and does not imply historical employment status or alter assignment history.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation` verifies inactive and active employee filtering while preserving historical assignment records.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.48s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: [#235 — Add current operator activity filter to machinery roster](https://github.com/SPETD-Ltd/camp-operations-manager/pull/235), targeting `feat/machinery-operator-type-roster-filter`; open, draft and unmerged.


## 21 December 2026 — Machinery operator supervisor current activity roster filter (implementation checkpoint)

- Branch: `feat/machinery-operator-supervisor-activity-filter`; base: `feat/machinery-operator-active-roster-filter`.
- Added optional `supervisor_is_active` filtering to the company-wide machinery operator assignment roster. The filter selects assignments by the nominated supervisor employee's current `is_active` value, is company-scoped through the employee subquery, and composes with existing filters. When historical assignments are included, it still represents current employee status and does not imply historical employment status, physical presence or actual direct supervision.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to verify both inactive and active supervisor filtering.
- Updated API, data-model and interface documentation. No migration required. Local guarded validation pending.


## 21 December 2026 — Machinery operator supervisor current activity roster filter (validated)

- Branch: `feat/machinery-operator-supervisor-activity-filter`; base: `feat/machinery-operator-active-roster-filter`.
- Added optional `supervisor_is_active` filtering to the company-wide machinery operator assignment roster. It selects assignments by the nominated supervisor employee's current `is_active` value, is company-scoped through the employee subquery, and composes with existing filters. When historical assignments are included, it remains a current employee-status filter and does not imply historical employment status, physical presence or actual direct supervision.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation` verifies inactive and active supervisor filtering.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 10.72s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation; target `feat/machinery-operator-active-roster-filter`.


## 21 December 2026 — Machinery operator authorisation provenance roster filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-roster-filters`; base: `feat/machinery-operator-supervisor-activity-filter`.
- Added optional `authorisation_id` and `supervisor_authorisation_id` filters to the company-wide operator assignment roster. Each ID is validated against an authorisation record in the requested company; unknown or foreign IDs return HTTP 404.
- The filters match the exact operator or supervisor authorisation identifier recorded on the assignment. They do not recalculate grant validity or establish attendance or actual supervision.
- Regression covers both positive matches and unknown identifiers. API, data-model and interface documentation updated. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 18.72s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 21 December 2026 — Machinery operator current authorisation-status roster filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-status-roster-filters`; base: `feat/machinery-operator-authorisation-roster-filters`.
- Added `operator_authorisation_status` and `supervisor_authorisation_status` filters to the company-wide assignment roster, restricted to current stored grant statuses `active`, `suspended` and `withdrawn`.
- Regression covers active operator and supervisor grants, no match for suspended status, and HTTP 422 for unsupported status. API, data-model and interface documentation updated. No migration required.
- These filters report current grant status and do not reconstruct historical grant status or independently determine historical assignment validity.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.17s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 21 December 2026 — Machinery operator asset lifecycle roster filter (implementation checkpoint)

- Branch: `feat/machinery-operator-asset-lifecycle-filter`; base: `feat/machinery-operator-authorisation-status-roster-filters`.
- Added optional `asset_lifecycle_status` filtering to the company-wide machinery operator assignment roster, restricted to the existing asset lifecycle values `active`, `retired`, `disposed`, `sold` and `lost`. The filter uses the linked asset's current stored lifecycle status and composes with existing roster/history filters.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with retired/active filtering and rejection of an unsupported value. API, data-model and interface documentation updated. No migration required.
- The lifecycle classification is distinct from operational readiness, availability, repair state and safety restriction. Local guarded validation pending.


## 21 December 2026 — Machinery operator authorisation expiry roster filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-expiry-roster-filters`; base: `feat/machinery-operator-asset-lifecycle-filter`.
- Added `operator_authorisation_expires_on_or_before` and `supervisor_authorisation_expires_on_or_before` date filters to the company-wide operator assignment roster. Each matches the exact recorded linked grant with a non-null current `expiry_date` on or before the supplied date; grants without an expiry date are excluded.
- Regression covers operator and supervisor matches, a date threshold before expiry, and invalid date rejection. The filters expose current stored expiry metadata even for historical assignment results; they do not reconstruct historical validity or change grant status.
- Updated API, data-model and interface documentation. No migration required; the authorisation expiry field and index already exist. Focused local guarded validation pending.


## 21 December 2026 — Machinery operator authorisation-definition roster filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-definition-roster-filters`; base: `feat/machinery-operator-authorisation-expiry-roster-filters`.
- Added `operator_authorisation_definition_id` and `supervisor_authorisation_definition_id` to the company-wide machinery operator assignment roster. Each definition identifier is validated against the requested company and matched through the exact operator or supervisor authorisation grant recorded on the assignment.
- Regression covers positive operator and supervisor matches, a non-matching definition, and HTTP 404 for unknown/foreign definition identifiers. API, data-model and interface documentation updated. No migration required.
- Filters describe recorded grant provenance only; they do not infer hierarchy, validity, attendance or actual supervision. Focused local guarded validation pending.


## 21 December 2026 — Machinery operator authorisation-level roster filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-level-roster-filters`; base: `feat/machinery-operator-authorisation-definition-roster-filters`.
- Added exact-match `operator_authorisation_level` and `supervisor_authorisation_level` filters to the company-wide roster. Values are matched against the respective linked grant's stored `authorisation_level`; no ranking, hierarchy or equivalence is inferred.
- Regression covers operator and supervisor matches, a non-matching level and rejection of an empty value. API, data-model and interface documentation updated. No migration required. Focused local guarded validation pending.


## 21 December 2026 — Machinery operator authorisation-level roster filters (validation checkpoint)

- Branch: `feat/machinery-operator-authorisation-level-roster-filters`; base: `feat/machinery-operator-authorisation-definition-roster-filters`.
- Focused guarded regression: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 10.40s**.
- Database safety check passed: database `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Operator and supervisor level filters are exact matches against their respective linked grants' stored `authorisation_level`; no hierarchy, ranking or equivalence is inferred.


## 21 December 2026 — Machinery operator authorisation expiry-presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-expiry-presence-filters`; base: `feat/machinery-operator-authorisation-level-roster-filters`.
- Added boolean `operator_authorisation_has_expiry` and `supervisor_authorisation_has_expiry` filters. True matches a non-null current expiry date on the exact linked grant; false matches a linked grant with a null expiry date. Missing role-linked grants are excluded rather than classified as grants without expiry.
- Regression covers both true and false values for operator and supervisor roles after setting the test grant's expiry date to null. API, data-model and interface documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-expiry-presence-filters`; base: `feat/machinery-operator-authorisation-level-roster-filters`.
- The company-wide machinery operator assignment roster supports separate `operator_authorisation_has_expiry` and `supervisor_authorisation_has_expiry` boolean filters. They match the exact linked grant's current expiry-date presence; a missing linked grant is not treated as a grant with no expiry. Historical assignment retrieval still uses current stored grant metadata.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 11.83s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-expiry-presence-filters`; base: `feat/machinery-operator-authorisation-level-roster-filters`.
- Added role-specific boolean filters for whether the exact linked operator or supervisor authorisation grant has a current expiry date.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 11.83s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.
- Draft PR: [#243 — Add authorisation expiry-presence filters to machinery operator roster](https://github.com/SPETD-Ltd/camp-operations-manager/pull/243), targeting `feat/machinery-operator-authorisation-level-roster-filters`.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-effective-date-filters`; base: `feat/machinery-operator-authorisation-expiry-presence-filters`.
- Scope: add inclusive `effective_start_date` bounds for the exact operator and nominated-supervisor authorisation grants on the company-wide machinery operator roster. These filters expose current stored grant dates, including for historical assignment results; they do not reconstruct historical grant metadata or independently determine validity.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both roles, inclusive lower/upper bounds and invalid date input. No migration required. Local guarded validation pending.


## 21 December 2026 — Machinery operator authorisation grant-reason filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-filters`; base: `feat/machinery-operator-authorisation-effective-date-filters`.
- Added case-insensitive substring filters `operator_authorisation_reason_contains` and `supervisor_authorisation_reason_contains` against the exact linked grant's current stored `grant_reason`. Whitespace-only values return HTTP 422; SQL wildcard characters are treated literally.
- Regression covers both role-specific matches, case-insensitive matching, a non-match and whitespace-only validation. API and data-model documentation updated. No migration required. Focused local guarded validation pending.

- Focused local validation: `tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` passed (1 passed, 252 deselected in 12.02s). Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 21 December 2026 — Machinery operator authorisation scope-type filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-scope-type-filters`; base: `feat/machinery-operator-authorisation-assessment-filters`.
- Added separate operator and nominated-supervisor exact-match filters for the linked grant's current `scope_type`: activity, equipment_type, site or project.
- Regression covers both role-specific equipment-type matches, a non-matching scope and invalid-value validation. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-scope-type-filters`; base: `feat/machinery-operator-authorisation-assessment-filters`.
- The company-wide machinery operator assignment roster supports exact-match `operator_authorisation_scope_type` and `supervisor_authorisation_scope_type` filters for the exact linked grant's current scope type (activity, equipment_type, site or project).
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.35s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 21 December 2026 — Machinery operator authorisation scope-code filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-scope-code-filters`; base: `feat/machinery-operator-authorisation-scope-type-filters`.
- Added separate exact, case-sensitive `operator_authorisation_scope_code` and `supervisor_authorisation_scope_code` filters (1–100 characters) against the current `scope_code` on the exact linked grant. Scope codes remain company-defined values and are not interpreted or normalized by the roster.
- Regression covers operator and supervisor matches, a non-match and whitespace-only validation. API and data-model documentation updated. No migration required. Focused local guarded validation pending.



## 21 December 2026 — Machinery operator authorisation scope-code filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-scope-code-filters`; base: `feat/machinery-operator-authorisation-scope-type-filters`.
- Added separate operator and nominated-supervisor exact-match filters for the linked grant's current `scope_code`. Leading/trailing whitespace is trimmed; whitespace-only values return HTTP 422.
- Regression covers both role-specific matches, a non-match and blank input. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-scope-code-filters`; base: `feat/machinery-operator-authorisation-scope-type-filters`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor exact-match filters against the current `scope_code` on the exact linked grant. Leading/trailing whitespace is trimmed; whitespace-only values return HTTP 422. Scope codes remain company-defined and are not interpreted by the roster.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 8.06s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 21 December 2026 — Machinery operator authorisation site-scope filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-scope-entity-filters`; base: `feat/machinery-operator-authorisation-scope-code-filters`.
- Added separate `operator_authorisation_site_id` and `supervisor_authorisation_site_id` filters to the company-wide operator assignment roster. Each site identifier is validated within the requested company and matched against the `site_id` stored on the exact linked authorisation grant.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover operator and supervisor matches and unknown-site rejection. API and data-model documentation updated. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.17s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.

- Focused local guarded test: `tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.28s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.


## 21 December 2026 — Machinery operator authorisation project-scope filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-project-scope-filters`; base: `feat/machinery-operator-authorisation-scope-entity-filters`.
- Added separate `operator_authorisation_project_id` and `supervisor_authorisation_project_id` filters to the company-wide operator assignment roster. Each project identifier is validated within the requested company and matched against the `project_id` stored on the exact linked authorisation grant.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover operator and supervisor matches and unknown-project rejection. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-project-scope-filters`; base: `feat/machinery-operator-authorisation-scope-entity-filters`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor project-scope filters, validated against the requested company and matched only against the `project_id` on the exact linked authorisation grant. No project scope is inferred from an assignment or site.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`, including operator and supervisor matches and unknown-project rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.70s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 21 December 2026 — Machinery operator authorisation condition and restriction filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-condition-restriction-filters`; base: `feat/machinery-operator-authorisation-project-scope-filters`.
- Added separate case-insensitive substring filters for the current `conditions` and `restrictions` text on the exact linked operator and nominated-supervisor authorisation grants. Whitespace-only values are rejected; SQL wildcard characters are treated literally. Historical assignment views use current stored grant text and do not imply historical reconstruction or independent validity assessment.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover both role paths, conditions and restrictions matches, a non-match and blank-value rejection. API and data-model documentation updated. No migration required. Focused local guarded validation pending.

### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-condition-restriction-filters`; base: `feat/machinery-operator-authorisation-project-scope-filters`.
- The company-wide machinery operator assignment roster supports separate case-insensitive substring filters for current conditions and restrictions on the exact linked operator and nominated-supervisor authorisation grants. Whitespace-only values are rejected and SQL wildcard characters are treated literally. Historical assignment views use current grant text; no historical reconstruction or independent validity assessment is implied.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, conditions/restrictions matches, a non-match and blank-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 11.28s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 21 December 2026 — Machinery operator authorisation supporting-assessment filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-evidence-filters`; base: `feat/machinery-operator-authorisation-condition-restriction-filters`.
- Added separate `operator_authorisation_assessment_id` and `supervisor_authorisation_assessment_id` UUID filters to the company-wide machinery operator assignment roster. Each identifier must reference a competency assessment belonging to the requested company or the request returns HTTP 404. Matching is against `supporting_assessment_id` on the exact linked grant for that assignment role.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with operator and nominated-supervisor role matching and unknown-assessment rejection. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validation completed

- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q`.
- Result: **1 passed, 252 deselected in 12.61s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: green; validation recorded on the feature branch.


## 21 December 2026 — Machinery operator authorisation assessment outcome filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-outcome-filters`; base: `feat/machinery-operator-authorisation-assessment-evidence-filters`.
- Added exact role-specific filters for the outcome of the competency assessment linked through the current operator or supervisor authorisation grant's `supporting_assessment_id`. Supported outcomes: `demonstrated`, `developing`, `not_demonstrated`, `inconclusive`. Grants without linked assessment evidence do not match. Outcomes remain evidence, not authorisation decisions.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for operator match, supervisor non-match and unmatched outcome. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-assessment-outcome-filters`; base: `feat/machinery-operator-authorisation-assessment-evidence-filters`.
- The company-wide machinery operator assignment roster supports exact role-specific filters for the outcome of the competency assessment linked through the current operator or nominated-supervisor grant's `supporting_assessment_id`. Supported outcomes are `demonstrated`, `developing`, `not_demonstrated` and `inconclusive`. Grants without linked assessment evidence do not match; outcomes remain evidence, not authorisation decisions.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator outcome matching, supervisor outcome matching/non-matching and an unmatched outcome.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 11.36s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.


## 22 December 2026 — Machinery operator authorisation assessment date filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-date-filters`; base: `feat/machinery-operator-authorisation-assessment-outcome-filters`.
- Added separate operator and nominated-supervisor inclusive lower and upper calendar-date filters against `assessed_at` on the exact competency assessment referenced by the linked grant's `supporting_assessment_id`. UTC calendar-day boundaries are used; a supplied lower date later than the upper date for the same role returns HTTP 422. Grants without linked assessments do not match.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` to cover operator lower/upper bounds, supervisor combined bounds, dates outside the assessment day and reversed bounds. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 22 December 2026

- Branch: `feat/machinery-operator-authorisation-assessment-date-filters`; base: `feat/machinery-operator-authorisation-assessment-outcome-filters`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor inclusive lower and upper assessment-date filters against `assessed_at` on the exact competency assessment linked by each grant's `supporting_assessment_id`. UTC calendar-day boundaries are inclusive. Reversed per-role date ranges return HTTP 422; grants without linked assessments do not match.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 25.94s**.
- Database safety check passed: database `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: green; validation recorded on the feature branch.


## 22 December 2026 — Machinery operator authorisation assessment method filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-method-filters`; base: `feat/machinery-operator-authorisation-assessment-date-filters`.
- Added separate exact-match `operator_authorisation_assessment_method` and `supervisor_authorisation_assessment_method` filters. Supported methods match the competency assessment schema: `direct_observation`, `practical_demonstration`, `supervised_operation`, `completed_work_review`, `technical_evaluation`, `formal_examination`, `external_qualification`, `team_leader_feedback` and `management_assessment`.
- Each filter evaluates only the assessment referenced by `supporting_assessment_id` on the exact linked role grant. Grants without linked assessments do not match; assessment method describes evidence collection and is not an authorisation decision.
- Regression covers operator and supervisor matches, a non-match and unsupported-value rejection. API and data-model documentation updated. No migration required. Focused local guarded validation pending.


### Validated feature — 22 December 2026

- Branch: `feat/machinery-operator-authorisation-assessment-method-filters`; base: `feat/machinery-operator-authorisation-assessment-date-filters`.
- The company-wide machinery operator assignment roster supports separate exact-match operator and nominated-supervisor assessment-method filters. Each filter evaluates only the competency assessment referenced by `supporting_assessment_id` on the exact linked role grant. Grants without linked assessments do not match; assessment method describes evidence collection, not an authorisation decision.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator and supervisor method matching, non-matching and unsupported-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.64s**.
- Database safety check passed: database `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: green; validation recorded on the feature branch.


### Validated feature — 22 December 2026

- Branch: `feat/machinery-operator-authorisation-assessment-method-filters`; base: `feat/machinery-operator-authorisation-assessment-date-filters`.
- The company-wide machinery operator assignment roster supports separate exact-match operator and nominated-supervisor assessment-method filters. Each filter evaluates only the competency assessment linked through the exact role grant's `supporting_assessment_id`. Supported values are `direct_observation`, `practical_demonstration`, `supervised_operation`, `completed_work_review`, `technical_evaluation`, `formal_examination`, `external_qualification`, `team_leader_feedback` and `management_assessment`. Assessment method describes evidence collection, not an authorisation decision; grants without linked assessments do not match.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator and supervisor matches, a non-match and unsupported-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.64s**.
- Database safety check passed: database `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: green; validation recorded on the feature branch.


## 22 December 2026 — Machinery operator authorisation assessment level filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-level-filters`; base: `feat/machinery-operator-authorisation-assessment-method-filters`.
- Added separate exact-match operator and nominated-supervisor assessment-level filters against `assessed_level` on the exact competency assessment referenced by each linked grant's `supporting_assessment_id`. Input is trimmed and normalized to uppercase, then compared case-insensitively with the stored assessment level; whitespace-only values return HTTP 422. Grants without linked assessments and assessments without an assessed level do not match.
- Assessment levels remain evidence labels. No level hierarchy or authorisation decision is inferred. Regression covers both role paths, normalization, non-match and blank-value rejection. API and data-model documentation updated. No migration required. Focused guarded validation pending.


- Validation correction: the first focused run failed because existing competency assessment records retain the supplied assessed-level casing. Updated the predicate to compare `upper(assessed_level)` with the normalized filter, preserving exact matching while accepting existing lowercase/mixed-case records. Retest pending.


### Validated feature — 22 December 2026

- Branch: `feat/machinery-operator-authorisation-assessment-level-filters`; base: `feat/machinery-operator-authorisation-assessment-method-filters`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor assessment-level filters. Each performs a case-insensitive exact match against `assessed_level` on the competency assessment linked through the exact role grant's `supporting_assessment_id`. Leading and trailing whitespace is ignored; whitespace-only values return HTTP 422. Assessment levels remain evidence labels and do not establish a hierarchy or authorisation decision.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator and supervisor matching, normalization, non-match and blank-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 253 deselected in 8.46s**.
- Database safety check passed: database `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: green; validation recorded on the feature branch.


## 23 December 2026 — Machinery operator authorisation assessment review-date filters (implementation checkpoint)

- Branch: `feat/machinery-operator-authorisation-assessment-review-date-filters`; base: `feat/machinery-operator-authorisation-assessment-level-filters`.
- Added separate inclusive lower and upper review-date filters for operator and nominated-supervisor assignment authorisation evidence. Each evaluates `next_review_date` on the exact competency assessment referenced by the corresponding linked grant's `supporting_assessment_id`.
- Reversed per-role date ranges return HTTP 422. Assessments without a next review date and grants without a linked assessment do not match. No review date is inferred, and the filters do not schedule reviews, create reminders or determine authorisation validity.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for operator and supervisor inclusive bounds, out-of-range non-matches and reversed-range rejection.
- API and data-model documentation updated. No migration required. Focused guarded local validation pending.


### 23 December 2026: machinery operator authorisation assessment review-date filters validated

- Branch: `feat/machinery-operator-authorisation-assessment-review-date-filters`
- Focused test: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q`
- Result: **1 passed, 252 deselected in 9.12s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- The first run exposed an `UnboundLocalError` because the review-date filter block referenced `stmt` before query initialization. The filter block was moved into the initialized query-filter section; the retest passed.
- Review-date bounds are inclusive and scoped to the supporting assessment linked to the relevant authorisation grant. Reversed ranges return HTTP 422; absent review dates or linked assessments do not match.
- Validation status: **GREEN**. No further retest required.

### 23 December 2026: machinery operator assessment assessor filters validated

- Branch: `feat/machinery-operator-assessment-assessor-filters`; base: `feat/machinery-operator-authorisation-assessment-review-date-filters`.
- Added separate company-wide roster filters for the recorded assessor of the exact operator and nominated-supervisor supporting competency assessments. Assessor identity is resolved through the grant's `supporting_assessment_id`; users must have a membership record in the requested company. Historical inactive memberships remain attributable. No assessment authority hierarchy is implied.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator and supervisor matches and rejection of an unknown/non-member assessor.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.29s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: **GREEN**. No further retest required.



### 23 December 2026: machinery operator assessment assessor username search validated

- Branch: `feat/machinery-operator-assessment-assessor-identity-search`; base: `feat/machinery-operator-assessment-assessor-filters`.
- Added separate operator and nominated-supervisor assessor username substring filters to the company-wide assignment roster. Searches are case-insensitive and resolve the assessor from the competency assessment linked through the exact corresponding authorisation grant. Search is constrained to memberships in the requested company; wildcard characters supplied by the user are escaped and cannot broaden the search. Leading/trailing whitespace is trimmed; whitespace-only values return HTTP 422.
- Only the recorded username is used. Assessor email addresses, inferred hierarchy and authorisation decisions are not exposed or derived. API and data-model documentation updated. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering operator and supervisor matches, case-insensitive substring matching, non-match and blank-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.37s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## Current feature — 23 December 2026

- Branch: `feat/machinery-operator-assessment-assessor-account-status-filters`; base: `feat/machinery-operator-assessment-assessor-identity-search`.
- Scope: add separate boolean current-account-status filters for the recorded assessor on the exact operator and nominated-supervisor supporting competency assessments. Resolve the assessor through the assessment linked by the corresponding grant and constrain the lookup to company membership.
- Historical assignment results continue to report the assessor's current account status; no historical account state is inferred, and existing assessment attribution is preserved.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for active and inactive matches on both operator and supervisor evidence. API and data-model documentation updated. No migration required.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.41s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.

### 23 December 2026: machinery operator assessment assessor account-status filters validated

- Branch: `feat/machinery-operator-assessment-assessor-account-status-filters`; base: `feat/machinery-operator-assessment-assessor-identity-search`.
- Added separate `operator_authorisation_assessment_assessor_is_active` and `supervisor_authorisation_assessment_assessor_is_active` boolean filters to the company-wide machinery operator assignment roster. Each resolves the recorded assessor through the exact supporting competency assessment linked by the corresponding operator or nominated-supervisor authorisation grant, then applies the assessor's current `User.is_active` value within the requested company's membership scope.
- These filters describe current account status, including when viewing historical assignment rows. They do not reconstruct historical account status, change assessment attribution, establish an assessor hierarchy, or affect authorisation decisions. No migration required.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for active and inactive assessor matching on both operator and supervisor evidence. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.34s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.



## 23 December 2026 — Machinery operator assessment assessor membership-status filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-assessor-membership-status-filters`; base: `feat/machinery-operator-assessment-assessor-account-status-filters`.
- Added separate operator and nominated-supervisor boolean filters for the current active status of the company-membership record belonging to the assessor on the exact linked supporting competency assessment.
- Membership status is distinct from the assessor user's account-level active status. The filters describe current membership state, including for historical assignment results, without reconstructing historical state or changing assessment attribution.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, active membership matches and inactive membership non-matches. API and data-model documentation updated. No migration required.

- Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 15.12s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.

### 23 December 2026: machinery operator assessment assessor membership-status filters validated

- Branch: `feat/machinery-operator-assessment-assessor-membership-status-filters`; base: `feat/machinery-operator-assessment-assessor-account-status-filters`.
- The company-wide machinery operator assignment roster supports separate current company-membership active-status filters for the assessor recorded on the exact operator and nominated-supervisor supporting competency assessments. Membership status is distinct from account status and remains a current-state attribute when viewing historical assignment results; no historical state is inferred and assessment attribution is unchanged.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both operator and supervisor membership-status filter paths.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 8.57s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: **GREEN**. No further retest required.



## 23 December 2026 — Machinery operator assessment competency-definition filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-competency-definition-filters`; base: `feat/machinery-operator-assessment-assessor-membership-status-filters`.
- Added separate operator and nominated-supervisor competency-definition UUID filters for the supporting assessment linked through each role's exact authorisation grant. The competency definition must belong to the requested company or the request returns HTTP 404. Grants without linked assessments do not match.
- The filters identify the competency category recorded on the evidence. They do not infer competency equivalence, assessment hierarchy or authorisation validity.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, a valid non-matching competency definition and an unknown definition. API and data-model documentation updated. No migration required.
- Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` passed: `1 passed, 252 deselected in 17.57s`; database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.

## 23 December 2026 — Machinery operator assessment competency-definition filters validated

- Branch: `feat/machinery-operator-assessment-competency-definition-filters`; base: `feat/machinery-operator-assessment-assessor-membership-status-filters`.
- Added separate operator and nominated-supervisor competency-definition UUID filters for the supporting assessment linked through each role's exact authorisation grant. The definition must belong to the requested company or the request returns HTTP 404. Grants without linked assessments do not match.
- Filters identify the competency category recorded on the evidence; they do not infer competency equivalence, assessment hierarchy or authorisation validity.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, a valid non-matching definition and an unknown definition. API and data-model documentation updated. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.79s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.



## 23 December 2026 — Machinery operator assessment competency-definition code filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-competency-definition-code-filters`; base: `feat/machinery-operator-assessment-competency-definition-filters`.
- Added separate exact-match filters for the competency-definition code recorded on the supporting assessment linked through the operator or nominated-supervisor authorisation grant. Matching is case-sensitive and company-scoped; surrounding whitespace is trimmed and blank values are rejected.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, whitespace trimming, non-matching codes and blank input. API and data-model documentation updated. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 20.00s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


### 23 December 2026: machinery operator assessment competency-definition code filters validated

- Branch: `feat/machinery-operator-assessment-competency-definition-code-filters`; base: `feat/machinery-operator-assessment-competency-definition-filters`.
- The company-wide machinery operator assignment roster supports separate exact-match operator and nominated-supervisor competency-definition code filters against the definition linked through each exact role grant's supporting assessment. Matching is case-sensitive and company-scoped; surrounding whitespace is trimmed and whitespace-only values return HTTP 422. Grants without linked assessments do not match.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, whitespace trimming, non-matching codes and blank-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 8.82s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator assessment findings search filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-findings-search`; base: `feat/machinery-operator-assessment-competency-definition-code-filters`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `findings` field on the exact competency assessment linked through each role's authorisation grant.
- Leading/trailing whitespace is trimmed; whitespace-only values return HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matching, non-match, literal wildcard handling and blank-value rejection.
- API and data-model documentation updated. No migration required. Focused guarded local validation pending.


### 23 December 2026: machinery operator assessment findings search filters validated

- Branch: `feat/machinery-operator-assessment-findings-search`; base: `feat/machinery-operator-assessment-competency-definition-code-filters`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `findings` text on the exact supporting competency assessment linked by each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only input returns HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, case-insensitive matching, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.58s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator assessment observed-conditions search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-observed-conditions-search`; base: `feat/machinery-operator-assessment-findings-search`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `observed_conditions` field on the exact competency assessment linked through each role's authorisation grant.
- Leading/trailing whitespace is trimmed; whitespace-only values return HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matching, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


### 23 December 2026: machinery operator assessment observed-conditions search validated

- Branch: `feat/machinery-operator-assessment-observed-conditions-search`; base: `feat/machinery-operator-assessment-findings-search`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `observed_conditions` text on the exact supporting competency assessment linked by each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only input returns HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, case-insensitive matching, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.61s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator assessment competency-category filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-competency-category-filters`; base: `feat/machinery-operator-assessment-observed-conditions-search`.
- Added separate operator and nominated-supervisor exact-match filters for the competency definition `category_code` recorded on the exact supporting assessment linked through each role's authorisation grant.
- Matching is case-insensitive; surrounding whitespace is trimmed and whitespace-only values return HTTP 422. Grants without linked supporting assessments do not match. No migration required.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case normalization, non-match and blank-value rejection. API and data-model documentation updated.
- Focused guarded local validation pending.


### Machinery operator assessment competency category filters

- Added role-specific operator and supervisor roster filters for the `category_code` of the exact competency definition referenced by each authorisation grant's supporting assessment. Matching is company-scoped and case-insensitive after trimming; whitespace-only input is rejected with HTTP 422. Grants without a linked supporting assessment do not match. No migration.
- Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` returned **1 passed, 252 deselected in 14.38s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: green; draft PR stacked on `feat/machinery-operator-assessment-observed-conditions-search`.


### Machinery operator assessment competency definition name search

- Added role-specific operator and supervisor roster substring filters for the competency definition name on the exact supporting assessment linked to each authorisation grant. Matching is company-scoped, case-insensitive, whitespace-trimmed, and SQL wildcard characters are escaped; whitespace-only input returns HTTP 422. Grants without linked supporting assessments do not match. No migration.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 16.07s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


### 23 December 2026: machinery operator assessment competency definition name search validated

- Branch: `feat/machinery-operator-assessment-competency-definition-name-search`; base: `feat/machinery-operator-assessment-competency-category-filters`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the competency definition name on the exact supporting assessment linked through each role's authorisation grant. Matching is company-scoped; surrounding whitespace is trimmed, SQL wildcard characters are escaped, and whitespace-only input returns HTTP 422. Grants without linked supporting assessments do not match. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, including a positive operator name-search match, non-match and blank-value rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.54s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator assessment competency-definition status filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-competency-definition-status-filters`; base: `feat/machinery-operator-assessment-competency-definition-name-search`.
- Added separate operator and nominated-supervisor boolean filters for the current `is_active` status of the competency definition referenced by the exact supporting assessment linked through each role's authorisation grant.
- The filters report current competency-catalogue status, including for historical assignment rows. They do not reconstruct historical catalogue status, infer competency equivalence or competence, or alter authorisation validity. Grants without linked supporting assessments do not match. No migration required.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` to cover active and inactive status for both role paths.
- Focused guarded local validation pending.


### 23 December 2026: machinery operator assessment competency-definition status filters validated

- Branch: `feat/machinery-operator-assessment-competency-definition-status-filters`; base: `feat/machinery-operator-assessment-competency-definition-name-search`.
- Added separate operator and nominated-supervisor boolean filters for the current `is_active` status of the competency definition referenced by the exact supporting assessment linked through each role's authorisation grant. These filters report current catalogue status, including for historical assignment rows; they do not reconstruct historical status, infer competency equivalence or competence, or alter authorisation validity. Grants without linked supporting assessments do not match. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering active and inactive competency-definition status for both operator and supervisor evidence paths.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.65s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment limitations search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-limitations-search`; base: `feat/machinery-operator-assessment-competency-definition-status-filters`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `limitations` field on the exact supporting competency assessment linked through each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only values return HTTP 422; SQL wildcard characters are treated literally. Grants without linked supporting assessments do not match.
- The filters locate recorded assessment limitations only. They do not independently determine operational restrictions, competence or authorisation validity. No migration required.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection.
- API and data-model documentation updated. Focused guarded local validation pending.


### 23 December 2026: machinery operator supporting-assessment limitations search validated

- Branch: `feat/machinery-operator-assessment-limitations-search`; base: `feat/machinery-operator-assessment-competency-definition-status-filters`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.41s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment recommended-development search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-development-search`; base: `feat/machinery-operator-assessment-limitations-search`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `recommended_development` field on the exact supporting competency assessment linked through each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only values return HTTP 422; SQL wildcard characters are treated literally. Grants without linked supporting assessments do not match.
- The filters locate recorded development recommendations only. They do not establish competence or authorisation validity. No migration required.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection.
- API and data-model documentation updated. Focused guarded local validation pending.


### 23 December 2026: machinery operator supporting-assessment recommended-development search validated

- Branch: `feat/machinery-operator-assessment-development-search`; base: `feat/machinery-operator-assessment-limitations-search`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `recommended_development` text on the exact supporting competency assessment linked by each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only input returns HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match. These filters locate recorded development recommendations only; they do not establish competence or authorisation validity. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.81s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment follow-up-action search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-follow-up-search`; base: `feat/machinery-operator-assessment-development-search`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `follow_up_action` field on the exact supporting competency assessment linked through each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only values return HTTP 422; SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match.
- The filters locate recorded follow-up actions only. They do not establish that an action was completed, establish competence, or alter authorisation validity.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


### 23 December 2026: machinery operator supporting-assessment follow-up-action search validated

- Branch: `feat/machinery-operator-assessment-follow-up-search`; base: `feat/machinery-operator-assessment-development-search`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `follow_up_action` text on the exact supporting competency assessment linked by each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only input returns HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match. The filters locate recorded follow-up actions only; they do not establish completion, competence or authorisation validity. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 14.89s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment evidence-summary search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-evidence-summary-search`; base: `feat/machinery-operator-assessment-follow-up-search`.
- Added separate operator and nominated-supervisor case-insensitive substring filters for the `evidence_summary` field on the exact supporting competency assessment linked through each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only values return HTTP 422; SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match.
- The filters locate recorded evidence summaries only. They do not determine evidence sufficiency, competence or authorisation validity. Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


### 23 December 2026: machinery operator supporting-assessment evidence-summary search validated

- Branch: `feat/machinery-operator-assessment-evidence-summary-search`; base: `feat/machinery-operator-assessment-follow-up-search`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor case-insensitive substring filters against the `evidence_summary` text on the exact supporting competency assessment linked by each role's authorisation grant.
- Surrounding whitespace is trimmed; whitespace-only input returns HTTP 422. SQL wildcard characters are escaped and treated literally. Grants without linked supporting assessments do not match. The filters locate recorded evidence summaries only; they do not determine evidence sufficiency, competence or authorisation validity. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering both role paths, case-insensitive matches, non-match, literal wildcard handling and blank-value rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 15.27s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment predecessor filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-predecessor-filters`; base: `feat/machinery-operator-assessment-evidence-summary-search`.
- Added separate operator and nominated-supervisor exact UUID filters for the `previous_assessment_id` recorded on the current supporting competency assessment linked through each role's exact authorisation grant.
- The supplied predecessor must exist within the requested company; unknown or cross-company IDs return HTTP 404. Query matching is company-scoped and follows the stored assessment-history link only. It does not infer assessment equivalence, supersession, competence or authorisation validity.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` with a linked predecessor, positive operator match, supervisor non-match and unknown-ID rejection. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


### 23 December 2026: machinery operator supporting-assessment predecessor filters validated

- Branch: `feat/machinery-operator-assessment-predecessor-filters`; base: `feat/machinery-operator-assessment-evidence-summary-search`.
- The company-wide machinery operator assignment roster supports separate operator and nominated-supervisor exact UUID filters against the `previous_assessment_id` recorded on the exact supporting competency assessment linked by each role's authorisation grant.
- The supplied predecessor must exist within the requested company; unknown or cross-company IDs return HTTP 404. Matching is company-scoped and follows the stored assessment-history link only. It does not infer assessment equivalence, supersession, competence or authorisation validity. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation`, covering a linked predecessor, positive operator match, supervisor non-match and unknown-ID rejection. API and data-model documentation updated.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 13.78s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery operator supporting-assessment predecessor-presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-predecessor-presence-filters`; base: `feat/machinery-operator-assessment-predecessor-filters`.
- Added separate operator and nominated-supervisor boolean roster filters indicating whether the exact supporting competency assessment linked through the corresponding authorisation grant has a recorded `previous_assessment_id`.
- `true` selects assessments with a predecessor; `false` selects assessments without one. Grants without a linked supporting assessment do not match either value.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for both role paths. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


## 23 December 2026 — Machinery operator competency-definition description search (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-competency-description-search`; base: `feat/machinery-operator-assessment-predecessor-presence-filters`.
- Added role-specific case-insensitive literal substring filters against the description of the competency definition attached to the exact linked supporting assessment.
- Filters remain company-scoped, trim surrounding whitespace, reject blank input with HTTP 422, and escape SQL wildcard characters. Missing supporting assessments do not match.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` for operator and supervisor paths. API and data-model documentation updated. No migration required.
- Focused guarded local validation pending.


## 23 December 2026: Machinery operator assessment competency-definition description search

- Added role-specific, case-insensitive literal substring filters for the competency-definition description linked through the operator or supervisor authorisation's exact supporting assessment.
- Preserved company scoping, trimmed input, rejected whitespace-only values, and escaped SQL LIKE wildcard characters so searches remain literal.
- Extended the machinery operator assignment regression to cover matching operator and supervisor paths and blank-input validation.
- Updated the machinery operator assignment API documentation and machinery data model documentation. No migration required.
- Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` passed: **1 passed, 252 deselected in 14.11s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Draft PR: pending.


## 23 December 2026: Machinery operator assessment review-date presence filters

- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `next_review_date`.
- The filters join through the corresponding authorisation grant and its exact `supporting_assessment_id`, preserving company scoping. Grants without a linked supporting assessment match neither value.
- Extended the machinery operator assignment API regression to verify both role-specific paths for true and false values, including changing the recorded assessment review date from present to null.
- Updated the machinery operator assignment API documentation and machinery data model documentation. No migration required.
- Local focused validation pending.


- Focused local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` passed: **1 passed, 252 deselected in 15.58s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.


## 23 December 2026: Machinery operator assessment follow-up-action presence filters

- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `follow_up_action`.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without a linked supporting assessment match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, including changing the recorded action to null.
- Updated API and data-model documentation. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 16.44s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. Draft PR #276 created against `feat/machinery-operator-assessment-review-date-presence-filters`. No further retest required.



## 23 December 2026: Machinery operator assessment limitations presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-limitations-presence`; base: `feat/machinery-operator-assessment-follow-up-action-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `limitations` value.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, including changing the recorded limitations value to null.
- Updated API and data-model documentation. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.05s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.

- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 17.05s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.

## 23 December 2026: Machinery operator assessment evidence-summary presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-evidence-summary-presence`; base: `feat/machinery-operator-assessment-limitations-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `evidence_summary`.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, including changing the recorded evidence summary to null.
- Updated API and data-model documentation. No migration required.
- Focused local validation pending.


## 23 December 2026: Machinery operator assessment recommended-development presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-recommended-development-presence`; base: `feat/machinery-operator-assessment-evidence-summary-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `recommended_development` value.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, then set the operator assessment's recommended-development value to null and verify both outcomes again.
- Updated API and data-model documentation. No migration required.
- Focused local validation pending.


## 23 December 2026: Machinery operator assessment recommended-development presence filters

- Branch: `feat/machinery-operator-assessment-recommended-development-presence`; base: `feat/machinery-operator-assessment-evidence-summary-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `recommended_development` value.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, then set the operator assessment's recommended-development value to null and verify both outcomes again.
- Updated API and data-model documentation. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 16.89s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. Draft PR [#279](https://github.com/SPETD-Ltd/camp-operations-manager/pull/279) created against `feat/machinery-operator-assessment-evidence-summary-presence`. No further retest required.


## 23 December 2026: Machinery operator assessment observed-conditions presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-observed-conditions-presence`; base: `feat/machinery-operator-assessment-recommended-development-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `observed_conditions` value.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, then set the supporting assessment's observed-conditions value to null and verify both outcomes again.
- Updated API and data-model documentation. No migration required.
- Focused local validation pending.

- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 16.32s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026: Machinery operator assessment findings presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assessment-findings-presence`; base: `feat/machinery-operator-assessment-observed-conditions-presence`.
- Added separate operator and nominated-supervisor boolean roster filters for whether the exact role-specific supporting competency assessment has a non-null `findings` value.
- Filters join through the corresponding authorisation grant and exact `supporting_assessment_id`, preserving company scoping. Grants without linked supporting assessments match neither value.
- Extended the focused machinery operator assignment regression to verify true and false for both role-specific filters, including changing the supporting assessment's findings value to null.
- Restored the fixture's assessed level before the later assessment-level assertions so the earlier presence-filter nullability check cannot contaminate that independent regression.
- Updated API and data-model documentation. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 18.05s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026: Machinery operator assessment overdue-review filters (implementation checkpoint)

- Branch: feat/machinery-operator-assessment-overdue-review-filters; base: feat/machinery-operator-assessment-findings-presence.
- Added separate operator and nominated-supervisor boolean filters for whether the exact supporting competency assessment's next_review_date is overdue.
- Overdue means the recorded date is earlier than the current server date. False selects linked assessments with no review date or a date today or later; grants without a linked supporting assessment match neither value.
- Extended the focused machinery operator assignment regression to cover both role paths for overdue and not-overdue assessments, restoring the fixture date before subsequent assertions.
- Updated API implementation and machinery data-model documentation. No migration required.
- Focused local validation pending.


## 23 December 2026: Machinery operator assignment audit filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-audit-filters`; base: `feat/machinery-operator-assessment-overdue-review-filters`.
- Added company-wide roster filters for the recorded assignment creator and inclusive UTC creation-date bounds.
- Creator IDs are validated against company membership. Creation dates filter the assignment record's `created_at`, not its operational start/end timestamps.
- Extended the focused operator assignment regression for matching, inclusive date bounds, unknown creator and reversed date range cases.
- Updated API implementation, machinery data-model documentation and development handover. No migration required.
- Focused local guarded validation pending.


## 23 December 2026: Machinery operator assignment creator username filter (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-creator-username-filter`; base: `feat/machinery-operator-assignment-audit-filters`.
- Added a case-insensitive substring filter for the recorded assignment creator username on the company-wide operator assignment roster.
- Creator matching is limited to users with a membership in the requested company. The filter does not expose account details from unrelated memberships or imply who physically carried out the assignment.
- Extended the focused operator assignment regression for case-insensitive matching and a no-match result.
- Updated API and machinery data-model documentation. No migration required.
- Focused guarded local validation pending.


## 23 December 2026: Machinery operator assignment creator status filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-creator-status-filters`; base: `feat/machinery-operator-assignment-creator-username-filter`.
- Added independent filters for the recorded assignment creator account active status and company-membership active status.
- When both filters are supplied, both must match the creator membership within the requested company. The filters intentionally report current account and membership states, not historical snapshots.
- Extended the focused operator assignment regression for active creator matching and inactive no-match cases.
- Updated API and machinery data-model documentation. No migration required.
- Focused guarded local validation pending.


## 23 December 2026: Machinery operator assignment end-date filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-end-date-filters`; base: `feat/machinery-operator-assignment-creator-status-filters`.
- Added a boolean roster filter for whether an assignment has a recorded end timestamp, plus inclusive UTC calendar-date bounds for the recorded `end_at` timestamp.
- The end-date filters are independent of effective-period overlap filtering and do not infer why an assignment ended.
- Extended the focused machinery operator assignment regression for ended/not-ended results, matching inclusive end-date bounds and rejection of a reversed date range.
- Updated API and machinery data-model documentation. No migration required.
- Focused guarded local validation pending.

### Machinery operator assignment end-date filters
- Added company-wide operator assignment roster filters for recorded end-date presence and inclusive UTC end-date bounds.
- Reversed end-date ranges are rejected with HTTP 422. These filters do not alter effective-period overlap semantics or infer the reason an assignment ended.
- Focused regression: `machinery_operator_assignment_requires_current_equipment_authorisation` passed (1 passed, 252 deselected) on 23 December 2026.
- No database migration required.

### Machinery operator assignment supervisor-presence filter
- Added the company-wide roster `has_supervisor` boolean filter for whether an assignment records a nominated supervisor.
- The filter reports the presence or absence of the recorded supervisor identifier only; it does not establish physical presence or actual supervision.
- Focused regression: `machinery_operator_assignment_requires_current_equipment_authorisation` passed (1 passed, 252 deselected) on 23 December 2026.
- No database migration required.


## 23 December 2026: Machinery operator assignment supervisor-authorisation presence filter

- Branch: `feat/machinery-operator-assignment-supervisor-authorisation-presence-filter`; base: `feat/machinery-operator-assignment-supervisor-presence-filter`.
- Added the company-wide roster `has_supervisor_authorisation` boolean filter for whether an assignment records a supervisor authorisation identifier. True selects recorded identifiers; false selects null identifiers.
- Kept this distinct from `has_supervisor`, which reports whether a nominated supervisor employee is recorded. Neither filter establishes authorisation validity, competency, attendance or actual supervision.
- Extended the focused machinery operator assignment regression for the recorded/null cases. Updated API and machinery data-model documentation. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 19.80s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026: Machinery operator assignment authorisation expiry-status filters

- Branch: `feat/machinery-operator-assignment-authorisation-expiry-status-filters`; base: `feat/machinery-operator-assignment-supervisor-authorisation-presence-filter`.
- Added independent company-wide roster filters for whether the linked operator or supervisor authorisation grant is expired, and whether each grant has an expiry date.
- Expiry is determined from the linked grant's recorded expiry date against the server calendar date. A grant expiring today is not expired; when filtering for not expired, grants without an expiry date are included. These filters do not override grant status or independently determine operational eligibility.
- Extended the focused machinery operator assignment regression for expired, non-expired, boundary-date and no-expiry cases. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 15.54s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026: Machinery operator assignment authorisation expiry date-range filters

- Branch: `feat/machinery-operator-assignment-authorisation-expiry-date-range-filters`; base: `feat/machinery-operator-assignment-authorisation-expiry-status-filters`.
- Added inclusive lower-bound filters for the linked operator and supervisor authorisation expiry dates, complementing the existing upper-bound filters.
- Reversed lower/upper date ranges return HTTP 422. Grants without expiry dates do not match date-bound filters. No schema or migration change is required.
- Extended the focused regression for both lower-bound filters and reversed-range rejection; updated machinery data-model documentation.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 20.44s**.
- Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 23 December 2026 — Machinery authorisation grant creation-date roster filters

- Branch: `feat/machinery-operator-assignment-authorisation-grant-created-date-filters`; base: `feat/machinery-operator-assignment-authorisation-expiry-date-range-filters`.
- Added company-wide operator and supervisor authorisation grant creation-date lower/upper bounds. Filters use inclusive UTC calendar-date boundaries against the linked grant record's `created_at` timestamp; they describe grant-record creation, not effective or approval dates. Reversed ranges return HTTP 422. No migration required.
- Regression: `machinery_operator_assignment_requires_current_equipment_authorisation` covers both role-specific inclusive date ranges and reversed-range rejection.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 17.58s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-operator-assignment-authorisation-expiry-date-range-filters`.


## 23 December 2026 — Machinery operator authorisation grantor roster filters

- Branch: `feat/machinery-operator-assignment-authorisation-grantor-filters`; base: `feat/machinery-operator-assignment-authorisation-grant-created-date-filters`.
- Scope: add separate exact-match grantor user filters for the linked operator and supervisor authorisation grants on the company-wide machinery assignment roster. Grantor users are validated through company membership; unknown or foreign-company users return HTTP 404. The filters report recorded grant attribution only and do not infer assessment, physical supervision or work performance.
- Regression extends `machinery_operator_assignment_requires_current_equipment_authorisation` with operator and supervisor grantor matches and non-member grantor rejection. No migration required. The expiry-date portion of the regression now uses the server calendar date independently of UTC effective-date setup, avoiding a Honiara/UTC midnight boundary failure.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 16.20s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.

## 25 December 2026 — Machinery operator authorisation grant-reason presence filters (implementation checkpoint)

- Branch: `feat/machinery-operator-assignment-authorisation-grant-reason-presence-filters`; base: `feat/machinery-operator-assignment-authorisation-grantor-filters`.
- Added separate operator and supervisor boolean filters for whether the exact linked authorisation grant contains a non-whitespace `grant_reason`.
- True matches non-whitespace rationale. False matches null, empty or whitespace-only rationale, although the existing database check constraint prevents creating such grants through normal writes; the regression therefore confirms false returns no rows for valid linked grants. Assignments without the corresponding linked grant do not match either value.
- Extended the focused machinery operator assignment regression for both role paths and both boolean outcomes. Updated the machinery data model. No migration required.
- Focused local guarded validation pending.


## 25 December 2026 — Safety incident register persistence foundation

- Branch: `feat/safety-incident-record-foundation`; migration: `7c2e9a4b6d10`.
- Added company-scoped incident records and a database-enforced append-only incident event timeline.
- Added company-matched foreign keys for reporters, assignees, machinery, projects, project locations and recording memberships; constrained severity, status, factual text and resolution evidence.
- Kept clinical medical records outside the operational incident register.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **1 passed in 9.05s**. Database safety check passed for `camp_operations_test`, `campops_test`, `127.0.0.1:5433`.
- Status: **GREEN**. API and permission implementation are subsequent work.


## 25 December 2026 — Safety incident register API (implementation checkpoint)

- Branch: `feat/safety-incident-register-api`; base: `feat/safety-incident-record-foundation`.
- Added company-scoped incident list, creation, detail and ordered event-timeline endpoints.
- Added distinct read/manage permissions, company validation for linked employee/machinery/project/location records, timezone validation and atomic creation of the initial report event.
- Added focused API regression for create/list/detail/timeline behaviour and added the required test permission grants.
- Updated DM-008 with the implemented API boundary.
- Focused guarded local validation pending.


## 25 December 2026 — Safety incident lifecycle transition guards (implementation checkpoint)

- Branch: `feat/safety-incident-lifecycle-transitions`; base: `feat/safety-incident-register-api`.
- Added an explicit lifecycle transition graph, row locking against concurrent transitions, immutable timeline events and audit entries.
- Resolution requires resolution notes; closure is only permitted from resolved; closed is terminal. Invalid transitions return HTTP 409.
- Added focused API regression covering rejected skipped transition and the complete permitted progression.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.41s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 25 December 2026 — Safety incident assignment history (implementation checkpoint)

- Branch: `feat/safety-incident-assignment-history`; base: `feat/safety-incident-lifecycle-transitions` (draft PR #295).
- Added a guarded assignment/transfer/unassignment endpoint for open incidents. Each change stores the previous and new responsible employee IDs in the immutable timeline using company-matched foreign keys.
- Assignment changes are row-locked and audited; resolved/closed incidents, duplicate assignments, cross-company employees and pre-report timestamps are rejected. Assignment does not implicitly change lifecycle status.
- Added focused API regression for initial assignment, transfer, timeline attribution and duplicate rejection.
- Migration: `4d8a1c6f2b90`.
- **Validation:** `APP_ENV=development alembic upgrade heads` applied the migration; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.29s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 25 December 2026 — Safety incident documentary evidence linkage (GREEN)

- Branch: `feat/safety-incident-evidence-linkage`; base: `feat/safety-incident-assignment-history`.
- Managed document attachment linkage is company-scoped and permission-gated. Verified evidence linking and detaching are recorded in the immutable incident timeline.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.17s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required.

## 25 December 2026 — Safety incident corrective action register (GREEN)

- Branch: `feat/safety-incident-corrective-actions`; base: `feat/safety-incident-evidence-linkage`.
- Added a company-scoped corrective action register with responsible employee, due timestamp, factual description and guarded lifecycle. Completion requires timestamped evidence; terminal actions cannot be reopened or overwritten.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.08s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.

## 25 December 2026 — Safety incident investigation findings (GREEN)

- Branch: `feat/safety-incident-investigation-findings`; base: `feat/safety-incident-corrective-actions`.
- Added immutable, company-scoped investigation findings with explicit evidence classifications, recorder attribution, chronology guards and incident timeline events.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.41s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.

## 25 December 2026 — Safety incident finding review history (GREEN)

- Branch: `feat/safety-incident-finding-review-history`; base: `feat/safety-incident-investigation-findings` (draft PR #300).
- Added append-only, company-scoped review assessments for individual investigation findings. Outcomes distinguish corroborated, disputed, not substantiated, requires follow-up and not relevant.
- Reviews retain reviewer attribution, timestamp and explanatory notes. Multiple reviews remain visible as history rather than overwriting earlier assessments.
- Added guarded create/list APIs, incident/finding scope checks, investigation-state and chronology validation, audit attribution and timeline events.
- Database-level update/delete protection; focused regression covers review creation/listing, attribution, chronology and append-only behaviour.
- Migration: `8c5e2a7d1b40`, down revision `7b4c1d9e2a60`.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.02s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 25 December 2026 — Safety incident finding supersession history (implementation checkpoint)

- Branch: `feat/safety-incident-finding-supersession-history`; base: `feat/safety-incident-finding-review-history`.
- Added explicit append-only links allowing a later investigation finding to supersede an earlier finding without changing either record. Each supersession retains a reason, timestamp and company-member attribution.
- Company/incident scope is enforced by composite foreign keys. Each finding can be superseded once and each replacement finding can be used once. Active-investigation and chronology guards apply; the incident timeline and audit log record the supersession.
- Migration: `9d2f6a1c4e80`, down revision `8c5e2a7d1b40`. **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` returned **4 passed in 9.21s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. Status: **GREEN**.


## 25 December 2026 — Formal safety incident investigation conclusions (GREEN)

- Branch: `feat/safety-incident-investigation-conclusions`; base: `feat/safety-incident-finding-supersession-history` (draft PR #303).
- Added one immutable formal conclusion per incident, with controlled substantiation classification, factual summary, evidential basis and explicit limitations. Company/member scope, active-investigation and chronology guards apply.
- Added create/read API, audit and incident timeline events, append-only database protection, and migration `a4c8e2d6f190`.
- A conclusion remains distinct from resolution/closure and does not determine negligence, misconduct or disciplinary responsibility.
- **Validation:** `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q` — **4 passed in 9.53s**. Database safety check passed: `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Status: **GREEN**. No further retest required.


## 25 December 2026 — Corrective action effectiveness verification (implementation checkpoint)

- Branch: `feat/safety-incident-corrective-action-effectiveness-verification`; base: `feat/safety-incident-investigation-conclusions`.
- Added append-only independent effectiveness assessments for completed corrective actions, with outcomes `effective`, `ineffective` and `requires_follow_up`, explanatory notes, verifier employee and recording-member attribution.
- Verification requires an active company employee other than the assigned action owner, occurs strictly after completion and respects incident timeline chronology. Multiple assessments preserve the full verification history; they do not rewrite completion evidence or automatically resolve the incident.
- Added company/incident/action composite scope constraints, audit and timeline events, read/create APIs, database mutation protection and focused regression coverage.
- Migration: `b6d9e2f4a810`, down revision `a4c8e2d6f190`.
- Focused guarded validation pending.


## 25 December 2026 — Corrective action effectiveness verification (GREEN)

- Branch: `feat/safety-incident-corrective-action-effectiveness-verification`; base: `feat/safety-incident-investigation-conclusions`; draft PR #304.
- Focused validation: `APP_ENV=development alembic upgrade heads && APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -q`.
- Result: **4 passed in 9.10s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Green checkpoint accepted. No retest required.


## 25 December 2026 — Corrective action assignment history (GREEN)

- Branch: `feat/safety-incident-corrective-action-assignment-history`; base: `feat/safety-incident-corrective-action-effectiveness-verification`; draft PR #305.
- Added controlled reassignment and clearing of open/in-progress corrective action assignees, preserving immutable previous/new employee history with timestamp and details.
- Active same-company employee validation, company/action/incident scope constraints, chronology guard, incident timeline and audit events; terminal actions and resolved/closed incidents cannot be reassigned.
- Migration: `c8e4a1d7b290`, down revision `b6d9e2f4a810`.
- Focused guarded validation: `APP_ENV=development alembic upgrade heads && APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_corrective_action_reassignment_is_scoped_and_append_only -q`.
- Result: **1 passed, 11 deselected in 6.01s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Corrected a literal escaped-newline syntax defect in the API import block during validation; final focused test is green.


## 25 December 2026 — Corrective action due-date revision history

- Added controlled due-date revisions for open and in-progress safety incident corrective actions.
- Each revision preserves the previous and new due timestamps, revision timestamp, mandatory reason and recording member in an append-only, company/action/incident-scoped history.
- The current due date, revision row, incident timeline event and audit event are committed atomically.
- Resolved/closed incidents, completed/cancelled actions, unchanged due dates and out-of-chronology revisions are rejected.
- Added focused regression coverage for successful revision, current due-date update, duplicate rejection, history listing and database-enforced append-only protection.
- Migration: `d3a7c9e1b520` (down revision `c8e4a1d7b290`).
- Validation: awaiting focused local test.


## 25 December 2026 — Corrective action due-date revision history validated

- Focused guarded local test: `tests/test_safety_incidents.py -k safety_incident_corrective_action_due_date_revisions_are_scoped_and_append_only -q`.
- Result: **1 passed, 12 deselected in 6.62s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- The timezone-normalized assertions and dependent-record cleanup were corrected before this successful run.
- Migration `d3a7c9e1b520` is applied locally; feature branch head: `8659059354518982687433c685cdb6a00dedd4c9`.
- Draft PR #306 remains open and unmerged, based on `feat/safety-incident-corrective-action-assignment-history`.


## 25 December 2026 — Overdue safety corrective action register implementation

- Added a company-wide read-only register for overdue corrective actions across unresolved safety incidents.
- Includes only open/in-progress actions with due timestamps earlier than the assessment time; excludes resolved/closed incidents and terminal actions.
- Supports a timezone-aware reproducible `as_of` timestamp, deterministic due-date ordering and bounded pagination. Defaults to current UTC time.
- Does not mutate action/incident records or send notifications; notification delivery remains a separate communications workflow.
- Added focused coverage for overdue versus future actions and rejection of timezone-naive assessment timestamps.
- No migration required. Focused local validation pending.


## 25 December 2026 — Overdue safety corrective action register validated

- Focused guarded local test: `tests/test_safety_incidents.py -k safety_incident_overdue_corrective_action_register_is_scoped_and_excludes_terminal_records -q`.
- Result: **1 passed, 13 deselected in 6.95s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Green checkpoint accepted; no retest required.


## 25 December 2026 — Corrective action cancellation reason implementation

- Require a specific cancellation reason when a safety corrective action is cancelled.
- Preserve the reason on the terminal action record and include it in the incident timeline and audit event.
- Enforce cancellation evidence with a database check constraint; existing historical cancellations receive an explicit legacy marker during migration rather than an invented reason.
- Added focused API regression coverage for missing reason rejection, reason preservation, timeline traceability and terminal-state enforcement.
- Focused local validation pending.

## 25 December 2026 — Corrective action cancellation reason validated (GREEN)

- Focused guarded local validation: `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_corrective_action_cancellation_requires_and_preserves_reason -q`.
- Result: **1 passed, 14 deselected in 6.85s**.
- Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Migration `e4b7c9d2a610` applied successfully. Draft PR #308 remains open and unmerged.
- Green checkpoint accepted; no retest required.


## 25 December 2026 — Corrective action completion attribution (implementation checkpoint)

- Require an explicitly identified completing employee when a corrective action is marked completed.
- Validate that the completing employee is active and belongs to the incident's company; keep the completing employee distinct from the assigned employee and the recording company member.
- Preserve completion attribution on the action and in the incident timeline and audit record.
- Historical completed actions remain readable with null attribution because their original completing employee may not have been captured.
- Add focused regression coverage for missing and inactive employee rejection and successful attribution.
- Migration: `f2a8c4d1e690`, down revision `e4b7c9d2a610`.
- Focused local validation pending.


## 25 December 2026 — Corrective action completion attribution validated (GREEN)

- Focused guarded local validation: `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_corrective_action_completion_requires_active_company_employee_attribution -q`.
- Result: **1 passed, 15 deselected in 7.26s**.
- Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Migration `f2a8c4d1e690` applied successfully. Draft PR #309 remains open and unmerged.
- Green checkpoint accepted; no retest required.


## 25 December 2026 — Corrective action progress updates (implementation checkpoint)

- Branch: `feat/safety-incident-corrective-action-progress-updates`; base: `feat/safety-incident-corrective-action-completion-attribution`.
- Added append-only, company/action/incident-scoped progress reports with work summary, optional blockers and next steps, timestamp, active reporting employee and recording-member attribution.
- Added create/list APIs, incident timeline and audit events, chronology checks, terminal-action and resolved-incident guards, and database update/delete protection.
- Migration: `a7c4e2d9f610`, down revision `f2a8c4d1e690`.
- Added focused regression for creation, listing, attribution and database append-only enforcement.
- Focused guarded local validation pending.


## 25 December 2026 — Corrective action progress updates validated (GREEN)

- Focused guarded local validation: `APP_ENV=development alembic upgrade heads` completed successfully; `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_corrective_action_progress_updates_are_scoped_and_append_only -q`.
- Result: **1 passed, 16 deselected in 8.16s**.
- Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Migration `a7c4e2d9f610` applied successfully. Draft PR #310 remains open and unmerged.
- Green checkpoint accepted; no retest required.


## 25 December 2026 — Corrective action effectiveness resolution gate (implementation checkpoint)

- Branch: `feat/safety-incident-corrective-action-resolution-gate`; base: `feat/safety-incident-corrective-action-progress-updates`.
- Incident resolution now requires every linked corrective action to be completed and to have a latest independent effectiveness verification with outcome `effective`. Missing, ineffective or follow-up-required verification blocks resolution. Incidents without corrective actions retain the existing workflow.
- Resolution timestamps are also checked against the latest incident timeline event.
- Added focused API regression coverage for missing verification, ineffective latest assessment, subsequent effective verification and successful resolution.
- No migration required. Focused local validation pending.


## 25 December 2026 — Corrective action effectiveness resolution gate validated (GREEN)

- Branch: `feat/safety-incident-corrective-action-resolution-gate`; base: `feat/safety-incident-corrective-action-progress-updates`; draft PR #311.
- Focused guarded local validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_resolution_requires_completed_and_effective_corrective_actions -q`.
- Result: **1 passed, 17 deselected in 9.39s**.
- Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Green checkpoint accepted; no retest required.


## 25 December 2026 — Formal investigation conclusion resolution gate (implementation checkpoint)

- Branch: `feat/safety-incident-investigation-conclusion-closure-gate`; base: `feat/safety-incident-corrective-action-resolution-gate`.
- Incident resolution now requires a formal investigation conclusion to exist for that incident. The conclusion remains separately recorded, immutable and restricted to the active investigation phase; its timestamp is included in the timeline chronology.
- Extended the corrective-action resolution regression to record its conclusion before testing the action-effectiveness gate, and added focused coverage proving resolution is rejected without a conclusion and succeeds after one is recorded.
- No migration required. Focused guarded local validation pending.


## 25 December 2026 — Formal investigation conclusion resolution gate validated (GREEN)

- Branch: `feat/safety-incident-investigation-conclusion-closure-gate`; base: `feat/safety-incident-corrective-action-resolution-gate`; draft PR #312.
- Focused guarded local test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k 'safety_incident_resolution_requires_completed_and_effective_corrective_actions or safety_incident_resolution_requires_formal_investigation_conclusion' -q`.
- Result: **2 passed, 17 deselected in 8.73s**.
- Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- No migration required. Draft PR #312 remains open and unmerged. Green checkpoint accepted; no retest required.

## 25 December 2026 — Formal investigation conclusion resolution gate validated

**Status:** Completed and focused guarded local regression passed.

- Branch: `feat/safety-incident-investigation-conclusion-closure-gate`; base: `feat/safety-incident-corrective-action-resolution-gate`; draft PR #312.
- The resolution-gate regression now verifies both prerequisites: corrective actions must be completed with latest independent effectiveness verification marked effective, and a formal immutable investigation conclusion must be recorded before resolution.
- The dedicated conclusion-gate regression confirms that resolution without a conclusion is rejected and that resolution succeeds after a valid conclusion is recorded during the active investigation.
- No database migration required.

**Validation:** `tests/test_safety_incidents.py -k 'safety_incident_resolution_requires_completed_and_effective_corrective_actions or safety_incident_resolution_requires_formal_investigation_conclusion' -q` — **2 passed, 17 deselected in 8.73s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.

**Next:** Continue the safety incident lifecycle with a controlled post-resolution review and closure-verification record, ensuring the incident cannot be finally closed until required corrective-action effectiveness and formal conclusion evidence are present. Keep all work on a new stacked draft branch, local-test only, and unmerged.


## 25 December 2026 — Formal safety incident closure review (implementation checkpoint)

- Branch: `feat/safety-incident-formal-closure-review`; base: `feat/safety-incident-investigation-conclusion-closure-gate`.
- Added a formal closure-review record to the append-only incident timeline, capturing the active same-company reviewer, review timestamp, findings summary, completed corrective-action summary, outstanding matters and required management decision where residual matters remain.
- Incident closure is blocked until the review exists; closure timestamps must follow the latest timeline event. The review does not silently complete or cancel outstanding corrective actions.
- Added focused regression coverage for the closure gate, missing management decision and successful review/closure sequence.
- No database migration required; the existing append-only timeline event table is used.
- Focused guarded local validation pending.


## 25 December 2026 — Formal safety incident closure review implemented

**Status:** Implemented on a stacked feature branch; focused guarded local validation pending.

- Branch: `feat/safety-incident-formal-closure-review`; base: `feat/safety-incident-investigation-conclusion-closure-gate`; draft PR #313.
- Replaced the preliminary free-text timeline-note approach with a dedicated company-scoped `safety_incident_closure_reviews` record. The record captures the active reviewer employee, review timestamp, findings summary, completed corrective-action summary, outstanding matters, optional management decision and recording member.
- A resolved incident can receive one formal closure review. Outstanding matters require an explicit management decision. The review is append-only at the database boundary and is linked to the incident timeline and audit log.
- Incident closure now requires the dedicated review record and a closure timestamp no earlier than the latest timeline event. Added a read endpoint for the formal review.
- Updated lifecycle regression coverage to include the formal investigation conclusion and closure-review gates; added duplicate, management-decision, retrieval and append-only assertions.
- Migration: `b8d3e6f1a920`, down revision `a7c4e2d9f610`.

**Validation:** Pending focused guarded local migration upgrade and tests.

**Pull request:** #313, stacked on PR #312, draft and unmerged.\n\n**Next:** Run the focused closure-review and lifecycle transition regressions, record the exact result, then continue the next safety incident workflow feature.
