# Claude Audit Reconciliation

**Date:** 2 January 2027
**Working branch:** `audit/claude-findings-remediation`
**Audit baseline:** `fix/sync-reject-android-inbound-changes` at `d65afbe4ce70516b9150d4656f23ce2a392e09b3`
**Status:** Technical remediation and validation in progress. This branch is not merged into `main`.

## Operating controls

- `00_Project_Control/Development_Workflow.md` is intentionally unchanged.
- No pull request was created and no GitHub Actions/CI workflow was triggered.
- All remediation commits are isolated on this audit branch.
- Local database validation is restricted to `camp_operations_test`, role `campops_test`, `127.0.0.1:5433`.
- The historical database completion document is explicitly labelled as a dated snapshot. The workflow and progress-log copies from the accumulated chain are not being reconciled here because `main` has later commits to those files; handle them during integration.

## Integration baseline checked 2 January 2027

- GitHub comparison at code checkpoint `250b0b08`: the audit branch is **3,792 commits ahead** of current `main` and **12 commits behind** it; the accumulated branch comparison reports 195 changed files from the merge base.
- The 12 commits on `main` since the branch point affect only `00_Project_Control/Development_Workflow.md` and `00_Project_Control/Progress/Progress_Log.md`. No code-file changes were found in those 12 commits.
- At restriction-centralisation checkpoint `426371beb854c7c552b8c9601991b46287448daf`, the audit branch was **3,825 commits ahead** and **12 commits behind**, with **202 changed files** in the comparison to `main`. The count includes the accumulated feature stack and the audit-branch remediation, test and reconciliation commits.
- At membership-continuity checkpoint `065f02e4a389494e32cbfd18f885dc19828b1a5e`, the audit branch was **3,830 commits ahead** and **12 commits behind**, with **204 changed files** in the comparison to `main`.
- At sync-policy validation checkpoint `e31b67c6`, the audit branch was **3,831 commits ahead** and **12 commits behind**, with 204 changed files in the comparison to `main`.
- Preserve the current `main` workflow file exactly: blob `d562239d4a2394c4da30dc2039f55201a4122232` (97 lines). The audit branch carries a separate 966-line historical copy (blob `7d2c1730e41e9fdd2b47c0fe625daead9724a9c6`). Treat this as an add/add integration conflict and retain the `main` copy. Do not replace or rewrite it.
- Preserve the current `main` progress log and reconcile any useful branch-only entries separately; do not replace the newer main-side entries with the accumulated branch copy.
- The backend workflow is configured for pull requests, pushes to `main`, and manual dispatch only. No PR was created, no workflow was dispatched, and direct commits to this audit branch do not match its push trigger.

## Finding reconciliation

| Finding | Result | Reconciliation |
|---|---|---|
| CLAUDE-001 | **Remediated** | Added merge revision `f6a9c2d8e4b1` joining all seven accumulated heads and rebuilding `ck_safety_incident_event_type` with all 25 emitted event types. Centralized the model vocabulary in `SAFETY_INCIDENT_EVENT_TYPES`. Added model/database parity and all-event insert tests. |
| CLAUDE-002 | **Remediated** | The new merge revision produces one Alembic head. `migrate_test_database.sh` now uses `alembic upgrade head`. Added a `ScriptDirectory` single-head regression test. CI remains untouched. |
| CLAUDE-003 | **58 append-only histories protected; focused migration tests pass** | The automated append-only integrity inventory now covers 58 histories. The original 16 operational histories retain statement-level UPDATE/DELETE/TRUNCATE guards. The new `d9f4a6c2e810` migration adds statement-level UPDATE/DELETE guards and missing TRUNCATE guards to 42 additional histories across employment, employee experience, machinery repair/maintenance, safety incidents, emergency response, inventory, task progress, sync and document scanning; seven existing TRUNCATE guards from their original migrations are reused rather than duplicated. `production_database_roles.sql` revokes UPDATE/DELETE/TRUNCATE on the 58 listed histories. The two safety-hazard history tables now have statement-level UPDATE/DELETE guards in addition to their original row-level mutation and TRUNCATE protections. Submitted operational-plan revisions retain conditional immutability; they are deliberately excluded from blanket append-only protection so draft and management-decision changes remain possible. Other workflow-mutable records, including attendance work entries and maintenance event records, remain separately classified. |
| CLAUDE-004 | **Deferred to integration** | The accumulated branch stack and off-chain branches still require a deliberate oldest-first integration plan. No branch was merged into `main`. The stale workflow/progress-log copies are deliberately left alone. |

### Integration sequence to preserve for the later main merge

1. Cut a fresh integration target from the then-current `main`; do not use the stale bundled local `main`.
2. Preserve the latest `main` versions of `Development_Workflow.md` and `Progress_Log.md`. The workflow file remains authoritative and is not to be rewritten as part of this remediation branch.
3. The selected schema-parity, unique-index-parity and append-only-protection migrations/tests from off-chain branches are now ported onto this audit branch with new revision IDs. Integrate this hardened chain before the feature stack; do not merge the off-chain branches wholesale.
4. Resolve Alembic merge points deliberately and retain a single migration head after each integration milestone.
5. Integrate the accumulated feature chain oldest-first, validating at dependency milestones rather than relying on PR number order.
6. Keep the replica, SQLCipher, backup/restore and design branches on their separate integration track until their source trees receive a dedicated audit.
7. Verify that the corrected dollar-quoting version of `7b4c1d9e2a60_add_safety_incident_investigation_findings.py` is the only version retained; do not reintroduce the broken older variant.
8. Run the full guarded local suite at milestones. Do not create PRs or trigger CI until the repository's no-CI restriction is lifted and the integration audit is ready.

| CLAUDE-005 | **Remediated at API boundary; focused regressions pass** | Added shared `app/services/safety_event_time.py` validation with a five-minute future-skew allowance. Server-recorded approval/clearance times remain authoritative, while claimed times are retained separately in audit details. The shared rule now covers stop-work approval/resumption, restriction approval/clearance, corrective-action completion/verification, investigation and closure reviews, hazard risk assessments, emergency-contact/landing-zone/evacuation verification and emergency-procedure approval. Historical event times remain valid. Endpoint regressions reject future-dated hazard assessments and safety verifications; twelve focused safety regressions passed locally with the database safety check. |
| CLAUDE-006 | **Policy decision required; partial controls already exist** | Stop-work resumption and restriction-clearance approval already require a different company member from the creator; repair verification, task-completion decisions and several inventory reviews also have independent-actor checks. Phase 2 identifies other approval/verification paths without equivalent checks. The Decision Register contains no complete per-operation separation policy. Do not impose a blanket rule until the required independence boundaries are confirmed; a concise policy decision is still needed. |
| CLAUDE-007 | **Deferred pending scope requirements** | Existing company-wide permission use narrows role granularity rather than exposing cross-company data. No project/site scoping model was invented without an approved requirement. |
| CLAUDE-008 | **Remediated** | Centralized the Android entity-delivery policy gate and applied it to Android delta and all three snapshot routes (create, page, acknowledge). Disabled Android entity delivery now fails closed at the route boundary. |
| CLAUDE-009 | **Remediated** | Added a historical-status clarification to `07_Implementation/Database_Completion_Audit.md` and corrected the dated 3 December 2026 Alembic-head wording. |
| CLAUDE-010 | **Remediated** | Sync-device company scope is checked before the device row is locked; unauthorized, revoked or mismatched devices return the same not-found response. Inventory goods-receipt posting and stock-count-line correction now authorize location scope before taking mutation locks and normalize denied record access to not-found. |
| CLAUDE-011 | **Already addressed at audit baseline** | `update_inventory_stock_count_line` already writes `inventory.stock_count_line_corrected` with before/after quantities and variance. The existing regression test asserts those audit details. No duplicate audit event was added. |
| CLAUDE-012 | **Open replica-platform release gate; DEC-083 confirmed** | DEC-083 explicitly makes Windows a first-class desktop target. The current replica engine still imports POSIX-only `fcntl`, uses POSIX file-permission/locking assumptions, lacks an approved Windows key-store backend and has no Windows CI job. This is on the separate, unaudited replica/backup track, not the current backend chain. Keep Windows desktop release blocked until a Windows locking/ACL adapter, key-store decision/backend and Windows CI/import/concurrency tests exist. The older 99-test multi-platform result refers to a prior dependency integration and is not evidence for the current engine. |
| CLAUDE-013 | **Future-poisoning path blocked at API boundary; correction path remains open** | The shared five-minute future-time validator now rejects far-future `assessed_at` values before an append-only hazard assessment is written. Regression coverage verifies a future assessment is rejected and the valid assessment path remains available. No event-supersession/correction workflow exists for an already-recorded erroneous assessment; this is retained as a separate historical-correction design item. |
| CLAUDE-014 | **Remediated; two-session PostgreSQL reproduction and retry tests pass** | The six Android/GM snapshot create, page and acknowledgement routes now retry the complete operation once after SQLSTATE `40001`, rolling back and revalidating authentication/device state in a fresh REPEATABLE READ transaction. A second serialization conflict returns HTTP 503 with an explicit retry instruction. Both retry unit tests passed locally. A PostgreSQL two-session test now reproduces the `REPEATABLE READ` read-then-`FOR UPDATE` conflict after a concurrent device update and confirms SQLSTATE `40001`; the route retry wrapper is therefore backed by a real database reproduction. |

## Grok follow-up review

| Observation | Result | Reconciliation |
|---|---|---|
| Client-supplied task completion time could be backdated to bypass a restriction active at submission | **Remediated** | Completion timestamps must be timezone-aware, and the API checks restrictions at both the claimed completion instant and server acceptance time. The latest guarded task-completion regression covers both the naive-timestamp rejection and backdated-report rejection. |
| A missing accountable employee could bypass employee-specific restrictions | **Not reproducible for active tasks** | The database constraint `ck_operational_task_owner_required` requires an accountable employee for assigned, acknowledged, in-progress, blocked, suspended, completed and verified tasks. The model/schema comparison is clean. The nullable owner is therefore limited to pre-execution states; the active progress/completion routes cannot reach the null-owner case through a valid persisted task. |
| Machinery restrictions could be checked only against a client-supplied event time | **Code hardened and focused coverage added** | Defect acceptance/closure, repair return-to-service and operational-status recording now require the same formal restriction to be effective at the event time and server acceptance time. The machine expiry boundary now matches task interlocks: a restriction remains effective at the exact expiry instant. Guarded regressions cover both-time enforcement and a repair return whose claimed event falls at expiry even though the restriction has expired by server acceptance. |
| Assignment/contributor error text understated review-pending restrictions | **Remediated** | The relevant task interlock responses now say “effective safety restriction”, matching their enforcement of both `active` and `review_pending` states. |
| Restriction checks were duplicated across task and machinery modules | **Remediated** | Added `app/services/safety_restrictions.py` as the shared source for target mapping, company scope, `active`/`review_pending` status, imposed/expiry windows, inclusive expiry semantics and optional row locking. Task progress/completion, assignment/start, contributor addition and machinery release now call it; endpoint-specific denial messages remain at the API layer. |
| Forwarded client-address headers and trusted proxy configuration | **Deployment review outstanding** | The source review did not identify direct application trust of arbitrary forwarded headers. Production deployment must still restrict trusted proxy handling to the known proxy chain and must not trust client-supplied forwarding headers directly. |

## Supplemental access-continuity review

- Membership deactivation, membership-role assignment/revocation and company-role permission changes serialize on the company row and recheck the actor's authority after acquiring the lock.
- The administrator definition is now shared through `membership_admin.py`; membership deactivation no longer carries a second copy of the administrator-count query.
- Focused validation of last-administrator and last-auditor protections, role-assignment lifecycle and concurrent auditor revocation: **8 passed, 269 deselected in 20.37s** at checkpoint `065f02e4a389494e32cbfd18f885dc19828b1a5e`.
- This is targeted continuity coverage, not a complete per-endpoint separation-of-duties audit.

