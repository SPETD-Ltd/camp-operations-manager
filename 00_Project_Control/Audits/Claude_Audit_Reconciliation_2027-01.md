# Claude audit reconciliation and remediation record

Date: 2 January 2027  
Working branch: `audit/claude-hardening-2027-01`  
Audit baseline: chain tip `d65afbe4ce70516b9150d4656f23ce2a392e09b3`  
Main baseline: `e09e81753936e3318d0ffea0349c040f32342418`

This record tracks independent verification and remediation of the Claude audit. Auditor findings are treated as leads, not accepted without source inspection or reproduction.

No pull request was created, no branch was merged, and GitHub Actions/CI was not triggered.

## Finding disposition

| Finding | Disposition | Reconciliation |
|---|---|---|
| CLAUDE-001: safety incident event-type constraint conflict | **Remediated** | Added a merge migration joining all seven chain-tip Alembic heads and recreating the event-type CHECK from the union of the event types emitted by the API. The model uses the same shared event-type constant. Regression coverage inserts every supported event type and compares model/database constraints. |
| CLAUDE-002: multiple Alembic heads | **Remediated on the audited chain** | The seven heads are joined by the merge revision. The follow-on migrations leave one head, `d8f4c2a6e9b1`. The test suite asserts the single-head graph. Other off-chain branches may introduce further heads during later integration and must be reconciled as they are brought in. |
| CLAUDE-003: history/event tables without database protection | **Remediated with explicit classification** | Added UPDATE/DELETE/TRUNCATE protection for the 15 tables classified as append-only, plus complete mutation protection for `machinery_operational_status_events`, whose earlier trigger did not block DELETE. The production role script revokes UPDATE/DELETE/TRUNCATE from `campops_app` on the append-only set. `operational_plan_revisions` receives a field-aware trigger: draft changes remain possible; submitted proposal content is immutable; a proposed revision may receive one management decision; a final decision cannot be rewritten; submitted revisions cannot be deleted or truncated. |
| CLAUDE-004: large unmerged branch/PR integration state | **Deferred to controlled integration** | GitHub currently reports 409 open pull requests, all draft. Their base/head relationships form nine PR dependency roots. Four large feature families are rooted on branches without PRs: `feat/safety-incident-register-api`, `feat/machinery-repair-labour-approval`, `feat/machinery-operational-readiness-operations`, and `fix/gm-sync-event-contracts`. Replica/SQLCipher/key-store roots are separate and remain outside the current audit coverage. Integration order must follow base-branch dependencies, not PR number. |
| CLAUDE-005: caller-supplied safety approval/clearance timestamps | **Remediated** | Stop-work management approval and operational-restriction management approval/clearance now use server-recorded UTC time. Caller-supplied `approved_at` and `cleared_at` claims are rejected rather than stored. Regression tests verify HTTP 422 for claimed times and verify that audit records carry the server-authoritative timestamps. |
| CLAUDE-006: separation-of-duties inconsistency | **Deferred as a policy rule** | The decision register does not define a universal rule requiring every approver/verifier to be a different person from the initiator. No blanket independence rule was invented. Existing module-specific independence controls remain. A per-approval policy matrix is required before extending the rule across all modules. |
| CLAUDE-007: company-wide permission checks in safety/machinery/training | **Confirmed design follow-up** | Decision Register DEC-019 says delegated authority must be tied to actual responsibility and assigned scope. The audited modules still use company-wide permission checks in places where project/site/department scoping is not expressed. This needs resource-specific scope resolution; a blanket helper substitution would risk incorrect emergency and cross-site access decisions. No broad scope rewrite was made in this remediation pass. |
| CLAUDE-008: Android snapshot routes lack a policy gate | **Remediated** | Snapshot creation, page retrieval, and acknowledgement now fail closed when no entity policy is Android-enabled. The snapshot policy fingerprint includes the Android-enabled flags, and page/acknowledgement processing invalidates stale snapshots when the policy fingerprint changes. |
| CLAUDE-009: stale database/progress documentation | **Addressed by this addendum** | This dated reconciliation records the current audited-chain status without rewriting historical completion claims. The older database completion audit remains a historical snapshot. |
| CLAUDE-010: sync-device existence oracle before authorization | **Remediated** | Device company scope and `sync.connect` permission are resolved before the device row is locked. Unauthorized existing IDs and missing IDs return the same not-found response. A focused regression test covers both cases. |
| CLAUDE-011: unaudited inventory stock-count line edits | **Not reproduced; no code change** | `update_inventory_stock_count_line` already records before/after quantities and variances through the inventory audit helper and emits the corresponding sync event. The claimed missing audit record is not present at the audited chain tip. |