## Important implementation details

### Migration and event vocabulary

- Merge revision: `f6a9c2d8e4b1`
- Append-only history revision: `c3a7f9d2e6b1`
- Sync delivery-ledger integrity constraints: `f1a7c9d3e620`.
- Legacy append-only TRUNCATE guards: `f2b8d4a6c910`.
- Legacy employment compatibility marker: `c7e9a1b3d5f0`.
- Additional append-only history guards: `d9f4a6c2e810` (27 additional tables; PostgreSQL-safe short trigger names).
- Shared safety restriction evaluation: `app/services/safety_restrictions.py`.
- Shared future-time validation for safety events: `app/services/safety_event_time.py`.
- Sync snapshot serialization retry: `_retry_sync_snapshot_serialization` in `app/api/sync.py`.
- Shared company-administrator membership policy: `app/services/membership_admin.py`.
- Submitted operational-plan revision protection: `e4b1d7c9a6f2`
- Breakdown lifecycle identity constraint parity: `a4d9e2f7c1b6`
- Final Alembic head on this branch: `b8d2f4a6c910` (confirmed with local `alembic heads`; exactly one head).
- The seven original heads are joined by the merge revision; subsequent remediation migrations form a single chain.

### Append-only classification

The original 16 operational histories are protected by `c3a7f9d2e6b1`. The additional `d9f4a6c2e810` migration protects 42 further histories, including emergency, inventory, employment and machinery event streams; it follows the shared trigger-function migration and the legacy TRUNCATE-guard lineage. The two safety-hazard histories retain their original row-level mutation and TRUNCATE guards, with statement-level UPDATE/DELETE guards added by `d9f4a6c2e810`. The automated inventory covers 51 histories, and `production_database_roles.sql` revokes UPDATE, DELETE and TRUNCATE from `PUBLIC` and `campops_app` for all 58. Submitted operational-plan revisions have a conditional row-level guard: draft revisions remain editable; submitted content and final decisions are immutable; TRUNCATE is blocked.

#### Additional corrections from local regression review

- Inbound sync outbox validation now compares the authenticated source actor with the authenticated request actor; origin attribution remains a separate field and is not mistaken for the acting user.
- Document attachment schemas now permit the existing safety-incident target type and its evidence purposes, matching the incident-document access path.
- The inventory authorization contract test now recognizes permission values passed through wrappers that include a trailing not-found message.
- Machinery lifecycle regression tests now exercise the actual release sequence: independent completion verification, independent post-repair inspection, and a separate receiving-operator handover acknowledgement. Defects and breakdowns resolve only after handover.
- Competency-assessment filter tests now append successor assessment records and advance the authorisation's supporting-assessment pointer instead of mutating immutable historical evidence.
- Test teardown bypasses append-only guards only for fixture-owned history rows, and keeps the relevant project status/priority guards disabled through FK cascade cleanup. Production append-only protections remain intact.
- Revoked or cross-owner sync devices are tested against the intentionally concealed not-found response.

## Remaining audit gaps

This remediation does not turn Claude's partial audit into a full security certification. The following areas remain unaudited or only structurally inspected:

- Most endpoint-level authorization/IDOR paths in machinery, workshop, safety, training, operational tasks/plans, documents and project modules.
- Manual source-level review of the enabled GM delivery path and production recovery remains outstanding. The dedicated sync suites now provide **159 passing tests** across policy registration, serializers, scope resolvers, staged snapshot paging/acknowledgement, delta sequencing, tombstones, policy epochs, cache invalidation and fail-closed Android endpoints. Android delivery remains disabled for all initial entity policies; do not enable it until domain invalidation and end-to-end recovery are proven.
- GM Desktop replica engine, SQLCipher, keystore, backup/restore and crash consistency.
- Web client and Replica_Engine source trees.
- Full per-endpoint separation-of-duties policy mapping.
- Independent production-role execution of the role script and full production-like deployment validation.
- Final branch-stack integration and merge order.

Gemini's pasted response did not inspect the Git bundle's binary contents and is not counted as an independent code audit.

## Validation record

- Guarded focused regression run at `11380a597629a888b7043c9271aade0622c37a69`: **20 passed, 324 deselected in 69.38s**. This covered machinery release/handover, append-only competency assessment revisions, safety-incident document visibility, and project-scope fixture cleanup.
- Consolidated focused regression run at the same code commit: **36 passed, 371 deselected in 114.62s**. It covered all 22 test cases that had failed in the prior full-suite baseline, the associated role-isolation and safety teardown-error scenarios, and the inventory/sync authorization regressions. No failures or teardown errors remained in this selected set.
- Migration integrity run after the schema correction: **9 passed in 4.71s**. This verified one Alembic head (`a4d9e2f7c1b6`), 25-event model/database constraint parity, the breakdown-event composite unique constraint, UPDATE/DELETE/TRUNCATE rejection across all 16 protected histories, runtime-role revokes, and the single-head migration script.
- After applying the guarded migration script to the isolated test database, `alembic check` reported **No new upgrade operations detected**.
- Latest guarded validation at `250b0b08c835178540c2f6f9a6c501640ea170d7`: **36 passed, 371 deselected in 108.41s** across the consolidated regression set covering all 22 prior full-suite failures and associated fixture teardown scenarios.
- Additional guarded validation at the same code checkpoint: **11 passed, 251 deselected in 33.75s**, including task-completion restriction checks at claimed and server-acceptance times, rejection of timezone-naive completion timestamps, the machinery accepted-risk restriction-expiry regression, and the migration-integrity tests.
- Latest machinery restriction route regression at `e6223ff77fa62f573637ffa8a56caf2b26cfa95f`: **1 passed, 252 deselected in 24.22s**. It verifies that a restriction cannot be backdated into effect, a valid restricted status requires the same restriction to be active at event and acceptance time, and a restricted machine cannot be marked available.
- Latest restricted repair-return regression at `322654cdfdf15e81db2ec1ec7e3fa69740e22054`: **1 passed, 252 deselected in 26.31s**. It verifies that a restriction effective at the claimed return event blocks unrestricted release even after it expires before server acceptance, while a later return after expiry succeeds.
- Latest guarded restriction-boundary regression at `f8790aeefef561724fcb5fa7f088309b6e6dd35c`: **4 passed, 249 deselected in 52.04s**. This covers task completion, machinery accepted-risk expiry, operational-status restrictions and repair return-to-service, including a restriction effective exactly at its expiry timestamp but expired by server acceptance.
- Latest schema-parity, unique-index, append-only and migration-integrity run at `7bfc37fa4f6b4e8f62d7f081c87491d585856594`: **26 passed in 8.66s** after applying the two new migrations to the isolated test database. This verifies registered model tables, foreign keys, check constraints, unique constraints/indexes, all 20 append-only history guards, and the single Alembic head (`f2b8d4a6c910`). A subsequent `alembic check` reported **No new upgrade operations detected**.
- Latest combined guarded regression after restriction centralisation at `426371beb854c7c552b8c9601991b46287448daf`: **65 passed, 368 deselected in 106.51s**. This re-ran the API, safety, role-isolation, sync and inventory regressions together with schema-parity, unique-index, append-only and migration-integrity checks after the shared service refactor. The test database was first advanced with the guarded migration script.
- Latest membership-continuity regression at `065f02e4a389494e32cbfd18f885dc19828b1a5e`: **8 passed, 269 deselected in 20.37s**.
- Latest sync/delivery-policy suite at `e31b67c6`: **159 passed in 160.88s** across `test_sync.py` and `test_sync_policy.py`.
- Every test/migration run passed the database safety check for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No full-suite pass is claimed. No CI result is claimed.

## Follow-up after sync-policy hardening

- At branch checkpoint `b96f8c6cc48656c216c7703f59819578deabc12f`, GitHub comparison reports **3,835 commits ahead of current `main` and 12 behind it**, with 204 changed files from the merge base. This is a moving integration count, not a merge-ready verdict.
- Rechecked `00_Project_Control/Development_Workflow.md`: current `main` remains the 97-line authoritative copy (blob `d562239d4a2394c4da30dc2039f55201a4122232`). The 966-line audit-branch historical copy remains intentionally unreconciled and must not replace it.
- Added a fail-closed check inside `record_device_delivery`, not merely at the API route: an Android-disabled entity cannot be issued into the per-device delivery ledger even if a caller reaches the lower-level sequencing function directly.
- Added a focused unit regression proving the ledger entry point rejects an Android-disabled entity. The first focused run exposed an existing sequencing test that relied on an implicitly enabled Project policy; its test now explicitly enables that policy locally with `monkeypatch`, keeping production defaults disabled.
- Latest guarded local rerun at `b96f8c6cc48656c216c7703f59819578deabc12f`: **4 passed, 95 deselected in 12.81s**. The test runner confirmed `DATABASE SAFETY CHECK PASSED` for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`.
- This is a targeted follow-up, not a full sync-suite rerun and not a full-suite pass. The 159-test sync/delivery result above remains the last broad suite result at checkpoint `e31b67c6`; rerun broader coverage only when a meaningful batch of sync changes warrants it.

## Endpoint-authorisation review checkpoint

- Reviewed the employment lifecycle endpoints, employee operational-authorisation endpoints, employee qualification and competency endpoints, training endpoints, document metadata/attachment/upload-session routes, and the machinery asset/location/operator-assignment routes.
- Company and record lookups in the reviewed qualification, competency, training, authorisation, machinery and document paths consistently retain company scope. Document reads additionally verify that every active attachment target is visible before exposing document metadata or version metadata; upload-session access is limited to its creator or a company document manager, and requires document visibility plus upload permission.
- Identified a lifecycle interlock gap: closing an employee's employment period deactivated the employee and closed employment assignments, but did not account for separately recorded machinery operator appointments. An open or future operator appointment could therefore survive employee termination and remain visible as a current appointment.
- Remediation: employment closure now locks and inspects that employee's machinery operator appointments and returns HTTP 409 if any appointment is still open or extends beyond the proposed employment end date. The caller must record the actual operator-assignment end time before closing employment. This deliberately avoids inventing a time or silently rewriting safety-critical operator history.
- The closure path already locks the employee row, and machinery operator assignment creation also locks that same employee row, serializing the two operations and preventing a concurrent appointment from racing past the closure check.
- Added a regression test proving that an open machinery operator appointment blocks employment closure without changing the employee or employment period. Updated the employment API fixture with company-scoped machinery records and fixture-owned cleanup.
- Guarded local validation at f207327cd204ed5e091a5700517bcf65042651aa: **11 passed in 4.02s** in tests/test_employment_api.py. The runner confirmed DATABASE SAFETY CHECK PASSED for camp_operations_test / campops_test / 127.0.0.1:5433.
- The first test attempt exposed only a fixture-data issue (lowercase random suffixes violated the machinery code uppercase constraint); the fixture identifiers were corrected and the complete focused employment API file then passed. No production migration was required.
- This review is a focused endpoint pass, not a complete IDOR certification. Continue with the remaining machinery maintenance/workshop, operational task/plan, safety, project and document-storage access paths, and review cross-module lifecycle effects before integration.

- Follow-up concurrency correction: employment-assignment create, update and end operations now lock the parent employee row before locking or inserting the assignment. Employment closure and rehire already lock that same parent row, so the lifecycle and assignment mutation paths now share a consistent employee-first lock order. This closes the race in which a concurrent assignment insert could otherwise arrive after employment closure had inspected existing assignment rows.
- Regression coverage instruments the existing employment-assignment API lifecycle test and asserts that all three mutation paths acquire the employee lock while read paths do not. Guarded validation at d133130f3edd2c695a69f70a63536bf7be515d4b: **1 passed, 252 deselected in 7.39s**; database safety check passed. The first run exposed an omitted lock on the assignment-end route; that route was corrected and the focused test then passed.
- Additional lifecycle consistency candidate retained for wider review: employee.is_active is currently used by several operational endpoints as an eligibility proxy, while the employee model and onboarding workflow distinguish permanent employee identity from an employment period and permit future employment start dates. Map every operational use against the authoritative employment-period dates before deciding whether a shared effective-employment guard is required; do not silently equate the identity flag with current employment.

- Latest GitHub comparison after the employment safeguards: **3,844 commits ahead of current main and 12 behind**, with **205 changed files** from merge base `20bf32e90d3cb2b786c04d52433dd1d5780f635d`; current main SHA `e09e81753936e3318d0ffea0349c040f32342418`. This is an accumulated-stack comparison, not a merge-readiness signal.
- Reconfirmed the workflow-file distinction: main remains the unchanged 97-line authoritative copy, blob `d562239d4a2394c4da30dc2039f55201a4122232`; the audit branch still has the separate 966-line historical copy, blob `7d2c1730e41e9fdd2b47c0fe625daead9724a9c6`. Neither copy was modified during this endpoint review. Preserve main's copy during eventual integration.

- Broader assignment regression batch at 112ea29f: **7 passed, 246 deselected in 26.52s** in tests/test_api.py, covering employment-assignment create/update/end, permission enforcement, inactive reference rejection, date validation and history immutability. Database safety check passed. Together with the focused employment lifecycle API file (**11 passed**) this validates the employment closure safeguard and assignment lock-order change across both route surfaces.

- Latest comparison refresh after the assignment regression batch: **3,846 commits ahead of main, 12 behind, 205 changed files**; main remains at `e09e81753936e3318d0ffea0349c040f32342418`, merge base remains `20bf32e90d3cb2b786c04d52433dd1d5780f635d`. No integration or CI action was taken.

## Cross-module employment termination interlocks

- Continued the employment lifecycle review across operational task assignment, task contributors, project-team appointments, training programme responsibility, training session trainers, workshop actions and machinery repair mechanic assignments.
- Found that several creation paths checked `Employee.is_active` but did not lock the employee row. Employment closure locks that same row, so a concurrent assignment could otherwise pass the active check and persist after termination had completed. Added employee-row `FOR UPDATE` locking to task owner assignment, task contributor creation, project-team appointment creation, training programme responsibility, training session trainer selection, and the shared machinery workshop employee lookup. Existing training participation/supervised-work and repair mechanic paths already lock employees.
- Found that employment closure accounted for open machinery operator appointments but not open machinery repair mechanic assignments. Added a company-and-employee-scoped, row-locked inspection; closure now returns HTTP 409 if a mechanic assignment is open, starts after the proposed end date, or ends after it. The actual assignment end must be recorded first. Added a regression test for an open repair assignment. No production migration was required.
- Guarded local validation at `868caf781577d8bdc2bc704133c0ba74ad002391`: **8 passed, 257 deselected in 20.82s** across the employment lifecycle and selected project-team/machinery-repair routes; database safety check passed.
- Follow-up guarded validation at the same commit: **6 passed, 247 deselected in 23.87s** covering training programme/session/participation/supervised-work flows, project-team appointment permission/scope/date rules and project handover flows; database safety check passed.
- The new employee-row locks serialize those employee-link creation paths with employment closure. This remains a focused cross-module pass; review the remaining employee-linked records and historical work-date rules before treating employment lifecycle interlocks as complete.

- Extended the separation interlock to project and task responsibilities: closure now refuses open/future project-team appointments, any non-terminal task for which the employee remains accountable, and open/future task-contributor records. These require explicit end, reassignment or cancellation before employment can close; the workflow does not silently rewrite operational history.
- Task progress/completion reporting now locks the reporting employee row, and moving a task into `in_progress` revalidates and locks its accountable employee. This prevents a terminated employee being used as a reporter or accountable owner after closure, including against already-existing records.
- Added regression coverage for an open project-team appointment and an open accountable task. Full guarded employment lifecycle API validation at `e17d5f5c311d08dec15219f72d45c0d58e983f7d`: **14 passed in 6.41s**; `DATABASE SAFETY CHECK PASSED`. The initial attempt had 14 test bodies pass but two fixture teardowns failed because the new project/task fixtures cascaded into append-only history. Test-only cleanup now disables the relevant history triggers in tightly scoped `try/finally` blocks and the complete file reran green.
- Lock-order review: employment closure retains the employee row as the serialization point. The operational-task accountability lookup intentionally remains a non-locking read after that employee lock; assignment creation/reporting paths lock the employee before writing. This avoids an employee/task row-lock inversion while preserving the termination interlock.

- Final combined guarded regression rerun at `35b3d2cbefe46dca9390350eaf91b8b58b5d8bd5`: **15 passed, 252 deselected in 33.41s** across employment closure plus selected project-team, training and machinery-repair lifecycle cases; database safety check passed. This rerun includes the project/task separation interlocks and the non-locking accountability lookup used to avoid task/employee lock inversion.

## Safety responsibility continuity during employment closure

- Expanded the separation interlock to unresolved safety ownership. Employment closure now refuses while the employee remains the assignee of an unresolved safety hazard, an unresolved safety incident, or an open/in-progress safety corrective action. The caller must reassign or resolve/complete/cancel the work first; historical reporter/completer attribution is retained.
- Hardened the related assignment paths: safety hazard creation locks reporter/assignee employee rows in deterministic employee-ID order; hazard state and assignment transitions lock the hazard and active assignee; safety incident creation and reassignment lock active employee references; corrective-action creation/reassignment and completion attribution lock the relevant employees. This serializes new safety responsibilities with employment termination without having closure take conflicting locks on incident/hazard parents.
- Added employment API regression tests for unresolved assigned hazards, unresolved assigned incidents and open corrective actions. Guarded validation at `54e4908de7d56b82cf36dffd23889df6473b7b32`: **17 passed, 320 deselected in 30.97s** across employment closure, safety incident corrective actions and hazard lifecycle/assignment routes; database safety check passed.
- The safety assignment review now covers both direct hazard ownership and incident/corrective-action ownership. Continue checking other employee-linked safety records and operational plan responsibilities; this is not yet a complete employment-lifecycle certification.

## Current approved operational plan responsibility continuity

- Reviewed operational plan revision semantics before adding another termination interlock. A plan's latest approved revision remains the effective baseline while later draft/proposed revisions are pending; rejected revisions are not effective. Employment closure now checks the latest approved revision per active plan and refuses while the employee remains responsible for a stage, activity or milestone in that effective revision. Draft/proposed work remains editable and is not treated as approved operational commitment.
- Operational plan structure employee validation now locks the employee row, serializing new or changed responsibilities against employment closure. The closure-side lookup is deliberately non-locking after the employee lock, avoiding a reverse plan/employee lock order.
- Added regression coverage using an approved plan revision and an employee-responsible stage. Guarded local validation at `5b464bbd5ad29daa026c2669b980bb217c3afc17`: **18 passed in 7.86s** across the complete employment lifecycle API test file; database safety check passed.

## Training responsibility continuity during employment closure

- Added separation checks for active training responsibilities: an employee cannot be closed while still responsible for a non-terminal training programme, enrolled in a non-terminal programme, or scheduled as the internal trainer for a session extending beyond the proposed employment end date. Supervised-work records extending beyond the proposed end date are also rejected as a historical-date inconsistency.
- These checks complement employee-row locks already added to training programme responsibility, trainer, participation and supervised-work creation paths. The closure workflow requires reassignment, completion or withdrawal rather than silently rewriting training records.
- Added a regression test for an employee responsible for a planned training programme. Guarded local validation at `9f83581ca0ee7c913628a41bf4d8616c5474fbff`: **19 passed in 6.64s** across the complete employment lifecycle API file; database safety check passed. All new training/supervised-work guard queries were exercised through SQL compilation/execution in the closure path.

## Inventory tool custody continuity during employment closure

- Added an employment separation interlock for individually tracked tools: closure now refuses while an issued or missing inventory tool remains recorded under the employee as custodian. The tool must be returned, handed over through the existing two-person custody workflow, or have its missing-tool investigation resolved first.
- Tool custody handover preparation now locks outgoing and incoming employee rows in stable ID order. Acknowledgement locks and revalidates both custodians as active before the database custody transition is accepted, preventing a pending handover from assigning tools to an employee whose termination has already committed.
- Added a regression test with an issued tool in the employee's recorded custody. The initial test fixture correctly encountered the database's immutable tool-identity registration/deletion triggers; setup and teardown now bypass only user triggers in narrow `try/finally` blocks for the isolated fixture. Guarded validation at `0cb31424a1c8b6bac424e882f20d387c128a1a6f`: **20 passed in 5.91s** across the full employment lifecycle API test file; database safety check passed.

## Operational authorisation continuity on termination

- Employment closure now automatically suspends every still-active operational authorisation that has not expired by the employment end date. Each suspension receives an append-only `EmployeeAuthorisationEvent` with the employment effective date and an explicit reason requiring management revalidation before restoration. Expired authorisations remain historical and future-start authorisations are suspended so they cannot silently become active after a later rehire.
- The closure route locks authorisation rows after acquiring the employee lifecycle lock, matching the employee-first lock order used by grant/suspend/restore/withdraw operations. The employment audit event records the exact authorisation IDs suspended.
- Added a regression proving that an active authorisation is suspended and its event records the correct effective date/reason. Guarded validation at `e86addd1fe62bd28d137a801aab70286d78daf88`: **21 passed in 6.25s** across the full employment lifecycle API test file. A combined regression batch covering employment closure, operational authorisation scope/history, machinery operator authorisation enforcement and inventory tool registration then passed **17 tests, 257 deselected in 25.21s**; database safety check passed.

## Open lifecycle policy question: future-dated employment eligibility

- Confirmed a cross-module semantic gap: initial onboarding and rehire both create an employment period with a caller-supplied start date but set `Employee.is_active = True` immediately. Operational assignment helpers in task, workshop and other modules commonly check only this boolean. A future-start employee can therefore pass current-employee checks before the recorded commencement date.
- No automatic activation scheduler or shared effective-employment predicate was found in the reviewed paths. Changing `is_active` to false for future hires would strand them inactive unless a reliable activation process exists; blanket rejection would also prevent legitimate future planning. This is therefore retained as an explicit unresolved policy/design item, not silently changed.
- Required design direction for a later pass: distinguish planning assignments from permission to perform work. Future assignments should be allowed only where their effective dates are within the employment period; actual start/progress, machinery operation, attendance and training participation must require employment effective on the activity date. Preserve compatibility for legacy employees without a period only under a documented migration/backfill rule.

- The follow-on route inventory confirms this is not limited to task/workshop helpers: project-team appointments, training programme/session/participation records, employee operational-authorisation grants, machinery operator assignments, machinery defect assignments and repair mechanic assignments commonly validate `Employee.is_active` without checking the relevant effective date against the active employment period. These are not all identical: some are future planning records and others represent work already performed. Keep them in the shared effective-employment design rather than applying a blanket current-date rejection.
- Attendance work-entry creation already locks and validates the selected employment assignment against its start/end dates, so historical attendance corrections remain date-bounded by the employment assignment. Preserve that behavior when implementing the shared rule.


## Append-only history and migration graph verification

- Source review confirms the accumulated branch contains three complementary protections: `d7c3a91e5b42` protects the sync outbox and attendance/overtime review histories against row UPDATE/DELETE; `c3a7f9d2e6b1` protects 16 additional operational history tables against UPDATE/DELETE/TRUNCATE; `f2b8d4a6c910` adds TRUNCATE guards to the four earlier event tables. `production_database_roles.sql` also revokes UPDATE/DELETE/TRUNCATE from the runtime role for the complete 20-table list.
- Submitted operational plan revisions have a separate state-aware trigger in `e4b1d7c9a6f2`: submitted content is immutable, decision metadata is immutable after approval/rejection, and TRUNCATE is rejected. Draft content remains editable by design. The role script separately revokes TRUNCATE on this table.
- The safety incident event vocabulary is reconciled in `f6a9c2d8e4b1`, which merges seven historical lineages and rebuilds the check constraint to the complete 25-event model vocabulary. The model/database equality test is present.
- Guarded local verification at `79e54f638d54686a86f92fa9db564d70b7b97d89`: **24 passed in 3.29s** across migration integrity, append-only history and schema integrity tests; database safety check passed. This confirms the local test database has one Alembic head (`f2b8d4a6c910`), append-only mutation/Truncate protection for the asserted histories, the role-script safeguards, and model/database FK/check-constraint parity.
- This resolves the specific append-only trigger and migration-head concerns covered by these tests on the current local test schema. Production upgrade-path and downgrade safety still require the later migration assurance phase; no production database was touched.

- Follow-up refinement: draft and proposed revisions are not yet approved, but they can still be submitted/approved later. The termination interlock therefore now evaluates the latest non-rejected live revision (`draft`, `proposed` or `approved`) for each active plan, rather than only the latest approved revision. This prevents a draft with a departed employee assigned from being submitted and approved later. Rejected revisions remain excluded; older superseded revisions are not treated as current.
- Added a separate regression for a draft plan responsibility. Final guarded employment lifecycle rerun at `aa378216fb1896f10b22a575ef35b575c5000893`: **22 passed in 6.77s**; database safety check passed. An initial run caught a stale subquery alias introduced during this refinement; the alias was corrected and the complete test file rerun green.

## Document access, upload and storage review

- Reviewed document metadata/version/attachment routes, upload-session ownership and permissions, chunk receipt/finalisation, target resolution, and the local filesystem storage implementation.
- Document and version reads remain company/document scoped. Before exposing document metadata, `_require_visible_document` verifies the caller can read every active attachment target; inaccessible targets are hidden as 404. Target resolution is allowlisted to project, operational task and safety incident records and independently checks the relevant domain read/manage scope. Detach requires document detach authority and revalidates the target's management scope.
- Upload sessions require company upload permission, document visibility/read access, and either creator identity or scoped document-manager permission. Chunk operations lock the upload session and enforce bounded chunk sizes, contiguous offsets, declared content range/length, per-chunk SHA-256, total expected size and idempotent retry behavior. Finalisation commits quarantine before staged-chunk cleanup; cleanup failure does not undo the quarantined object.
- Filesystem storage validates relative storage keys and rejects absolute paths, traversal segments, backslashes and NULs. Directory traversal uses file descriptors and no-follow flags, checks regular files, performs atomic writes, verifies size/hash, and safely handles deletion/temporary cleanup. No path traversal or cross-company access defect was identified in this pass.
- Guarded local validation at `d54a407e090978e2644f12cc1d3dfa2d6bdc6b4d`: **58 passed, 224 deselected in 57.85s** across document storage, scanning and API upload/access flows; database safety check passed. This is a focused document subsystem pass, not a complete security certification.

## Operational task safety-restriction review (Grok follow-up)

- Confirmed the effective restriction evaluator is already centralised in `app/services/safety_restrictions.py`: company scope, active/review-pending status, inclusive expiry boundary, timezone-aware evaluation and typed target matching are shared by task, collaboration and machinery workflows. Endpoint wrappers retain route-specific target combinations and user-facing messages rather than duplicating the underlying evaluator.
- The completion-report path already checks both the client-claimed `actual_completion_at` and server acceptance time `now`. A backdated completion timestamp therefore cannot bypass a restriction that is active when the report is accepted.
- The suspected null-accountable-owner bypass is prevented by database constraint `ck_operational_task_owner_required`, which requires an accountable employee for assigned, acknowledged, in-progress, blocked, suspended, completed and verified tasks. Unassigned tasks may remain in pre-start proposal/approval states, but cannot enter the operational states. The task-start route now also evaluates the project-level restriction unconditionally as defence in depth, even if a malformed legacy row somehow has no owner.
- No additional policy change was needed for the completion timestamp or owner requirement. The schema-integrity batch already passed and confirmed model/database check-constraint parity; continue exercising the task lifecycle in the broader concurrency/regression phase.

## Machinery operator safety-restriction interval review

- The machinery operator assignment path had a second, interval-specific restriction query in `machinery.py`, duplicating status, target, expiry and scope logic already centralised for single-instant checks. Added `get_overlapping_safety_restrictions` to the shared safety restriction service, pairing each typed target with only the restriction types applicable to it, validating timezone-aware start/end timestamps, preserving inclusive expiry and machinery-type scope semantics, and optionally locking matched restriction rows.
- Replaced the direct SQL in machinery operator assignment with the shared interval evaluator. Project activity-suspension and location-access checks now use the existing shared single-instant evaluator rather than repeating SQL joins and status/date conditions.
- Added a regression to the operator assignment API test: a machine restriction that begins and expires strictly inside the proposed assignment interval must block that assignment, while an assignment before the restriction begins and a later assignment after expiry remain valid. The first run exposed an omitted join in the new typed-target subquery, which could have matched unrelated company restrictions; the owning restriction join was added and the regression then passed.
- Final guarded validation at `5b0e574614dc9c2abebb598a12fbaf52c446d75f`: **1 passed, 252 deselected in 19.02s** for the full machinery operator-authorisation/assignment lifecycle test; database safety check passed. The two companion safety restriction lifecycle tests also passed in the preceding focused batch.

## Machinery employee safety-restriction enforcement

- Extended the shared employee safety-restriction evaluator into machinery inspection, defect assignment and lifecycle actions, repair transitions, independent repair verification, mechanic assignment/labour recording, and repair handover acknowledgement. Checks evaluate both the recorded event time and server acceptance time, so backdated events cannot bypass a restriction that is active when the action is accepted.
- The affected employee references are company-scoped and row-locked before the restriction check, preserving the employment-termination serialization interlock. Existing machine-specific restrictions remain separately evaluated for operator assignment and machine operational status.
- Guarded regression batch at `27efd284dda0b9ad178b86097a8007440ba1e2ca`: **7 passed, 246 deselected in 25.01s** across machinery defect, repair, mechanic, labour and maintenance lifecycle paths; database safety check passed.
- The complete employment lifecycle API file was rerun at the same commit: **23 passed in 6.70s**; database safety check passed. This includes the unresolved machinery-defect separation interlock, tool custody, authorisation suspension, safety ownership, training and operational-plan responsibility checks.
- Machinery workshop authorisation review remains in progress. The reviewed route families consistently require company-scoped `machinery.read` or `machinery.manage` permissions; repair and inventory attribution routes also require the relevant inventory issue permission. Continue checking object-level scoping, lock ordering, and the distinction between permission to record historical work and eligibility to perform current work.

## Preventive maintenance completion interlock

- The separate preventive-maintenance API had been missed by the machinery safety-restriction pass: completing a maintenance event checked only `Employee.is_active`, did not lock the employee row, and did not evaluate employee task/activity restrictions. This left both a termination race and a restriction-enforcement gap.
- Maintenance completion now locks the company-scoped active employee row before accepting the work record, then evaluates the shared employee safety-restriction service at both the recorded performance time and server acceptance time. The event itself remains row-locked by the existing scoped `_get_event` helper.
- Added a regression proving a restricted employee cannot complete maintenance and that the maintenance event remains `in_progress` after rejection. Guarded validation at `62cf1de895b809942c6e4ec65446382bb122b7bd`: **2 passed, 252 deselected in 13.80s** for restricted and normal maintenance completion; database safety check passed.
- The maintenance route review confirms all listed maintenance-plan, event, meter-reading, finding and verification routes require company-scoped `machinery.read` or `machinery.manage` permission. Continue reviewing object-level company scoping and employee eligibility semantics across preventive-maintenance and workshop routes.

## Employment-period semantics and effective-date eligibility

- Re-read the authoritative employee data-model specification and confirmed the intended distinction: an employee row is a permanent identity; employment periods represent when the person is actually employed. Initial identity registration explicitly does not constitute hiring; onboarding creates the first employment period and employment assignment. Rehire creates a new period while preserving the identity and closed prior period.
- This confirms that `Employee.is_active` alone is not a sufficient employment-eligibility test for all date-sensitive operations. It remains a current identity/operational flag, while the period dates determine whether a person was or will be employed on a particular effective date.
- The required eligibility rules differ by operation:
  - Actual work, attendance, training participation, machinery operation, maintenance performance and safety-critical execution must be checked against the employment period covering the activity date, with the current acceptance-time checks retained where they prevent retrospective bypass.
  - Future planning/appointments may be created only when their effective dates are covered by an active employment period, including a legitimate future-dated commencement; they must not require the employee to be employed today if the planned work is after commencement.
  - Historical correction and attribution must remain possible for a former employee when the recorded event date falls inside a closed employment period. Current `is_active` checks must not erase that historical validity.
  - Employees with no employment period are registered identities only and must not be treated as hired for new operational work. Any legacy exceptions require an explicit, documented backfill rule rather than an implicit bypass.
- The route inventory shows this is cross-cutting: project appointments, operational task ownership/contributors, training programme/session/participation, machinery operator/defect/repair assignments, maintenance completion, authorisation grants, attendance and reporting paths have different date semantics. A blanket replacement of `is_active` with a single current-date check would incorrectly reject future planning and historical records.
- Implementation direction: introduce a shared, company-scoped employment-period evaluator with explicit effective-date/interval semantics and optional employee-row locking; then migrate endpoint families by operation type, adding targeted regressions for future commencement, period boundaries, termination, rehire gaps, historical attribution and no-period identities. Do not bulk-edit the remaining `is_active` checks until each route's effective date and historical/future behavior is established.
- No code was changed in this design pass. This is a confirmed model-level requirement and implementation plan, not a claim that all endpoint eligibility checks are already resolved.

## Inventory tool issue versus employment termination race

- A further termination race was found in the physical stock-issue workflow. The receiving employee was checked with a raw SQL SELECT for `is_active`, but the employee row was not locked. A stock issue could therefore validate an active recipient while employment closure concurrently checked that employee's tool custody, found no issued asset, and committed termination before the issue created the custody record.
- Replaced the unlocked raw query with a company-scoped ORM lookup using `FOR UPDATE`, extracted as `_active_stock_issue_recipient`. This uses the same employee-first lock order as employment closure and prevents an issue from being posted to a former employee after closure passes its custody check.
- Added a focused query-contract regression asserting the employee/company/active filters and PostgreSQL row lock. Guarded local validation at `7f66f2594761e3a60b3af246a1ffb0b8a628e323`: **2 passed, 253 deselected in 16.14s** covering the lock contract and full stock-issue workflow; database safety check passed.

## Date-aware employment eligibility review

| Finding | Result | Reconciliation |
|---|---|---|
| EMP-001 | **Partly remediated; route coverage and validation remain in progress** | Employee identity and employment-period dates were not consistently distinguished. A future-dated onboarding or rehire can leave `Employee.is_active` true before commencement, while several employee-bound assignment and work routes checked only that flag. Added `app/services/employment_eligibility.py` with inclusive, date-aware point and interval checks. Historical work remains eligible when its date falls inside a closed employment period. A migration-added `employment_legacy_compatibility` marker explicitly identifies pre-lifecycle employee rows without periods. Only marked, active legacy rows receive fallback for point-in-time activity on/before today and assignments that start no later than today; new identities and generic reactivations without an employment period do not. The migration invents no commencement dates. |

### Implemented source coverage

- Standalone employee creation now leaves an identity inactive; onboarding remains the route that creates the initial dated employment period.
- Core employment assignments, attendance work entries, project-team appointments and handovers, operational-plan stage/activity/milestone responsibilities, training programme responsibility, training session trainers, training participation, training attendance and supervised-work participants/supervisors now validate the relevant employment date or interval.
- Operational task assignment and task start, task contributor addition, task progress/completion attribution, employee operational authorisation grants, machinery operator and supervisor appointments, machinery workshop activity, preventive-maintenance completion and labour attribution, safety incident/hazard actors and assignees, corrective-action assignments and verifications, stop-work and restriction actors, and inventory receipt/request/issue/return, transfer dispatch/receipt/discrepancy, stock count/adjustment, missing-tool recovery and tool custody now use the shared date-aware rule. Attendance work-entry mutations also lock the employee row before validating employment on the work date.
- The employee row remains the serialization point for lifecycle writes. The helper checks the period after the employee has been loaded/locked by the calling workflow.
- Migration `c7e9a1b3d5f0` adds `employees.employment_legacy_compatibility`, marks pre-existing employee rows without periods, and defaults all new rows to false. This preserves the existing data without fabricating hire dates and prevents a new identity or generic reactivation from silently using the legacy fallback.
- Future-dated rehire remains supported. The employee identity may exist before commencement, but the new helper denies activity before the period start and permits it on/after the inclusive start date.
- The first regression tests cover inclusive period boundaries, historical corrections after separation, explicitly marked legacy compatibility, rejection of an unmarked identity without a period, a future-dated rehire, and endpoint-level rejection of project-team/core assignment dates before a future employment start. The migration-integrity test now expects the new single Alembic head and checks the model/database compatibility column.

### Remaining work

- Continue the route inventory for every employee-bound create, assignment, approval and actual-work path. In particular, review remaining employee-bound endpoints outside the current workforce, safety, training, machinery and inventory modules. Recheck the safety workflows against their endpoint tests after local validation.
- Review the legacy compatibility backfill against a production-like dataset. It marks pre-existing employees with no period without inventing a commencement date; the fallback remains limited to active employees and assignments that commence no later than the current date; future commencement still requires a dated period.
- Review the generic employee reactivation route alongside the identity-only creation path; it must not become an alternate way to establish employment without a period.
- Add endpoint-level regression coverage for future-start hires and rehires across the remaining affected modules, then run a consolidated guarded local test batch.
- Local validation is **pending**. The available local checkout was detached and contained pre-existing untracked user files. The guarded test command stopped before fetching, switching branches or changing any file. No untracked file was touched or removed. Desktop Commander allowance remains reserved for the eventual safe test batch.

- Latest GitHub comparison after date-aware employment work: **3,999 commits ahead of current main and 12 behind**, with **214 changed files** from merge base `20bf32e90d3cb2b786c04d52433dd1d5780f635d`; current main remains `e09e81753936e3318d0ffea0349c040f32342418`. The comparison still shows the branch's 965-line historical `Development_Workflow.md` as an added file against main's independently added 97-line authoritative copy. Preserve main's copy during integration. No PR, CI, rebase, or merge action was taken.


## Phase 2/3 focused verification checkpoint

At the current audit-branch checkpoint, the following focused local regressions passed with `DATABASE SAFETY CHECK PASSED`:

- 4 migration-integrity checks passed against the expanded 58-table inventory: one Alembic head, PostgreSQL-safe trigger identifiers, UPDATE/DELETE/TRUNCATE rejection across all 58 histories, and production-role revokes. The 58-table inventory, including the immutable audit log, passed the final migration-integrity rerun.
- 12 safety regressions: hazard assessment chronology, corrective-action completion/verification, investigation finding review, investigation conclusion, formal incident closure, stop-work resumption, and emergency contact/landing-zone/evacuation/procedure verification.
- 3 sync serialization tests: one successful retry after SQLSTATE `40001`, a bounded HTTP 503 after a second conflict, and a two-session PostgreSQL reproduction of the concurrent-update serialization failure.

The first combined run exposed fixture-cleanup gaps and test timelines that exceeded the new future-skew allowance. Those were corrected, and the affected six safety regressions passed on the follow-up run. **19 focused tests passed** across migration, safety and sync groups. This is focused verification, not a full backend suite. No CI was triggered, no PR was created or updated, and no merge to `main` occurred. `00_Project_Control/Development_Workflow.md` remains unchanged.


## Integration checkpoint and protected control documents

At the latest comparison checkpoint, `audit/claude-findings-remediation` is **4,159 commits ahead and 12 behind** `main`, with 216 changed paths relative to the current main tree. This remains an accumulated branch stack, not a merge candidate.

The authoritative `main` copy of `00_Project_Control/Development_Workflow.md` is 97 lines, blob `d562239d4a2394c4da30dc2039f55201a4122232`. The audit branch contains a separate 966-line historical copy, blob `7d2c1730e41e9fdd2b47c0fe625daead9724a9c6`. Neither copy was edited. During eventual integration, explicitly retain the current 97-line `main` copy; do not allow the historical branch copy to replace it. Apply the same caution to the branch's historical `Progress_Log.md` copy. No PR, CI run or merge was initiated.


## Supplemental cross-module employee-route review — 2 January 2027

- **Employee identity/reactivation:** standalone employee creation deliberately creates an inactive identity without an employment period. The generic activate/deactivate helper locks the employee row and refuses either operation once employment history exists, directing separation and rehire through the employment lifecycle routes. Reactivating an identity with no employment history does not create a period; the shared employment-eligibility service still denies operational activity for a newly created, unmarked identity. Existing API coverage exercises identity-only deactivate/reactivate. No bypass found.
- **Overtime:** creation requires a present attendance record, an assignment covering the attendance work date, and an exact matching attendance work entry for the employee and saved allocation. Overtime approval, correction and reconciliation operate on that historical work record and enforce its saved site/department/project permission scope. A current-employment check would incorrectly block legitimate post-employment correction and approval of work performed during a valid employment period. No additional current-employment gate was added.
- **Documents:** the document-target resolver currently allowlists project, operational-task and safety-incident targets; it has no employee-target route. Employee document confidentiality therefore remains outside this endpoint family rather than being an unreviewed employee-ID lookup.
- **Compensation/pay rates:** employee-specific pay-rate creation currently checks the employee's active flag and rate overlap but does not bind the rate interval to an employment period. The existing confirmed decisions require employee-plus-position-specific effective-dated rates and historical manageability after deactivation, but do not state whether an individual rate carries across a rehire gap. The employee/employment data model says employment periods hold the terms applicable during each period, which suggests a relationship, but does not settle the carry-forward rule. **Policy question retained; no code change made:** should a prior employee-position rate remain applicable to a later rehire period unless explicitly replaced, or must a new rate be recorded for each employment period? Do not silently choose either behaviour.



## Supplemental sync-delivery source review — 2 January 2027

- Reconciled the current registry and delivery implementation: **40 unique entity policies, 39 scope kinds, every scope kind has a resolver, and every policy entity has a serializer branch**. This confirms structural coverage only; it does not replace the remaining line-level review.
- Manually reviewed the shared company/site/project location-grant predicates, project visibility predicate, employment-assignment scope predicate, tool-asset visibility predicate, and the task, task-assignment-history, contributor and workforce-requirement serialization-context builders.
- Reviewed the corresponding employee, employment-history, employment-assignment, project-team, task, task-history, contributor, workforce-requirement and selected inventory scope branches. The reviewed queries retain company predicates, withhold whole multi-location stock transactions when any non-null endpoint is outside scope, and use parent-project scope for project-owned aggregates.
- Reviewed the corresponding serializer branches. Employee projections omit private personal fields; employment-period/status projections omit actor and free-text reason; task employee references are independently redacted when employees.read does not authorise the referenced employee; task plan/location/catalogue references are separately visibility-filtered. The final serializer checks exact equality with each policy's delivery_fields, rejecting unregistered extra or missing fields.
- **No confirmed scope or serializer defect found in the reviewed sections.** Remaining manual work: finish the inventory scope branches and aggregate serializers, then complete the snapshot/delta path review, including tombstone filtering and cache invalidation. Existing focused sync tests remain supporting evidence, not a substitute for that source review.



## Sync policy and integration reconciliation — 2 January 2027

### Defensive policy correction

- Changed the SyncEntityPolicy default for inbound delivery from permissive to fail-closed.
- Preserved the existing intended inbound exceptions explicitly: employee and project. All other registered entities remain inbound-disabled; all 40 initial Android delivery policies remain disabled.
- Added a regression test proving that a future policy created without an explicit inbound flag is disabled by default, and that employee/project remain the only inbound-enabled policies.
- This changes no current entity's effective inbound permission. It removes the unsafe default for future registry additions.

### Sync test and fixture corrections

- The first broad run of tests/test_sync_policy.py and tests/test_sync.py produced 162 passed, 2 failed and 85 teardown errors. Investigation separated stale test assumptions from test-fixture cleanup defects; no production append-only guard was weakened.
- Updated the Android delivery entitlement test to enable the project policy only within that test, because production intentionally disables Android entity delivery for every initial policy.
- Updated the employee/assignment scope-refresh test to use the current onboarding, employment-close and rehire lifecycle. It now exercises a real active employment period and checks that private middle-name data never enters employee sync payloads.
- Updated isolated API-test cleanup for append-only machinery meter corrections, external service records, inspection checklist templates, reference-data item versions and project management decisions. The project-management decision trigger is also held disabled during parent-project cleanup because its statement-level trigger fires on the cascading DELETE even after child rows have been removed.
- Production append-only triggers remain enabled. Trigger disabling is confined to the test fixture's isolated cleanup and is reversed before the fixture completes.
- Post-fix focused validation passed: **5 passed in 26.24s**, covering the Android entitlement epoch, employee/assignment scope refresh, task-parent delivery, sync-device registration and machinery external-service history. Database safety check passed for camp_operations_test / campops_test / 127.0.0.1:5433.
- Final broad validation: **164 passed in 230.36s**, zero failures and zero teardown errors across tests/test_sync_policy.py and tests/test_sync.py. The test-session safety guard verified the actual SQLAlchemy engine and PostgreSQL connection against camp_operations_test / campops_test / 127.0.0.1:5433 before allowing execution.
- Python compileall passed for app and tests; git diff --check passed. The isolated test worktree was left clean after removing its temporary virtual-environment symlink.

### Main-branch divergence and protected project-control files

- The common merge base is 20bf32e90d3cb2b786c04d52433dd1d5780f635d. At comparison time, main contained 12 commits not present on this audit branch; the only main-side changed paths were Development_Workflow.md and Progress_Log.md.
- The current main Development_Workflow.md is the 97-line document with blob SHA d562239d4a2394c4da30dc2039f55201a4122232. The audit branch contains an older 966-line document with blob SHA 7d2c1730e41e9fdd2b47c0fe625daead9724a9c6. **Preserve the current main copy byte-for-byte during integration. Do not restore the older audit-branch copy over it.** Neither version was edited during this audit.
- The 12 main-side commits add 57 lines to Progress_Log.md in four entries: 19 December machinery fuel issue project summary reporting; 29 December evacuation supersession endpoint currency-status pair distributions; 29 December evacuation arrangement endpoint verification-status pair distributions; and 31 December safety hazard overdue risk review register.
- Those 57 lines were copied verbatim into the audit branch Progress_Log.md so that none of the main-side history is lost. Integration commit: a1cc7310c0edf40888a307072a763f5319047526.
- No pull request was created, no GitHub Actions or CI workflow was triggered, and no merge to main was performed.

### Remaining sync audit work

- Finish line-level review of the remaining inventory scope branches and aggregate serializers.
- Complete the snapshot/delta review, including tombstone handling, stale delivery-ledger invalidation, page acknowledgement and parent/child ordering.
- Reconcile the remaining Phase 2 and Phase 3 Claude findings against current source and tests.
- Recheck main divergence and preserve the current main workflow document during eventual integration. Do not merge until the audit findings and required local verification are complete.


- Read-only pull-request review found no open PR for audit/claude-findings-remediation. Existing draft PR stack remains untouched; no PR was created or updated.


## Supplemental inventory and replica delivery source review — 2 January 2027

### Inventory scope and aggregate projections

- Completed a line-level pass over the inventory branches in `build_sync_entity_scope_statement`: catalogue items and locations; posted stock transactions; stock requests and reservations; reorder thresholds and acknowledgement events; goods receipts, counts, adjustments and container reclassifications; issues and returns; transfers, transfer receipts and discrepancies; and individually tracked tool assets, events, custody handovers and missing investigations.
- The selectors retain company predicates and the corresponding inventory read grant. Location-owned records use the caller's company/site/project location grants. Posted stock transactions are withheld as a whole if any non-null line endpoint is outside the caller's stock-read scope. Transfers and their child receipt/discrepancy records require visibility of both source and destination locations. Tool events inherit the current asset's visibility; tool assets resolve through current location, current project, or company-level visibility when neither is assigned.
- Reviewed the corresponding aggregate projection modules and serializer dispatch. Child lines are emitted in stable order; free-text notes, reasons, approval details and user-actor fields are excluded where the entity contract specifies. The final serializer checks exact equality between emitted keys and each policy's `delivery_fields`, preventing accidental extra fields. Employee reference UUIDs intentionally present in inventory business projections remain a separate privacy-policy consideration; they are not names or personal profile fields.
- Existing regression tests cover the explicit inventory projection allowlists and SQL scope predicates. Several inventory scope tests compile and inspect SQL rather than executing every inventory query against PostgreSQL; this remains a test-depth limitation, not a confirmed defect.

### Snapshot and delta control flow

- Reviewed the Android and GM API route boundaries together with the snapshot, delivery-ledger and scope-resolution services. Snapshot creation starts only after the authentication preflight transaction is ended and a fresh PostgreSQL `REPEATABLE READ` transaction is established; the device credentials, user/session and membership are revalidated inside that transaction.
- Snapshot manifests are persisted as immutable, ordered projections with a canonical digest, bounded item/byte limits, fixed-size pages and page-read receipts. Page reads revalidate the device entitlement; Android pages additionally recompute the current authorised manifest. Acknowledgement checks every required page receipt, stored row count and digest, the client-supplied digest/count, and the current entitlement before activating the snapshot revision as the delta watermark. Expired/terminal snapshot payload cleanup is bounded.
- Android delta scanning is bounded and ordered by company revision. It resolves each current record through the database scope selector, never copies raw outbox payloads into the delivery ledger, and serializes an explicit current projection. A create cannot initialise an entity that the device has never cached through an update. A previously delivered deletion or loss of scope forces a cache-replacing snapshot; unissued, non-contiguous or stale-epoch acknowledgements are rejected. Date-boundary scope reconciliation accounts for employment-assignment visibility changes that occur without a write.
- GM delivery is a distinct full-company path. Snapshot and delta operations require `sync.replica.full` plus the complete set of company-level domain read grants. GM delta events are checked against registered schema and field contracts; Task child events are held until their parent Tasks are installed, and actor identities are suppressed from Task event envelopes. Snapshot/delta cursor transitions are bounded by the snapshot revision and delivered/acknowledged revision checks.
- No confirmed defect was found in this source-level pass. Android entity delivery remains disabled for every initial policy, so this review is not a release approval or evidence of an end-to-end Android recovery. The GM path still requires a dedicated audit of mutation-to-outbox coverage for every entity family and a controlled recovery test with the actual desktop replica. Inventory query execution coverage should also be expanded before any corresponding Android policy is enabled.



### Outbox producer inventory

- The policy registry contains 40 entity types. The central `sync_events.py` layer has 34 typed producer helpers; grouped helpers cover the organisation reference records, project relationships and inventory-control families, while the tool-event helper emits both the asset-state and immutable event records. The mapping covers all 40 registered entity types.
- A repository-wide search of the isolated audit worktree found the low-level `record_sync_outbox_event` writer used only by the central producer service (apart from its own implementation). API producers call the typed helpers from organisation/reference-data, employment/workforce, project/team, operational-task and inventory route modules. This keeps payload construction centralised and makes each event transactional with the calling mutation.
- This is a producer/call-site inventory, not yet proof that every state-changing branch emits exactly one event. The next source-review pass remains route-by-route, concentrating on less-common corrections, cancellations, terminal transitions and secondary effects, then comparing those paths with their outbox regressions. No additional code change was justified by this inventory alone.



### Deliberate non-replicated reporting and notes

- Reconciled the apparent write routes without a direct event-helper call against the existing design decisions. Employee activation/deactivation delegates to the shared `_set_employee_active` helper, which emits the employee `is_active` update in the same transaction; it was a parser false positive, not a missing producer.
- `OperationalTaskProgressUpdate` is intentionally excluded from sync under section 13.14 of `Sync_Parent_Child_Visibility_and_Cache_Purge_Design_20261202.md`. Its free-text fields can contain personnel, medical, safety or disciplinary information; a stripped projection would be operationally hollow. Do not add a raw progress-update event.
- `OperationalTaskCompletionReport` is likewise intentionally excluded as a report body. The task's status/completion transition is emitted, but a future narrow completion-decision aggregate remains a separate design item requiring explicit create and verify/return transition events without narrative, evidence or actor identity. Task status history is not a substitute for that aggregate.
- Inventory tool investigation progress notes are intentionally not replicated under the tool lifecycle design. They remain server-side notes, not missing sync entities.
- No unexpected missing event producer was confirmed in the reviewed write routes. The route-by-route inventory still needs to be completed across the wider backend before claiming complete mutation coverage for the GM stream.


### Machinery safety-restriction target locking

- A further concurrency review found a check-versus-insert race for machine-target restrictions. The shared evaluator used `FOR UPDATE` on matching restriction rows, but that cannot lock a restriction row that does not exist yet. A concurrent machine release/status transition could therefore observe no restriction while a new restriction was being inserted.
- Added `lock_machine_safety_targets`, which locks company-scoped MachineryAsset rows in stable ID order before a machine-target restriction is inserted. Machinery defect assignment/transition, repair transition and operational-status recording now acquire the same asset row lock before the restriction check; machinery operator assignment already used this lock order. This serializes new machine restrictions against those safety-sensitive operations without weakening any restriction rule.
- Added a PostgreSQL-dialect query-contract regression for the company-scoped ordered target lock and the machinery asset lock helper. Guarded local validation at the resulting branch checkpoint: **2 passed in 12.34s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`; `compileall` and `git diff --check` passed.
- This is a targeted machine-scope correction. Concurrency ordering for newly inserted employee, project and location restrictions still needs a separate target-type review; do not infer that every multi-target restriction path has now been serialised.