## Append-only classification

The 15 tables protected as append-only are:

- `employee_authorisation_events`
- `employee_competency_assessments`
- `employee_experience_events`
- `employee_qualification_events`
- `machinery_lifecycle_events`
- `machinery_location_events`
- `machinery_maintenance_labour_entries`
- `machinery_meter_readings`
- `machinery_repair_progress_events`
- `operational_task_assignment_history`
- `operational_task_status_history`
- `project_priority_history`
- `project_status_history`
- `training_participation_events`
- `training_programme_events`

`machinery_operational_status_events` is also protected against UPDATE, DELETE, and TRUNCATE because its existing database trigger did not cover all mutation operations.

The following tables from the audit's 20-table candidate list were not given blanket append-only triggers because their current contracts require mutable state or corrections: `attendance_work_entries`, `machinery_maintenance_events`, `sync_device_delivery_entries`, and `sync_entity_revisions`. `operational_plan_revisions` has the conditional submitted-revision protection described above.

The API test fixture now disables user triggers explicitly while deleting isolated test-company history rows. Test-only direct mutation of competency assessments is likewise isolated by temporarily disabling only the relevant trigger in the test database; production application access remains protected.

## PR dependency inventory

GitHub returned 409 open PRs and every returned PR was marked draft. The dependency graph has these roots:

| PR root | Head branch | Base branch | PRs in dependency component |
|---:|---|---|---:|
| #295 | `feat/safety-incident-lifecycle-transitions` | `feat/safety-incident-register-api` | 150 |
| #198 | `feat/machinery-repair-labour-approval-events` | `feat/machinery-repair-labour-approval` | 97 |
| #151 | `feat/machinery-readiness-aware-overview` | `feat/machinery-operational-readiness-operations` | 47 |
| #48 | `feat/desktop-device-credential-vault` | `fix/gm-sync-event-contracts` | 103 |
| #47 | `feat/device-replica-open-concurrency` | `fix/gm-sync-event-contracts` | 1 |
| #9 | `feat/sqlcipher-cross-platform-integration` | `main` | 7 |
| #12 | `feat/replica-initialization-lock` | `main` | 2 |
| #11 | `feat/linux-secret-service-key-store` | `main` | 1 |
| #10 | `design/replica-key-management` | `main` | 1 |

The four large feature families account for 398 PRs. The four replica/key-store roots account for 11 PRs. The four unrepresented base branches must be incorporated before their dependent PR stacks. The replica/SQLCipher/key-store families remain separate pending the audit of the replica engine, key stores, backup/restore, and crash-consistency paths.

## Validation record

- Test database migration to the consolidated Alembic head completed successfully with the database safety check passing for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- The event-type/schema/trigger/role-script regression file passed: 5 tests.
- The focused safety timestamp, Android snapshot, sync-auth, and existing safety incident regressions passed after correcting the snapshot test to use a registered project entity policy.
- The operational plan revision immutability regression passed after applying migration `d8f4c2a6e9b1`.
- Additional focused API regressions for lifecycle cleanup, machinery operator authorisation, project-date validation, meter-reading telematics rejection, and inventory reservation/receipt flows passed.
- The complete `tests/test_api.py` run is being completed separately; its first pass exposed two pre-existing test-code defects (a misplaced telematics assertion and an undefined reservation variable), both corrected on this branch.

## Audit coverage still outstanding

The following Claude coverage gaps remain open and must not be treated as cleared: detailed record-level authorization in most machinery/workshop/safety/training/operational-task endpoints; `sync_delivery.py` scope resolution, tombstones, snapshot page assembly, cache invalidation and policy-epoch handling; GM Desktop replica engine, SQLCipher, key-store adapters, backup/restore and crash consistency; web client and Replica_Engine source trees; and CI-only branches.

## Workflow preservation

`00_Project_Control/Development_Workflow.md` was not edited. The audit branch copy remains identical to the file at its branch base. The current `main` copy has subsequent changes and must be preserved when the feature stack is later integrated. No CI was run, no PR was created, and no merge was performed.