### Repair labour and handover serialization

- The workshop route review found a second lifecycle race: repair labour recording locked the repair but only read the mechanic assignment, while assignment closeout locked the assignment before the repair. A concurrent backdated closeout could therefore leave a labour interval outside the assignment. The closeout route also did not reject an end time earlier than an already-recorded labour interval.
- Changed assignment closeout to lock the repair first and then the assignment, matching labour recording. Labour recording now locks the covering assignment row. Closeout checks every labour interval for that mechanic on the repair and rejects an end time that precedes any recorded interval's finish. This also gives the two workflows a consistent repair-then-assignment lock order.
- Repair handover now locks the machine asset before the repair row, matching the machine safety lifecycle order and preventing an opposing repair/defect lock sequence from bypassing the shared asset serialization point.
- Added a regression to the existing labour lifecycle test for premature assignment closeout. Guarded validation on the latest source checkpoint: **6 passed in 28.73s**, including the machine-target lock, restriction lifecycle, labour closeout, mechanic assignment, full repair release/handover sequence and linked-defect closeout tests. Database safety check passed; `compileall` and `git diff --check` passed.


### Inventory return posting integrity and migration-lineage reconciliation

- The isolated test database was already at revision `b7d2e4f6a8c1`, which was absent from the audit branch. Traced it to two direct successors of the audit branch's `d9f4a6c2e810` head on `fix/stock-issue-employment-eligibility-test`: `a9d3e7c1f5b2` (nullable employee attribution for machinery defect lifecycle events) and `b7d2e4f6a8c1` (document-version upload lifecycle guard). Ported those two migration files only, preserving their original revision IDs and order; no off-chain branch was merged. Updated the ORM model nullability to match `a9d3`.
- The stock-return posting trigger counted only returns whose header status was `posted`, even though acknowledgement advances a physically posted return to `acknowledged`. The API-level draft calculation already counted both states, but the database posting guard did not. Added migration `b8d2f4a6c910` after `b7d2` so the trigger continues counting both `posted` and `acknowledged` returns against the original issue quantity.
- Extended the inventory API regression to acknowledge the first return before attempting to post a previously-created overlapping draft. This proves the database trigger retains the acknowledged quantity in its cumulative limit. The guarded inventory/transfer/fuel batch passed **2 tests in 24.14s** after migration application. The first schema check then exposed the ORM nullability mismatch described above; after aligning the model, the machinery release/handover regression passed (**1 passed in 12.87s**) and `alembic check` reported **No new upgrade operations detected**. `compileall` and `git diff --check` passed.
- The local test database is now at `b8d2f4a6c910`, and the audit branch has a single Alembic head at that revision. The earlier migration attempt stopped safely before any change; the later guarded upgrade applied only the intended `b7d2` to `b8d2` migration.


### Hazard restriction lock order and assignment transition correction

- The safety restriction creation path also linked an optional hazard while locking the imposing employee first. Hazard assessment and assignment workflows lock the hazard row before the employee row, creating an opposing lock order when both operations involved the same employee and hazard. Reordered restriction creation to lock machine targets first, then the linked hazard, then the imposing employee. This aligns the hazard/employee order with the existing hazard workflows while preserving the machine-asset serialization point.
- The hazard status-change endpoint had a separate runtime defect: it assigned an ORM `Employee` instance to the UUID foreign-key field and repeated the same mistake in the append-only assignment event. Both now persist `assignee.id`. The existing hazard-assignment regression exposed the issue during this pass.
- Guarded validation after the correction: **5 safety tests passed in 16.89s** across machine target locking, restriction approval/clearance, hazard risk assessments, hazard assignment chronology and hazard status transitions. `alembic check` reported **No new upgrade operations detected**; `compileall` and `git diff --check` passed.


### Complete incident and hazard event-time coverage

- A route-by-route audit found missing future-time validation on incident creation (`occurred_at` and `reported_at`), incident assignment, evacuation activation, incident status transitions, corrective-action creation/reassignment, finding creation/observation/supersession, hazard reporting, hazard status transitions and hazard assignment. Added the shared five-minute future-skew validator to all of these mutation routes. Future planning fields such as corrective-action `due_at` and hazard `review_due_at` remain intentionally unrestricted.
- Added a source-level coverage regression listing every incident/hazard mutation route that must invoke the shared validator. Existing lifecycle tests were moved to historical event timestamps where they were previously relying on future-dated records. Finding supersession remains constrained to occur after both finding records were actually recorded; its test now uses a near-current timestamp within the five-minute allowance.
- The same hazard lifecycle review corrected the ORM-object/UUID assignment defect and added a row lock to the legacy hazard status-change route. Validation: the 13 targeted incident/hazard API regressions all passed across the initial run and focused follow-up; the new route-coverage test also passed. `alembic check` reported **No new upgrade operations detected**; `compileall` and `git diff --check` passed.


## 2 January 2027 latest audit checkpoint

- Latest GitHub comparison: `audit/claude-findings-remediation` is **4,159 commits ahead and 12 behind** `main`, with **219 changed paths** from merge base `20bf32e90d3cb2b786c04d52433dd1d5780f635d`. This remains an accumulated branch stack, not a merge candidate.
- `main`'s authoritative `00_Project_Control/Development_Workflow.md` remains 97 lines, blob `d562239d4a2394c4da30dc2039f55201a4122232`. The audit branch's historical copy remains 966 lines, blob `7d2c1730e41e9fdd2b47c0fe625daead9724a9c6`. Preserve the main copy byte-for-byte during integration.
- The test database is aligned with the audit branch's single Alembic head `b8d2f4a6c910`; `alembic check` reports no model/schema drift. No pull request, CI workflow, rebase or merge was initiated.


## Consolidated verification checkpoint

- Final focused consolidation after the machine restriction, repair labour, inventory return, migration-lineage, hazard assignment and event-time corrections: **22 passed in 65.03s**. The run covered 16 safety/hazard cases (including the route-level future-time guard inventory), four machinery lifecycle cases and two inventory/fuel cases.
- The same guarded run confirmed the test database at `b8d2f4a6c910` (single Alembic head), `alembic check` returned **No new upgrade operations detected**, and `compileall` plus `git diff --check` passed. No PR, CI, rebase or merge was initiated.
- Latest comparison: **4,159 ahead / 12 behind**, 219 changed paths from merge base `20bf32e90d3cb2b786c04d52433dd1d5780f635d`. `main`'s workflow remains blob `d562239d4a2394c4da30dc2039f55201a4122232` (97 lines); preserve it unchanged during integration.


### Training attendance final-state and concurrency correction — 2 January 2027

- The training route review found that session attendance rejected withdrawn participants but still allowed attendance to be added after a participant had received a completed or unsuccessful final outcome. Participation transitions accept changes only from the enrolled state, so the attendance path was inconsistent with the lifecycle.
- Attendance now locks the programme participation row before checking its state and accepts new attendance only while the participant remains enrolled. The row lock serialises attendance against a concurrent final-outcome or withdrawal transition.
- Expanded the existing training API regression with a second completed session and verified that a participant whose outcome is already final cannot receive a late attendance record.
- Guarded local validation passed: **1 passed in 14.17s**. The run printed **DATABASE SAFETY CHECK PASSED** for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`; `alembic upgrade head` completed, `alembic check` reported **No new upgrade operations detected**, and `compileall` plus `git diff --check` passed. No migration was required.
- Source/test commits: `0594f616badc7831c429a49b0cca5f2f46340f28` and `2195972202a23618826653df3c0b44c683fd3370`.
- This is a focused lifecycle correction, not completion of the wider training authorization review.


### Historical supervisor-authorisation interval validation — 2 January 2027

- The supervised-work endpoint checked only the authorisation's current `status`. That incorrectly rejected legitimate work performed before a later suspension/withdrawal, and a current active status after restoration could not by itself prove that the authorisation had remained active throughout an earlier work interval.
- Supervised-work validation now reconstructs the grant state from the append-only authorisation event history across the complete recorded interval. It respects the grant's effective start and expiry dates, applies suspension/restoration/withdrawal transitions using their effective dates and recorded event timestamps, and locks the authorisation row while evaluating it. Later events no longer rewrite the validity of earlier work; any suspension or withdrawal intersecting the work interval blocks the record.
- Expanded the training API regression with a synthetic suspension boundary. Work completed before suspension remains recordable; work during the suspended period is rejected. The test also retains the completed-participation attendance regression.
- Guarded local validation passed: **1 passed in 10.85s**. The run printed **DATABASE SAFETY CHECK PASSED** for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`; `alembic upgrade head` completed, `alembic check` reported **No new upgrade operations detected**, and `compileall` plus `git diff --check` passed. No migration was required.
- Source/test commits: `11f2f763ed49d35d1f99cda73ce585cab770468d`, `0fbe3c114f9cfbb73632ea64b8b5d80fdfd4fd14` and `19309f1cb12c5d53832ffcc6376f41ca3d52d774`.
- This corrects the supervised-work historical check only. Other consumers of operational authorisations still require a separate review of whether they need current-state or historical-state evaluation.


### Document archive and resumable-upload lifecycle correction — 2 January 2027

- The document API review found that an upload session created while a document was active could remain open after the document was archived or withdrawn. Chunk uploads and finalisation did not re-check the parent document lifecycle, so an incomplete upload could continue against a terminal document.
- Archiving/withdrawing a document now locks and fails its open/assembling upload sessions, transitions the corresponding uploading versions to failed, and records a per-session audit event. Quarantined/verified sessions are deliberately preserved so idempotent finalisation can still recover or re-enqueue malware scanning after archival.
- Upload mutations now acquire locks in a consistent document → session → version order. Session lookup first discovers the parent document, locks it, then re-reads and locks the session. New-session creation now uses the same order, avoiding the previous version/session lock inversion with concurrent chunk/finalise/archive operations.
- Added a regression proving that an incomplete upload is cancelled when its document is archived, later chunks/finalisation are rejected, and no scan job is created. The existing quarantine test now archives the document before retrying finalisation, proving quarantined scan recovery remains idempotent.
- Guarded local validation passed: **4 passed in 22.63s**. The run printed **DATABASE SAFETY CHECK PASSED** for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`; `alembic upgrade head` completed, `alembic check` reported **No new upgrade operations detected**, and `compileall` plus `git diff --check` passed. No migration was required.
- Test fixture cleanup now bypasses the append-only DocumentVersion guard only for isolated test-company teardown; the database guard remains enabled in application operation. The direct upload-ledger fixture now supplies complete quarantine provenance before attempting the protected transition.
- Source/test commits: `0f7d18206d85570581178b22baf5ed7619b1783f`, `c34dde0e11da681fb51539a3081695b3ef9dce63`, `4e50281e910ace6fc1b217ef515f54d0983f2d11` and `58e350b1b5b2c5b73264373b3ec0f8e630f508cc`.


### Open training lifecycle policy decision — 2 January 2027

- `transition_training_programme` currently permits cancellation while participation rows remain enrolled, but `transition_training_participation` rejects further changes once the programme is cancelled. This can leave enrolled participants permanently stranded on a terminal programme.
- No automatic participant withdrawal has been introduced because that would create an unapproved actor/reason/outcome policy. Before this area is merge-ready, decide whether cancellation must be blocked until every participant has an explicit final outcome/withdrawal, or cancellation should atomically withdraw all enrolled participants with an auditable cancellation reason. The current behaviour remains unchanged pending that policy decision.


## CLAUDE-016 follow-up — 2 January 2027

- The current audit branch already had row locks on both hazard mutation endpoints: `_hazard_or_404(..., lock=True)` is used by both `transition_safety_hazard` and `change_safety_hazard_status`. This supersedes Claude's older-snapshot observation that neither endpoint locked the hazard row; the lost-update race from that specific missing-lock condition is addressed.
- The remaining discrepancy was real: the `/transitions` route rejected reopening a resolved hazard, while the legacy `/status` route allowed `resolved → under_assessment`. The approved hazard lifecycle specification explicitly permits reopening when later evidence shows the risk remains, while retaining the earlier resolution in audit history.
- Updated `/transitions` to permit the same reopen transition, clear only the current resolution fields, and include the previous resolution in the transition audit event. Closed hazards remain terminal. The existing `/status` route's behaviour is unchanged.
- Extended the `/transitions` lifecycle regression to reopen after resolution, resolve again, close, and assert that the first resolution remains present in the reopening audit record.
- GitHub source/test commits: `00f313727e7b80640eca5a1af51c69155576f93b` and `6d59e9f3076bafe6b3fbe2a470db9150ee7f27f4`.
- **Initial checkpoint status:** local PostgreSQL validation was pending when this note was first written. It was subsequently completed: the focused lifecycle test passed, the hazard-filtered safety subset passed 8 tests, and the full safety module's 67 passing tests plus the two corrected targeted regressions establish 69 passing tests across the full and targeted runs.


## Audit continuation checkpoint — after combined Phases 1–5 review

- The consolidated Claude report is based on the older bundle tip `d65afbe4ce70516b9150d4656f23ce2a392e09b3`. Findings have been checked against the current audit branch, not accepted as instructions to redesign the product.
- **CLAUDE-016:** the current branch already had row locks on both hazard status mutation routes. The remaining difference in reopen behaviour was corrected on `/transitions` to match the approved lifecycle specification: reopening from resolved to under assessment clears only the current resolution fields and preserves the prior resolution in the audit event. PostgreSQL validation subsequently passed (1 focused lifecycle test; 8 hazard-filtered tests; 67 other safety-module tests plus two corrected targeted reruns).
- **CLAUDE-017:** no operating-timezone implementation was introduced. The repository has no recorded authoritative company/site time-zone decision, and choosing one would change business-date semantics across multiple modules. Added `Q-ARC-010` to the Open Questions Register for an explicit decision before implementation.
- **CLAUDE-006:** added `Q-SEC-001` to record the need for an operation-by-operation separation-of-duties policy. Existing independent-actor controls remain in place; no blanket rule was invented.
- **Training cancellation:** added `Q-TRN-001` because programme cancellation can strand enrolled participants, and the correct withdrawal/outcome policy is not established.
- **Rehire pay-rate continuity:** added `Q-PAY-006` because the intended carry-forward rule across employment gaps is not established.
- The audit branch now compares as **4,165 commits ahead / 12 behind** `main`, with **220 changed paths** from merge base `20bf32e90d3cb2b786c04d52433dd1d5780f635d`. This remains an accumulated branch stack, not a merge-readiness signal.
- Desktop Commander allowance remains at **83%**. No local test, PR, CI, rebase or merge was initiated during this continuation.


## CLAUDE-015 / CLAUDE-012 replica-track spot check — 2 January 2027

- The replica/backup work remains deliberately outside the current backend audit branch. A read-only spot check of the separate `feat/backup-publication-hardening` branch shows its backup publication has moved from hard-link publication to same-directory `os.replace` for the database and manifest, and its outer exception handler preserves the original exception instead of suppressing it. This appears to address the backup-side publication/error-reporting concern in Claude's older snapshot, subject to review of no-overwrite race semantics and the branch's tests.
- The separate `feat/replica-encrypted-backup-restore-staging` branch still publishes the staged restore with `os.link(..., follow_symlinks=False)` and wraps generic failures with `from None`. CLAUDE-015 therefore remains open for restore publication. A filesystem without hard-link support can still fail with an unhelpful generic error.
- No replica branch was merged or modified. Complete the dedicated replica/backup audit before integrating this track; inspect the later directory-anchoring and rollback branches together rather than applying a one-file fix in isolation.
- The backup-hardening branch explicitly requires a POSIX installation lock and imports `fcntl`. That is consistent with Claude's Windows release-gate concern, not with DEC-083's confirmed Windows desktop target. Windows remains a release gate for the replica engine until its locking, filesystem-permission and key-store adapters and Windows tests are complete.


## CLAUDE-017 deeper source inventory — 2 January 2027

A read-only inventory of the current audit worktree confirms **45 calls to `date.today()` across 19 backend application/schema/service files**, plus **8 SQL `CURRENT_DATE` calls across 5 backend files**. These are not all defects by definition: several are intentional defaults for date-only business rules. They are, however, dependent on the host process's local timezone or database session timezone and should be classified and migrated consistently once the authoritative operating-timezone rule is decided.

Verified current-branch locations:

| File | Occurrences | Relevant behaviour |
|---|---:|---|
| `app/api/employee_authorisations.py` | 2 | Effective authorisation status and current-date calculations |
| `app/api/employee_qualifications.py` | 1 | Qualification validity status |
| `app/api/employment.py` | 1 | Employment lifecycle date default/validation |
| `app/api/inventory.py` | 3 | Current appointment and Team Clerk eligibility |
| `app/api/machinery_maintenance.py` | 2 | Maintenance effective-date validation and due-status calculation |
| `app/api/machinery.py` | 4 | Competency review and operating-authorisation expiry status |
| `app/api/operational_plans.py` | 1 | Default planned start date |
| `app/api/operational_plan_structure.py` | 7 | Default plan/revision start dates during create/update/merge paths |
| `app/api/operational_tasks.py` | 2 | Default task dates and assignment validation |
| `app/api/organisation.py` | 2 | Current site and department assignment scope |
| `app/api/project_handovers.py` | 2 | Handover date validation and finalisation eligibility |
| `app/api/project_locations.py` | 2 | Current location assignment scope and history default |
| `app/api/project_relationships.py` | 2 | Current relationship scope and history defaults |
| `app/api/project_teams.py` | 4 | Current team membership, effective appointment and future-start checks |
| `app/api/safety_emergency_evacuation_arrangements.py` | 5 | Arrangement evaluation, review and currency calculations |
| `app/api/safety_emergency_landing_zones.py` | 1 | Landing-zone current verification status |
| `app/api/safety_emergency_response_procedures.py` | 1 | Current response-procedure date evaluation |
| `app/schemas/employee_experience.py` | 1 | Reject future experience dates |
| `app/services/employment_eligibility.py` | 2 | Effective employment/assignment eligibility |

The highest operational priority is not a mechanical replacement of every call. First define whether the company has one authoritative operating timezone or whether each camp/site has its own. Then introduce one shared business-date provider, inject it into request/service logic where practical, and test date boundaries immediately before/after midnight in the selected timezone. Keep UTC-aware timestamps for event instants; do not confuse those with local business dates. Database-side `CURRENT_DATE` use must be reviewed against the same rule before any blanket change.

No code changes have been made for CLAUDE-017. The operating timezone is still an explicit policy decision under Q-ARC-010.

### Database-side current-date dependencies found in the same review

The source inventory also found 8 calls to SQL `CURRENT_DATE` via SQLAlchemy `func.current_date()` across 5 backend files:

| File | Occurrences | Relevant behaviour |
|---|---:|---|
| `app/authorization.py` | 1 | Date-bounded workforce scope |
| `app/api/assignments.py` | 2 | Current employment assignment filtering |
| `app/services/sync_delivery.py` | 2 | Current assignment scope in sync delivery |
| `app/services/sync_snapshot.py` | 1 | Records the date of snapshot scope validation |
| `app/services/sync_delivery_ledger.py` | 2 | Determines whether daily scope validation is due and records its date |

This means the confirmed review surface is **53 current-date dependencies across 24 backend files** (45 Python `date.today()` calls plus 8 database `CURRENT_DATE` calls). This count is the reviewed set, not a claim that every occurrence must be replaced. In particular, PostgreSQL `CURRENT_DATE` follows the database session timezone, while Python `date.today()` follows the host process timezone. A server/database timezone mismatch can therefore produce inconsistent workforce scope and daily sync-scope refresh decisions near midnight.

The eventual implementation should provide one explicit business-date value/rule to both application and database paths, or deliberately set and verify a consistent database session timezone. Include midnight-boundary tests for authorisation scope, assignment visibility and sync snapshot/ledger revalidation. Do not solve this by blindly changing the PostgreSQL server timezone or by substituting UTC dates for operational dates.


## CLAUDE-006 / separation-of-duties policy reconciliation

A further source check confirms that several important independent-actor safeguards already exist. Q-SEC-001 is therefore **not** a finding that the code has no segregation of duties; it records that the rules are module-specific and no complete cross-module approval matrix has been established.

Verified examples on the current branch:

- Operational task completion reports: the authenticated user who submitted a report cannot independently verify that same report.
- Safety corrective actions: the data model requires effectiveness verification by an active employee other than the assigned action employee, with immutable verification history.
- Inventory stock counts: the preparer cannot review their own count; the recorded reviewer must post the reconciliation.
- Inventory stock adjustments: the preparer cannot review their own adjustment; the reviewer must post the adjustment.
- Other inventory flows also distinguish receiving, posting and acknowledgement actors in specific workflows.

These existing distinctions must be preserved. In particular, the stock-count/adjustment rule that the reviewer posts their own reviewed reconciliation is an established two-stage control, not an accidental violation to be "fixed" by imposing a universal third-person posting rule. The open question is to document the required actor combinations per operation, identify gaps against approved policy, and add controls only where the product's existing workflow calls for them.


## Hazard regression execution and additional defect — 2 January 2027

- Ran the guarded local PostgreSQL test for `test_safety_hazard_status_lifecycle_is_ordered_and_audited`. The first execution exposed two test expectation issues: the final record correctly contains the second resolution, and PostgreSQL serializes the audit timestamp using the session timezone offset. The test was corrected to assert the current resolution and compare the preserved audit timestamp as an aware instant rather than requiring a particular offset representation.
- The focused lifecycle test then passed: **1 passed**.
- Ran the complete hazard-filtered subset of `tests/test_safety_incidents.py`. It exposed a genuine unrelated defect in the safety dashboard: `timedelta` was used for 30-day and 7-day date windows but was not imported.
- Added the missing `timedelta` import. The hazard-filtered subset then passed: **8 passed, 61 deselected**.
- Commits: lifecycle test strengthening `e899516efcf57aeaddb852a6b90348b0212e121c`; expected-current-resolution correction `30a81b7cee42b76095e93e52cabcb62e830a60d3`; timezone-offset-safe timestamp assertion `b55108773d6af1374619c597e3cff66d6a61095f`; dashboard import fix `e85aa9c0810f4e8144fea9c12092ba92023ba85d`.
- All executed tests reported `DATABASE SAFETY CHECK PASSED` against `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. The full safety incident test module has not yet been run.


## Verification checkpoint — safety incident module

- The focused hazard lifecycle regression passed after correcting its expected current resolution and making its audit timestamp assertion timezone-offset agnostic.
- The hazard-filtered subset passed **8 tests** after fixing the missing `timedelta` import used by the safety dashboard.
- The full safety incident module produced **67 passed / 2 failed** on its first complete run. Both failures were isolated to test code: one attempted teardown deletion against an append-only assignment-event table without the test-only trigger bypass; the other used timestamps outside the newly enforced five-minute future tolerance. Both tests were corrected and then passed together (**2 passed**).
- Therefore all 69 collected safety-incident tests have passed across the full-module and targeted reruns, although the complete module has not yet been rerun as a single clean invocation.
- `py_compile` passed for the modified safety API and test module. Repository-wide `git diff --check` still reports whitespace-only baseline issues in unrelated files; the authoritative development workflow was deliberately left untouched.


## CLAUDE-018 final reconciliation — 2 January 2027

- The four integrity CHECK constraints identified by Claude are present in the current audit branch through `migrations/versions/f1a7c9d3e620_add_sync_delivery_ledger_check_constraints.py`, revision `f1a7c9d3e620`, parent `a4d9e2f7c1b6`. This is the branch-integrated equivalent of the off-chain `a61d9f3c7b20` migration from `fix/append-only-truncate-protection`; the revision ID and parent differ, but the four constraint definitions match.
- The model also declares the same four constraints. The earlier ledger table-creation migration `fa82c777e08c` created only the delivery-sequence check, so the later `f1a7c9d3e620` migration is necessary and is present.
- The absence of an append-only trigger on `sync_device_delivery_entries` is not automatically a defect. Current service code deliberately deletes issued delta entries when policy/scope changes invalidate a device's cache, and when a cache-replacing snapshot is staged (`invalidate_device_delivery_state` and snapshot reset in `app/services/sync_delivery_ledger.py`). A blanket append-only trigger would break this supported invalidation lifecycle. Treat the delivery ledger as a mutable operational cache/queue with database integrity constraints, not as a permanent business-history table.
- Local `alembic heads` on the current audit worktree reports exactly one head: `b8d2f4a6c910`. This confirms the current branch's migration graph is single-headed, unlike Claude's older snapshot. No migration or merge revision was added during this check.


### Current chain-tip confirmation

The current audit branch itself still has the publication pattern Claude identified: `Replica_Engine/camp_replica/backup.py` (SHA `b2f581520fd564b441cef3522535ae09d9566b18`) publishes with `os.link` at line 176, and `restore.py` (SHA `18eb49bca27dfece5467ddc33732ede2512563f5`) publishes with `os.link` at line 375. Both mask generic publication failures behind `ReplicaBackupError(... ) from None`. The finding is therefore **still present on the current chain tip**.

The separate `feat/backup-publication-hardening` branch improves the backup-side publication with `os.replace`, but is divergent from the current audit branch and contains no restore.py at that point. The later `fix/restore-installed-snapshot-integrity` and `fix/replica-restore-sidecar-cleanup-failure` restore branches still use hard-link publication and suppress the underlying exception. No complete cross-platform backup-and-restore publication correction has been integrated. Keep CLAUDE-015 open and treat backup/restore publication on removable filesystems, plus Windows support under DEC-083, as a dedicated replica-engine release gate. No replica code was changed during this audit pass.


## CLAUDE-018 and Phase 4 follow-up

- Current audit branch migration `f1a7c9d3e620` provides the four CHECK constraints identified by Claude; local `alembic heads` confirms one head, `b8d2f4a6c910`.
- Added direct database rejection tests for all four CLAUDE-018 constraints plus the existing positive delivery-sequence constraint. Full `tests/test_sync_policy.py` passed: **101 passed in 67.14s**.
- The only secret-like literal identified by Claude was a test-only password in `test_sync.py`; replaced it with `secrets.token_urlsafe(32)`. The specific sync membership-isolation test passed and the complete sync-policy module passed afterward.
- The delivery ledger is intentionally purged on scope/policy invalidation and snapshot replacement. Its missing append-only trigger is therefore not a defect; it is not a permanent historical event table.
- CLAUDE-015 remains open on the current chain tip. Backup and restore still use `os.link` and suppress generic publication errors. Off-chain branch improvements do not yet provide a complete, integrated cross-platform restore solution.


## Migration and append-only regression follow-up

- The Alembic head assertion had pinned the former head `d9f4a6c2e810`; the actual current single head is `b8d2f4a6c910`. The test now asserts the invariant `len(get_heads()) == 1`, avoiding another stale revision pin.
- The previous append-only test used `UPDATE ... WHERE false` and `DELETE ... WHERE false`. Because the database protections are row-level UPDATE/DELETE triggers, those statements affect no rows and correctly do not invoke the triggers. Replaced the invalid probe with checks against PostgreSQL's trigger catalog for UPDATE/DELETE and TRUNCATE guards and their exception-raising function definitions.
- Full `tests/test_migration_integrity.py`: **11 passed**.


## Main-versus-audit-branch control-file integration plan

The current `main` branch contains 12 commits not in this audit branch, all affecting only the two project-control files below. Their merge treatment is now verified:

1. **`00_Project_Control/Development_Workflow.md`**
   - Current `main` blob: `d562239d4a2394c4da30dc2039f55201a4122232` (97 lines, 11,774 characters).
   - Audit-branch blob: `7d2c1730e41e9fdd2b47c0fe625daead9724a9c6` (966 lines, 110,005 characters).
   - These are independently added versions from the common merge base. The current `main` copy is the standing authoritative workflow and is explicitly read-only. **Integration must retain the exact `main` version; do not merge or restore the audit branch's older long copy.**

2. **`00_Project_Control/Progress/Progress_Log.md`**
   - Common-base file: 3,104 lines. Current `main`: 3,161 lines. Audit branch: 3,820 lines.
   - The 31 unique nonblank lines added to `main` since the common base are all present in the audit-branch log; the previous note that main-only progress updates were carried forward is confirmed.
   - However, the audit-branch log omits substantial historical content from the common-base/main log, while it contains 1,125 unique nonblank lines not present in `main`, including late-December and 2 January work. It also repeats some dated headings/entries.
   - **Integration must use the full current `main` progress log as the historical base, then reconcile and append the branch-only progress entries chronologically, deduplicating repeated entries. Do not choose either whole file as the replacement for the other.**

These control-file reconciliations are explicit integration tasks, not reasons to alter either file during the current audit. No merge, rebase or control-file overwrite has been performed.


## CLAUDE-013 residual historical-correction policy

- The shared future-time guard prevents a new far-future risk assessment from poisoning a hazard's latest-assessment ordering or overdue-review status.
- It cannot repair a future-dated or otherwise erroneous assessment that was already committed before the guard existed. The risk-assessment stream is append-only and no supersession/correction endpoint exists.
- Added `Q-SAF-004` to the Open Questions Register. It asks which safety event types may be corrected, whether correction must be a linked immutable supersession event, who may initiate/approve it, how current registers should treat the corrected record, and whether hazard lifecycle reopening remains separate.
- No correction API or data-model change was invented. This remains a policy decision before implementation.
