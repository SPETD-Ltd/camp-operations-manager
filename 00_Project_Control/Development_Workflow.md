# Camp Operations Manager — Development Workflow

**This is the authoritative working procedure for ChatGPT-assisted development. Read this document at the start of every new project chat before taking development action.** The Progress Log is the source of truth for completed implementation and validation details; this document records the workflow and the live handover checkpoint.

## User communication — strict silence during development

- **Do not send progress messages, handovers, summaries, acknowledgements, explanations, or announcements.** The user does not want or need them.
- During normal development, send a message only when the user must run a meaningful local test, make a necessary decision, provide genuinely missing information, or resolve a blocker.
- For a test request, the entire user-facing message should be the exact ready-to-paste test command, with only essential context if absolutely required.
- After receiving test output, do not reply with a result summary or say what happens next. Continue the workflow silently and send the next test command only when it is needed.
- Do not send a message merely because a feature, documentation update, commit, push, or draft PR has been completed.
- This rule overrides any general preference to acknowledge, explain, narrate, or summarize progress. Silence is the default.

## Operating mode through December 2026

- Development-first: build the next useful feature and keep forward momentum.
- Do not conduct broad audits, code reviews, or speculative hardening passes before January 2027.
- Do not reopen, retest, or audit a green feature unless a real dependency, regression, integration need, or specific failure justifies it.
- The assistant chooses the next feature and drives the work. Do not ask the user to choose routine next steps.
- Keep user-facing messages short. Avoid narrating implementation. After the user supplies a successful test result, continue the development workflow without a post-test explanation.
- If the user pauses to ask a question, preserve the exact checkpoint and answer the question before resuming development.

## Tool availability constraint through 1 January 2027

- The Desktop Commander allowance is exhausted and remains at **0 until 1 January 2027**.
- Do not attempt to use Desktop Commander, inspect the user's local machine through it, or plan work that depends on it before the allowance resets.
- Continue development using GitHub and the user's locally run commands/results. The user can provide local file contents or test output when needed.
- Reassess Desktop Commander availability on or after 1 January 2027 before relying on it for the January review phase.

## Feature branch and pull-request sequence

1. Work on one focused feature branch at a time, stacked on the immediately preceding feature branch.
2. Implement the feature, meaningful regression tests, relevant data-model/interface documentation, and Progress Log entry.
3. Commit and push the feature branch.
4. Request one meaningful, focused local test milestone from the user. Do not ask for repeated tests after every small change.
5. When the local test is green, record the exact command, result, elapsed time and database safety confirmation in the Progress Log.
6. Create a **draft pull request** targeting the preceding feature branch. Keep it open and unmerged.
7. Continue to the next feature after the green result and draft PR are recorded.
8. Do not merge stacked PRs before the planned January 2027 review and integration window.

## Local test conventions

- Backend: `07_Implementation/Backend`.
- Use the guarded runner: `./scripts/run_tests.sh`; do not run raw pytest without the required test environment.
- Test database: `camp_operations_test`, role `campops_test`, PostgreSQL at `127.0.0.1:5433`.
- For detached test worktrees, copy the source Backend `.env.test` and `.env`, then symlink the source `.venv` into the worktree Backend directory.
- Prefer one ready-to-paste command per user request. Avoid `read -p` prompts and fragile shell constructions.
- Local guarded tests are the primary validation workflow. Do not dispatch, rerun, or depend on GitHub Actions tests. Ordinary GitHub pushes and PR activity may still trigger configured notifications/workflows; do not alter CI just to suppress notifications.

## January 2027 review phase

- After the January reset, arrange independent audits using Grok and Claude.
- Use Desktop Commander when its allowance is available for local inspection and testing.
- ChatGPT then implements agreed, evidence-based fixes and hardening.
- Reconcile the stacked draft PRs, resolve integration conflicts, run appropriate integrated validation, and merge in a controlled sequence only after review.
- Until that phase begins, keep the current development-first workflow.

## Live handover checkpoint — 19 December 2026

**State:** Draft PRs #179–#184 remain open, draft and unmerged. PR #184, `feat/machinery-breakdown-repair-linkage`, is locally validated against #183. Continue with the next focused machinery feature on a new branch stacked on `feat/machinery-breakdown-repair-linkage`.

### Most recently completed feature

- Branch: `feat/machinery-maintenance-completion-findings`
- Base: `feat/machinery-maintenance-execution-summary`
- Migration: `a91d6f4c2e80`.
- Validation: `alembic upgrade heads` successfully applied the migration; `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_completion_findings_are_append_only_and_scoped -q` — **1 passed, 241 deselected in 8.17s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#177 — Add machinery maintenance completion findings](https://github.com/SPETD-Ltd/camp-operations-manager/pull/177), targeting `feat/machinery-maintenance-execution-summary`; open, draft and unmerged.

### Most recently completed feature

- Branch: `feat/machinery-inspection-checklist-completion-rules`
- Base: `feat/machinery-maintenance-completion-verification`
- Implementation: template-backed inspections now require an explicit result for every item in the selected active template version. Missing or unknown codes, label changes, and `not_checked` results are rejected. Failed checklist items require explanatory notes, and existing readiness/outcome validation remains in force.
- Regression test: `test_machinery_inspection_checklist_templates_are_versioned_and_snapshotted`, with companion structured-evidence coverage.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_inspection_checklist_templates_are_versioned_and_snapshotted or machinery_inspection_records_structured_checklist_evidence' -q` — **2 passed, 241 deselected in 12.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. No migration required.
- Draft PR: #179, targeting `feat/machinery-maintenance-completion-verification`; open, draft and unmerged.

### Immediate next steps

1. Continue machinery workflow development with repair return-to-service verification controls, using independent completion verification as the evidence source.
2. Keep the next feature focused, with meaningful API regression coverage; stack its draft PR on `feat/machinery-repair-completion-verification`.



### Most recently completed feature

- Branch: `feat/machinery-defect-assignment-history`
- Base: `feat/machinery-defect-lifecycle-history`
- Implementation: immutable, company-scoped assignment history for initial defect assignments, reassignment and unassignment; paginated read API; employee/user attribution; chronological timestamp enforcement; database-level append-only protection.
- **Validation:** `alembic upgrade heads` completed successfully; `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_assignments_are_attributed_and_append_only -q` — **1 passed, 244 deselected in 5.17s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#182 — Add append-only machinery defect assignment history](https://github.com/SPETD-Ltd/camp-operations-manager/pull/182), targeting `feat/machinery-defect-lifecycle-history`; open, draft and unmerged.

### Most recently completed feature

- Branch: `feat/machinery-breakdown-lifecycle-history`
- Base: `feat/machinery-defect-assignment-history`
- Implementation: append-only company-scoped breakdown lifecycle history capturing initial reports, repair creation and repair-driven resolution/cancellation outcomes, with employee/user attribution, chronology checks and a paginated history endpoint.
- **Validation:** `alembic upgrade heads` applied migration `4c9e7a1d6b30`; `./scripts/run_tests.sh tests/test_api.py -k machinery_breakdown_lifecycle_history_tracks_repair_resolution_and_is_append_only -q` — **1 passed, 245 deselected in 9.30s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#183 — Add append-only machinery breakdown lifecycle history](https://github.com/SPETD-Ltd/camp-operations-manager/pull/183), targeting `feat/machinery-defect-assignment-history`; open, draft and unmerged.

### Most recently completed feature

- Branch: `feat/machinery-breakdown-repair-linkage`
- Base: `feat/machinery-breakdown-lifecycle-history`
- Implementation: company-scoped many-to-many linkage between machinery breakdowns and repair work orders, with legacy singular-link backfill, bidirectional read endpoints, and close-out reconciliation against all active repair attempts.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_links_multiple_breakdowns_and_preserves_each_history -q` — **1 passed, 246 deselected in 8.41s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#184 — Add many-to-many machinery breakdown repair linkage](https://github.com/SPETD-Ltd/camp-operations-manager/pull/184), targeting `feat/machinery-breakdown-lifecycle-history`; open, draft and unmerged.

### Most recently completed feature

- Branch: `feat/machinery-repair-clearance-safety-controls`
- Base: `feat/machinery-breakdown-repair-linkage`
- Implementation: repair completion requires nonblank recorded test results as well as a readiness outcome. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.46s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#185 — Require test evidence before machinery repair completion](https://github.com/SPETD-Ltd/camp-operations-manager/pull/185), targeting `feat/machinery-breakdown-repair-linkage`; open, draft and unmerged.

### Current feature

- Branch: `feat/machinery-repair-execution-summary`
- Base: `feat/machinery-repair-clearance-safety-controls`
- Scope: provide a read-only, company-scoped roll-up of repair labour and posted inventory parts issues, keeping units separate and distinguishing issued quantity from consumption.

### Previous green checkpoints

- [#175 — Add machinery maintenance parts issue linkage](https://github.com/SPETD-Ltd/camp-operations-manager/pull/175), open, draft and unmerged; **14 passed, 227 deselected in 21.66s**.
- [#174 — Add machinery maintenance labour records](https://github.com/SPETD-Ltd/camp-operations-manager/pull/174), open, draft and unmerged; **1 passed, 239 deselected in 6.49s**.
- [#173 — Effective-meter maintenance due-status projection](https://github.com/SPETD-Ltd/camp-operations-manager/pull/173), open, draft and unmerged.
- [#172 — Machinery maintenance plan event generation](https://github.com/SPETD-Ltd/camp-operations-manager/pull/172), open, draft and unmerged.

All stacked PRs remain unmerged until the January 2027 review and integration phase.

## Assistant communication rule — mandatory

- During development, do not send progress updates, status announcements, celebratory summaries, test-result explanations, or messages merely saying that work has advanced. Continue working silently.
- Send a user-visible message only when the user must take an action, provide a decision or missing information, resolve a blocker, or run a meaningful local test.
- When a local test is required, send only the exact command and the minimum context needed to run it. Do not add a separate message before or after the command.
- After the user supplies test output, continue development silently. Do not acknowledge green tests with a summary; update the project records and proceed to the next feature.
- If no user action is required, send no message. A completed internal development step is not, by itself, a reason to interrupt the user.


### Most recently completed feature

- Branch: `feat/machinery-repair-clearance-safety-controls`
- Base: `feat/machinery-breakdown-repair-linkage`
- Implementation: repair completion now requires nonblank recorded test results as well as a readiness outcome. The API rejects completion without test evidence and accepts completion when the evidence is supplied. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.46s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-breakdown-repair-linkage`.



### Most recently completed feature

- Branch: `feat/machinery-repair-execution-summary`
- Base: `feat/machinery-repair-clearance-safety-controls`
- Implementation: read-only repair execution summary grouping labour by employee and posted inventory parts by item/unit; explicitly distinguishes issued quantity from consumption.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_repair_labour_entries_are_attributable_and_assignment_scoped or machinery_repair_parts_issue_attribution_uses_posted_inventory_line' -q` — **2 passed, 246 deselected in 15.43s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#186 — Add machinery repair execution summary](https://github.com/SPETD-Ltd/camp-operations-manager/pull/186), targeting `feat/machinery-repair-clearance-safety-controls`; open, draft and unmerged.

### Current feature

- Branch: `feat/machinery-repair-completion-verification`
- Base: `feat/machinery-repair-execution-summary`
- Scope: record an independent employee's approval or rework-required outcome after repair completion, with attributable, chronological progress evidence.



### Current feature implementation checkpoint

- Branch: `feat/machinery-repair-completion-verification`
- Base: `feat/machinery-repair-execution-summary`
- Implementation: added `POST /companies/{company_id}/machinery/repairs/{repair_id}/completion-verifications`. Only completed repairs can be reviewed; the verifier must be an active company employee different from the employee who recorded completion. Outcomes are `approved` or `rework_required`. Verification is recorded as an attributable readiness-decision progress event, with company scope and chronology checks. No migration required.
- Regression coverage added to `test_machinery_repair_completion_requires_recorded_test_results`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.47s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#187 — Add independent machinery repair completion verification](https://github.com/SPETD-Ltd/camp-operations-manager/pull/187), targeting `feat/machinery-repair-execution-summary`; open, draft and unmerged.

### Next feature

- Branch: `feat/machinery-repair-return-to-service-verification`
- Base: `feat/machinery-repair-completion-verification`
- Scope: require the latest independent completion verification to be approved before a completed repair can be returned to service; reject rework-required or missing/stale verification evidence.
- Implementation: added a return-to-service gate using the latest attributable readiness-decision event; existing readiness and safety-restriction checks remain active.
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending local validation.



### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-return-to-service-verification`
- Base: `feat/machinery-repair-completion-verification`
- Implementation: return-to-service now requires the latest independent completion verification to be approved. A later `rework_required` decision blocks release despite any earlier approval. Return-to-service must be recorded strictly after the approval timestamp; equal timestamps are rejected. Existing readiness and formal safety-restriction checks remain active. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 6.04s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-repair-completion-verification`.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-repair-return-to-service-verification`.
- Prioritise a focused repair close-out control that preserves independent verification and return-to-service evidence.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-rework-cycle`
- Base: `feat/machinery-repair-return-to-service-verification`
- Implementation: a completed repair can return to `in_progress` only after the latest independent verification explicitly requires rework, and only at a timestamp later than that decision. Reopening clears current completion/readiness evidence while preserving prior completion and verification events. Fresh completion and independent approval are required before return to service.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#189 — Add controlled machinery repair rework cycle](https://github.com/SPETD-Ltd/camp-operations-manager/pull/189), targeting `feat/machinery-repair-return-to-service-verification`; open, draft and unmerged.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-defect-closed-record-immutability`; base: `feat/machinery-defect-independent-closeout-review`.
- Closed machinery defects are protected from indirect mutation through linked repair workflows. Repair transitions now reject changes when any linked defect is closed, and the regression verifies HTTP 409 without changing the repair. Existing guards against reassignment, reopening, and adding closed defects to new repairs remain active. No migration required.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` also exercises the closed-linked-defect repair-transition guard.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 9.70s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.

### Next feature

- Continue machinery defect workflow controls on a new feature branch stacked on `feat/machinery-defect-closed-record-immutability`.
- Select the next uncovered machinery workflow control without reopening completed defect lifecycle work.


### Current feature — 20 December 2026

- Branch: `feat/machinery-closed-defect-repair-execution-lock`; base: `feat/machinery-defect-closed-record-immutability`.
- Scope: extend closed-defect protection beyond repair status transitions. A linked repair cannot receive new labour entries or approvals, mechanic assignments or assignment closures, completion verification, handover acknowledgements, parts issue/disposition records, or fuel-issue links while any linked defect is closed. The shared guard locks and checks linked defect state before mutation. Existing repair reads remain available. No migration required.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify that mechanic assignment and labour recording are rejected with HTTP 409 while a linked defect is closed, alongside the existing repair-transition rejection.
- Local validation: `tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 11.79s**.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-closed-defect-repair-execution-lock`, selecting an uncovered control without revisiting completed defect lifecycle protections.


### Current feature — 20 December 2026

- Branch: `feat/machinery-repair-handover-chronology`; base: `feat/machinery-closed-defect-repair-execution-lock`.
- Scope: require machinery repair handover acknowledgement to occur strictly after return-to-service and strictly after the latest recorded repair progress event. This prevents equal-time or backdated custody acceptance. Duplicate acknowledgement and independent recipient checks remain active. No migration required.
- Regression coverage extends the repair completion workflow test with an acknowledgement exactly at the return-to-service timestamp, which must be rejected.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 18.23s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#220 — Enforce repair handover acknowledgement chronology](https://github.com/SPETD-Ltd/camp-operations-manager/pull/220), targeting `feat/machinery-closed-defect-repair-execution-lock`; open, draft and unmerged.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-repair-handover-chronology`, selecting an uncovered control.


### Current feature — 20 December 2026

- Branch: `feat/machinery-repair-independent-handover-recipient`; base: `feat/machinery-repair-handover-chronology`.
- Scope: require repair handover acknowledgement to come from an employee outside the repair execution team. The check excludes employees recorded on repair mechanic assignments, labour entries, and the completion event, in addition to the existing requirement that the recipient differ from the employee who returned the machine to service. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to reject acknowledgement by a repair crew member while preserving successful acknowledgement by the separate receiving employee.
- Local validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_project_and_operator_assignments_require_valid_links -q` — **1 passed, 250 deselected in 11.91s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#223 — Add current and historical machinery location lookup](https://github.com/SPETD-Ltd/camp-operations-manager/pull/223), targeting `feat/machinery-breakdown-handover-resolution`; open, draft, unmerged.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-repair-independent-handover-recipient`, selecting an uncovered control.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-independent-handover-recipient`; base: `feat/machinery-repair-handover-chronology`.
- Repair handover acknowledgement rejects employees recorded on mechanic assignments, labour entries, or the repair completion event. The existing restriction against the employee who returned the machine to service remains. This separates repair execution from custody acceptance. No migration required.
- Regression: `test_machinery_repair_completion_requires_recorded_test_results` verifies repair-crew recipient rejection and successful acknowledgement by a separate receiving employee.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 10.79s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-repair-handover-chronology`.

### Next feature

- Continue machinery workshop workflow development on a new feature branch stacked on `feat/machinery-repair-independent-handover-recipient`, selecting the next uncovered control.

### Current feature — 20 December 2026

- Branch: `feat/machinery-breakdown-handover-resolution`; base: `feat/machinery-repair-independent-handover-recipient`.
- Scope: align breakdown close-out with defect close-out. Returning a repair to service leaves linked breakdowns in `repair_created` until every linked repair is terminal and every returned repair has an independent handover acknowledgement. The final acknowledgement resolves the breakdown and records the receiving employee in append-only lifecycle history. Cancellation returns a breakdown to `assessed`; multi-repair reconciliation remains in force. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to verify that a breakdown remains unresolved after return-to-service and resolves only at the independent handover timestamp.
- Local validation: pending.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-breakdown-handover-resolution`; base: `feat/machinery-repair-independent-handover-recipient`.
- Linked breakdowns remain in `repair_created` after return-to-service and resolve only when every linked repair is terminal and every returned repair has an independent handover acknowledgement. Resolution is timestamped at the final acknowledgement and attributed to the receiving employee in append-only breakdown lifecycle history. Cancellation returns the breakdown to `assessed`; multi-repair reconciliation remains active. No migration required.
- Regression: `test_machinery_repair_completion_requires_recorded_test_results` verifies unresolved state before handover, resolution at acknowledgement, and lifecycle event order/attribution.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 11.92s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#222 — Resolve machinery breakdowns after independent handover](https://github.com/SPETD-Ltd/camp-operations-manager/pull/222), targeting `feat/machinery-repair-independent-handover-recipient`; open, draft and unmerged.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-breakdown-handover-resolution`, selecting an uncovered breakdown/repair control.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-breakdown-handover-resolution`
- Base: `feat/machinery-repair-independent-handover-recipient`
- Implementation: linked breakdowns remain in `repair_created` after repair return-to-service. The final independent handover acknowledgement resolves the breakdown only when all linked repairs are terminal and every returned repair has an acknowledgement. The resolution timestamp and append-only lifecycle event use the receiving employee's acknowledgement. Cancellation returns the breakdown to `assessed`; multi-repair reconciliation remains active. No migration required.
- Regression: `test_machinery_repair_completion_requires_recorded_test_results` verifies unresolved state before handover, resolution at the acknowledgement timestamp, and lifecycle history attribution/chronology.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 250 deselected in 11.92s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#222 — Resolve machinery breakdowns after independent handover](https://github.com/SPETD-Ltd/camp-operations-manager/pull/222), targeting `feat/machinery-repair-independent-handover-recipient`; open, draft and unmerged.

### Next feature

- Continue machinery workshop workflow development on a new branch stacked on `feat/machinery-breakdown-handover-resolution`, selecting an uncovered operational control.


### Current feature — 20 December 2026

- Branch: `feat/machinery-location-as-of-lookup`; base: `feat/machinery-breakdown-handover-resolution`.
- Scope: expose the current recorded machinery location and effective-dated historical location lookup from the existing append-only movement stream. A timezone-aware `at` query returns the latest location event effective at or before that instant; before the first event the API returns `null`. No migration required.
- Regression coverage extends the machinery project/operator/location assignment test with current, historical, pre-arrival and timezone-validation cases.
- Local validation: pending.

### Next feature

- Continue machinery operations development on a new branch stacked on `feat/machinery-location-as-of-lookup`, choosing the next uncovered operational workflow.


### Current feature — 20 December 2026

- Branch: `feat/machinery-operational-status-history-lookup`; base: `feat/machinery-location-as-of-lookup`.
- Scope: company-scoped current/as-of operational status lookup and paginated append-only status history. Timezone-aware as-of lookup returns the latest effective event or `null` before the first event.
- Regression coverage: current status, historical status, pre-history null, timezone validation, newest-first history and pagination.
- Local validation: pending.

### Next feature

- Continue machinery operations development on a new branch stacked on `feat/machinery-operational-status-history-lookup`.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-operational-status-history-lookup`; base: `feat/machinery-location-as-of-lookup`.
- Company-scoped current/as-of operational status lookup and paginated newest-first append-only status history. Timezone-aware as-of lookup returns the latest effective event or `null` before the first event. Requires `machinery.read`; no migration required.
- Regression: `test_machinery_operational_status_history_and_as_of_lookup`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_operational_status_history_and_as_of_lookup -q` — **1 passed, 251 deselected in 5.88s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#224 — Add machinery operational status history lookup](https://github.com/SPETD-Ltd/camp-operations-manager/pull/224), targeting `feat/machinery-location-as-of-lookup`; open, draft and unmerged.

### Next feature

- Continue machinery operations development on a new branch stacked on `feat/machinery-operational-status-history-lookup`. Select a focused, evidence-backed operational control without inventing the unresolved daily readiness reporting procedure or notification recipients.


### Current feature — 20 December 2026

- Branch: `feat/machinery-meter-entry-uses-effective-corrections`; base: `feat/machinery-operational-status-history-lookup`.
- Scope: ensure new meter observations are validated against the effective chronological series, applying append-only corrections and excluding voided observations rather than comparing immutable original values.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values`.
- Local validation: pending.


### Most recently completed feature — 21 December 2026

- Branch: `feat/machinery-meter-entry-uses-effective-corrections`; base: `feat/machinery-operational-status-history-lookup`.
- New meter readings are validated against the effective chronological series. Corrected observations use their correction values; voided observations are excluded from monotonicity comparisons. Original observations remain immutable and duplicate timestamps remain prohibited. No migration required.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k new_meter_reading_validates_against_corrected_effective_values -q` — **1 passed, 252 deselected in 9.55s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-operational-status-history-lookup`.

### Next feature

- Continue machinery operations development on a new branch stacked on `feat/machinery-meter-entry-uses-effective-corrections`. Select a focused, evidence-backed meter-reading control without reopening completed correction validation or inventing unresolved readiness procedures.


### Current feature — 21 December 2026

- Branch: `feat/machinery-meter-telematics-source-gate`; base: `feat/machinery-meter-entry-uses-effective-corrections`.
- Scope: prevent the manual meter-reading endpoint from accepting `source=telematics` until a dedicated ingestion process supplies verifiable provenance. Manual, service-report and import sources remain accepted. The data-model document records this source boundary.
- Regression: extends `test_new_meter_reading_validates_against_corrected_effective_values` with a rejection case for telematics-labelled manual submissions.
- Local validation: pending.

### Next feature

- Continue machinery meter controls on a new branch stacked on `feat/machinery-meter-telematics-source-gate`, selecting the next focused control supported by the existing meter data contract.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-meter-telematics-source-gate`; base: `feat/machinery-meter-entry-uses-effective-corrections`.
- Manual meter-reading creation rejects `source=telematics` with HTTP 409 pending a dedicated ingestion process with verifiable provenance. Manual, service-report and import sources remain accepted.
- Regression: `test_new_meter_reading_validates_against_corrected_effective_values`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k new_meter_reading_validates_against_corrected_effective_values -q` — **1 passed, 252 deselected in 12.65s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation; target `feat/machinery-meter-entry-uses-effective-corrections`.


### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-safety-restriction-gate`; base: `feat/machinery-meter-telematics-source-gate`.
- Operator assignment creation rejects active/review-pending employee task restrictions or activity suspensions targeted at the employee, and machinery-prohibited restrictions targeted at the asset. Scope codes are matched to the machinery type and restriction dates must overlap the proposed assignment period.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with an employee-targeted safety restriction case.
- Local validation pending; no schema change or migration intended.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-operator-safety-restriction-gate`; base: `feat/machinery-meter-telematics-source-gate`.
- Operator assignment creation rejects active or review-pending safety restrictions applying to the employee or machinery, including matching machinery-type scope and overlapping restriction dates. Employee task restrictions/activity suspensions and machinery-prohibited restrictions are enforced with HTTP 409.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 9.15s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation; target `feat/machinery-meter-telematics-source-gate`.

### Next feature

- Continue machinery operator controls on a new branch stacked on `feat/machinery-operator-safety-restriction-gate`, selecting the next focused control supported by existing authorisation and safety records.


### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-independent-supervisor-gate`; base: `feat/machinery-operator-safety-restriction-gate`.
- Scope: prevent a supervised or trainee machinery operator assignment from naming the assigned operator as their own supervisor. Existing active-employee and current machinery-type supervisor authorisation checks remain in force.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation`.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 9.02s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation; target `feat/machinery-operator-safety-restriction-gate`.

### Next feature

- Continue machinery operator controls on a new branch stacked on `feat/machinery-operator-independent-supervisor-gate`, selecting the next focused control supported by existing assignment and authorisation records.


### Validated feature — 21 December 2026

- Branch: `feat/machinery-supervisor-safety-restriction-gate`; base: `feat/machinery-operator-independent-supervisor-gate`.
- For supervised and trainee machinery assignments, the nominated supervisor is checked against the same applicable employee-targeted safety restrictions as the operator. A restriction affecting the employee, machinery type and assignment period blocks the assignment with HTTP 409. Machinery-targeted restrictions continue to block assignments to the affected asset.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with a restricted-supervisor case and a valid supervisor authorisation.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 9.15s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- No migration required.
- Draft PR: pending creation; target `feat/machinery-operator-independent-supervisor-gate`.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-assignment-roster-filters`; base: `feat/machinery-operator-assignment-history-filter`.
- Scope: extend company-wide operator assignment history filters with company-validated machinery asset and constrained assignment type filters, combinable with existing operator and effective-time filters.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with asset/type filters, invalid assignment type and unknown asset checks.
- Implementation and documentation committed; local validation pending. No migration required.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-assignment-history-filter`; base: `feat/machinery-operator-assignment-as-of-lookup`.
- Scope: expose company-wide operator assignment history with employee and effective-time filters, including point-in-time lookup and half-open date-range overlap. The default view returns current assignments; `include_history=true` preserves full matching history.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with employee, point-in-time, date-range, empty-range, and timestamp/range validation.
- Implementation and documentation committed; local validation pending. No migration required.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-assignment-as-of-lookup`; base: `feat/machinery-supervisor-safety-restriction-gate`.
- Scope: extend the asset-level operator-assignment read endpoint with an optional timezone-aware `as_of` timestamp. The default remains the current assignment view; historical point-in-time queries filter assignments by their recorded start/end interval. `include_history=true` continues to return all records and takes precedence over the point-in-time filter.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with active-at-time, before-start, after-end and naive-timestamp cases.
- Implementation and regression are committed on the feature branch; local validation pending. No migration required.

### Next feature

- Continue machinery operator read/reporting controls on a new branch stacked on `feat/machinery-operator-assignment-as-of-lookup`, selecting a focused extension supported by existing assignment records and avoiding assumptions about actual attendance or supervisory authorisation levels.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-type-roster-filter`; base: `feat/machinery-operator-supervisor-roster-filter`.
- Scope: add a company-validated machinery type filter to the company-wide operator assignment roster, resolving assignments through their linked assets and composing with existing roster filters.
- Regression: `test_machinery_operator_assignment_requires_current_equipment_authorisation` covers matching/non-matching/unknown types and combined type/assignment-type filtering.
- Implementation and documentation committed; local guarded validation pending. No migration required.

### Next feature

- Continue machinery operator read/reporting controls using existing assignment, employee and authorisation records. Do not infer actual attendance, physical supervision or an authorisation-level hierarchy.


### Development checkpoint — 21 December 2026

- `feat/machinery-operator-type-roster-filter` passed its focused local guarded regression: **1 passed, 252 deselected in 9.88s**; database safety check confirmed `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR #234 is open against `feat/machinery-operator-supervisor-roster-filter`. Continue sequentially on a new feature branch stacked on `feat/machinery-operator-type-roster-filter`. Keep operator read/reporting controls grounded in recorded assignment and authorisation data; do not infer actual attendance, physical supervision or an authorisation-level hierarchy.


## Live handover checkpoint — 21 December 2026

- **Latest validated feature:** `feat/machinery-operator-active-roster-filter`, based on `feat/machinery-operator-type-roster-filter`.
- The company-wide machinery operator assignment roster now supports an optional current employee activity-status filter. It is company-scoped and composes with existing filters. It reflects the employee's current `is_active` value, including when viewing assignment history; it does not rewrite or infer historical employment status. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 12.48s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#235 — Add current operator activity filter to machinery roster](https://github.com/SPETD-Ltd/camp-operations-manager/pull/235), targeting `feat/machinery-operator-type-roster-filter`; open, draft and unmerged.
- Continue with the next focused, evidence-backed machinery operator roster/read feature on a new branch stacked on `feat/machinery-operator-active-roster-filter`. Do not infer attendance, physical presence, authorisation hierarchy, or actual supervision from assignment records.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-supervisor-activity-filter`; base: `feat/machinery-operator-active-roster-filter`.
- Scope: add an optional current active/inactive employee-status filter for the nominated supervisor on the company-wide operator assignment roster. The filter composes with existing roster and history filters and does not imply historical employment status, physical presence or actual supervision.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation`. No migration required. Focused local guarded validation: **GREEN**, 1 passed, 252 deselected in 18.72s. Database safety check passed (`camp_operations_test`, `campops_test`, `127.0.0.1:5433`).


## Live handover checkpoint — 21 December 2026

- **Latest validated feature:** `feat/machinery-operator-supervisor-activity-filter`, based on `feat/machinery-operator-active-roster-filter`.
- The company-wide machinery operator assignment roster now supports optional `supervisor_is_active` filtering using the nominated supervisor employee's current `is_active` value, company-scoped and composable with existing filters. For historical assignment results, this remains a current employee-status filter; it does not imply historical employment status, physical presence or actual supervision. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 10.72s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-operator-active-roster-filter`.
- Continue sequentially with a focused roster/read feature grounded in existing employee and assignment records. Do not infer attendance, physical presence, authorisation hierarchy or actual supervision.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-roster-filters`; base: `feat/machinery-operator-supervisor-activity-filter`.
- Scope: add exact recorded authorisation filters to the company-wide machinery operator assignment roster: `authorisation_id` for the operator and `supervisor_authorisation_id` for the nominated supervisor. Both identifiers are validated against authorisation records in the requested company; unknown or foreign identifiers return HTTP 404.
- The filters expose persisted assignment provenance only. They do not recalculate current or historical grant validity and do not imply attendance or actual supervision.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` with positive operator/supervisor authorisation matches and unknown identifier rejection. No migration required. Focused local guarded validation pending.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-status-roster-filters`; base: `feat/machinery-operator-authorisation-roster-filters`.
- Scope: add company-wide roster filters for the current stored status of the operator's linked authorisation and the nominated supervisor's linked authorisation. Supported values: `active`, `suspended`, `withdrawn`.
- These filters reflect present grant status even for historical assignment retrieval; they do not reconstruct past status, treat expiry as a status, or independently recalculate historical assignment validity.
- Regression covers active operator/supervisor grant matches, no suspended operator grant match, and rejection of unsupported status. No migration required. Focused local guarded validation pending.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-asset-lifecycle-filter`; base: `feat/machinery-operator-authorisation-status-roster-filters`.
- Scope: add the company-wide machinery operator assignment roster filter `asset_lifecycle_status`, restricted to the existing asset lifecycle values `active`, `retired`, `disposed`, `sold` and `lost`. It reads the linked asset's current stored lifecycle classification, including for historical assignments, and does not represent operational readiness, availability, repair state or safety status.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation`; API, data-model, interface and Progress Log documentation updated. No migration required. Focused local guarded validation pending.

### Next feature

- Continue machinery operator roster/read controls on a new branch stacked on `feat/machinery-operator-asset-lifecycle-filter`. Choose the next focused extension only where it is supported by existing recorded data, preserving the distinction between asset lifecycle, operational status and readiness.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-expiry-roster-filters`; base: `feat/machinery-operator-asset-lifecycle-filter`.
- Scope: add company-wide roster date filters for the exact recorded operator and supervisor authorisation expiry dates. Filters match non-null current expiry dates on or before an ISO date threshold; no historical expiry reconstruction or grant-status reinterpretation.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both role-specific filters, a before-expiry threshold and invalid date input. Documentation updated. No migration required. Focused local guarded validation pending.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-definition-roster-filters`; base: `feat/machinery-operator-authorisation-expiry-roster-filters`.
- Scope: add company-wide roster filters for the authorisation definition linked through the exact operator or nominated supervisor grant recorded on each assignment. Definition IDs are company-validated; the filters expose grant provenance only and do not infer hierarchy, current validity, attendance or actual supervision.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both role-specific filters, non-matching definitions and unknown/foreign identifiers. No migration required. Focused local guarded validation pending.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-level-roster-filters`; base: `feat/machinery-operator-authorisation-definition-roster-filters`.
- Scope: add exact-match company-wide roster filters for the authorisation level stored on the operator grant and nominated supervisor grant. Do not infer a hierarchy, ranking or equivalence between levels.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both role-specific filters, a non-match and empty-value validation. No migration required. Focused local guarded validation pending.


## Live handover checkpoint — 21 December 2026

- **Latest validated feature:** `feat/machinery-operator-authorisation-level-roster-filters`, based on `feat/machinery-operator-authorisation-definition-roster-filters`.
- The company-wide machinery operator assignment roster supports exact-match `operator_authorisation_level` and `supervisor_authorisation_level` filters against the respective linked grant's stored level. No hierarchy, ranking or equivalence is inferred. No migration required.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 10.40s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Continue sequentially with a focused machinery operator roster/read feature on a new branch stacked on `feat/machinery-operator-authorisation-level-roster-filters`. Keep all behaviour grounded in existing records; do not infer attendance, physical supervision or authorisation hierarchy.


## Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-expiry-presence-filters`; base: `feat/machinery-operator-authorisation-level-roster-filters`.
- Scope: add separate boolean filters `operator_authorisation_has_expiry` and `supervisor_authorisation_has_expiry` to the company-wide machinery operator assignment roster. True matches a non-null current expiry date on the exact linked grant; false matches only a linked grant with a null expiry date. An assignment without a linked grant for that role is not treated as a grant without expiry.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both role-specific true/false cases. API, data-model and interface documentation updated. No migration required. Focused local guarded validation pending.


### Most recently completed feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-expiry-presence-filters`; base: `feat/machinery-operator-authorisation-level-roster-filters`.
- Added role-specific boolean filters for whether the exact linked operator or supervisor authorisation grant has a current expiry date.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_api.py -k machinery_operator_assignment_requires_current_equipment_authorisation -q` — **1 passed, 252 deselected in 11.83s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`. No migration required.
- Draft PR: [#243 — Add authorisation expiry-presence filters to machinery operator roster](https://github.com/SPETD-Ltd/camp-operations-manager/pull/243), targeting `feat/machinery-operator-authorisation-level-roster-filters`; open, draft and unmerged.

### Current feature — 21 December 2026

- Branch: `feat/machinery-operator-authorisation-effective-date-filters`; base: `feat/machinery-operator-authorisation-expiry-presence-filters`.
- Scope: add inclusive `effective_start_date` bounds for the exact operator and nominated-supervisor authorisation grants on the company-wide machinery operator roster. These filters expose current stored grant dates, including for historical assignment results; they do not reconstruct historical grant metadata or independently determine validity.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for both roles, inclusive lower/upper bounds and invalid date input. No migration required. Local guarded validation pending.


## Current feature — 23 December 2026

- Branch: `feat/machinery-operator-assignment-audit-filters`; base: `feat/machinery-operator-assessment-overdue-review-filters`.
- Scope: add company-wide machinery operator assignment roster filters for the recorded creator user and inclusive UTC creation-date bounds. Creator membership is validated within the requested company. These fields expose assignment record provenance only and do not alter operational start/end periods or establish who physically performed work.
- Regression extends `test_machinery_operator_assignment_requires_current_equipment_authorisation` for creator matching, inclusive creation-date matching, unknown/foreign creator rejection and invalid date ranges. No migration required. Focused local guarded validation pending.


## Live handover checkpoint — 26 December 2026

- Latest validated feature: `feat/safety-incident-emergency-action-log`, draft PR #333, based on `feat/safety-emergency-response-procedure-register`; focused local guarded test passed **1 passed, 38 deselected in 5.83s** with database safety confirmation (`camp_operations_test`, `campops_test`, `127.0.0.1:5433`).
- Current feature: `feat/safety-incident-emergency-response-action-log`, based on `feat/safety-incident-emergency-action-log`. Implement a company-scoped append-only incident timeline for factual emergency actions actually taken, including action category/time, people-accountability summary, responsible management contact where recorded, actual evacuation/assistance arrangements, evidence and follow-up. Preserve chronology, permissions and audit logging. Do not infer external provider acceptance, helicopter capability, landing-zone suitability, route safety, or unverified arrangements; distinguish company emergency actions from personal travel and avoid clinical details.
- Current focused regression: `tests/test_safety_incidents.py -k safety_incident_emergency_actions_are_timezone_safe_and_append_only`. Apply migrations before the guarded test. Keep normal silent workflow; ask the user only to run the meaningful local test when implementation is ready.


### Most recently completed feature — 26 December 2026

- Branch: `feat/safety-incident-emergency-response-action-log`; base: `feat/safety-incident-emergency-action-log`.
- Added append-only, company-scoped factual emergency action events to the incident timeline, including action category/time, people-accountability state, responsible management contact, actual assistance/evacuation/transport details, evidence and follow-up. Chronology, permissions and audit logging enforced; no external capability or unverified arrangement is inferred.
- Migration `e7f2a9c4d610` applied successfully.
- **Validation:** `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_emergency_actions_are_timezone_safe_and_append_only -q` — **1 passed, 38 deselected in 6.61s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Green checkpoint accepted; no retest required.


## Live handover checkpoint — 26 December 2026

- Latest validated feature: `feat/safety-incident-evacuation-activation-records`, draft PR #335, based on `feat/safety-incident-emergency-response-action-log`.
- Migration `f8a3c6d1e920` applied; all five Alembic heads upgraded and current.
- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_incident_evacuation_activation_records_preserve_classification_and_evidence -q` — **1 passed, 39 deselected in 7.76s**. Safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`.
- PR #335 remains open, draft and unmerged. Green checkpoint accepted; do not retest.
- Next: continue DM-008 emergency/evacuation lifecycle coverage from the existing data model and project-control roadmap. Preserve explicit evidence and verification boundaries; do not infer provider, aircraft, landing-zone, route or service availability.


### Current feature — 26 December 2026

- Branch: `feat/safety-emergency-arrangement-current-status`; base: `feat/safety-incident-evacuation-activation-records`.
- Scope: expose a read-only company-scoped verification-currency view for emergency evacuation arrangements. Date-aware states distinguish unverified, retired, review-required, expired and review-due records from records whose verification has not passed the dates actually recorded. Missing validity/review dates remain explicit; they are not interpreted as unlimited coverage.
- The response includes its evaluation date and `availability_confirmed: false`. This is not a live provider availability, dispatch acceptance, capacity or transport suitability check. No migration required.
- Focused regression: `tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_status_exposes_expiry_and_review_currency`. Await the guarded local result before documenting green and opening the draft PR.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-arrangement-current-status`; intended base: `feat/safety-incident-evacuation-activation-records` (draft PR #335).
- Read-only, company-scoped evacuation-arrangement verification-currency endpoint completed; no migration required.
- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_status_exposes_expiry_and_review_currency -q` — **1 passed, 40 deselected in 6.86s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`.
- Do not retest. Record is ready for its stacked draft PR; then continue DM-008 emergency/evacuation lifecycle coverage while preserving explicit verification and availability boundaries.



## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-procedure-lifecycle-history`, draft PR #342, based on `feat/safety-emergency-procedure-approval-history`. Focused guarded test passed **1 passed, 45 deselected in 7.83s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required.
- Current feature: `feat/safety-emergency-procedure-approved-content-immutability`, based on `feat/safety-emergency-procedure-lifecycle-history`. A database-level guard protects approved, review-required and retired procedure versions from changes to company ownership, type, name, version, scope/location and content. Drafts remain editable before approval; approval/reapproval metadata remains controlled and updateable. Migration `d8a7c3e1f920` is based on `9a3e7c1d5b20`.
- Focused local validation pending: `tests/test_safety_incidents.py -k safety_emergency_response_procedure_approved_content_is_immutable`. Apply all migrations before running the guarded test.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-procedure-approved-content-immutability`, draft PR #343, based on `feat/safety-emergency-procedure-lifecycle-history`.
- Migration `d8a7c3e1f920` applied successfully. Database trigger protects approved, review-required and retired procedure versions from changes to company ownership, procedure type, name, version, scope/location and content; drafts remain editable before approval and approval/reapproval metadata remains controlled.
- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_response_procedure_approved_content_is_immutable -q` — **1 passed, 46 deselected in 7.64s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`.
- PR #343 remains open, draft and unmerged. Green checkpoint accepted; do not retest.
- Next feature: add explicit, evidence-backed supersession lineage between emergency response procedure versions. Preserve the immutable prior version and its approval history; require a new version in the same company and procedure series; do not automatically approve the replacement or imply it is operational until separately approved and effective.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-procedure-version-supersession`, draft PR #344, based on `feat/safety-emergency-procedure-approved-content-immutability`. Migration `9f6c2a8d1e40` applied; focused guarded test **1 passed, 47 deselected in 7.69s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. PR remains draft and unmerged; do not retest.
- Current feature: `feat/safety-emergency-landing-zone-verification-currency`, based on `feat/safety-emergency-procedure-version-supersession`.
- Scope: expose a read-only, company-scoped verification-currency view for potential emergency landing zones. Distinguish unverified, retired, review-required, review-due, review-date-unspecified and verified-within-recorded-review-date states. Report coordinate presence and recorded operator suitability confirmation separately; always report live availability as unconfirmed. No migration required.
- Focused guarded local validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_status_exposes_review_currency_without_claiming_availability -q`.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-landing-zone-verification-currency`, based on `feat/safety-emergency-procedure-version-supersession`. Read-only, company-scoped landing-zone status reports verification currency, coordinate presence and operator suitability confirmation separately; live availability is always unconfirmed.
- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_status_exposes_review_currency_without_claiming_availability -q` — **1 passed, 48 deselected in 9.08s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Green checkpoint accepted; do not retest.
- Draft PR to be opened against `feat/safety-emergency-procedure-version-supersession`; keep it open and unmerged.
- Next: continue DM-008 landing-zone verification lifecycle coverage. Preserve prior verification evidence and actor attribution when verification is renewed or superseded; maintain explicit separation between recorded operator suitability confirmation and present operational availability. Do not infer safe landing, access, weather suitability or dispatch readiness from coordinates or historical verification.


## Current feature handover — 27 December 2026

- Branch: `feat/safety-emergency-landing-zone-verification-history`; base: `feat/safety-emergency-landing-zone-verification-currency`.
- Implementation adds append-only, company-scoped snapshots for every successful landing-zone verification and a chronological read-only history endpoint. Each snapshot retains verification timestamp, evidence, operator representative/reference, review due date and authenticated recording member. Current state updates and history append occur in the same transaction.
- Migration: `a6d9c2e4f180`; its Alembic parents are `9f6c2a8d1e40` and `7c4e1a9d2b60` so the procedure and landing-zone tables both exist before upgrade.
- Focused validation: first run `set -a && source .env.test && set +a && APP_ENV=development alembic upgrade heads`; then run `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_verification_history_preserves_each_check_and_is_append_only -q`.
- Keep historical evidence immutable. Do not infer current landing suitability, access, weather suitability, aircraft availability or dispatch readiness from recorded verification history. No CI or merge.


### Most recently completed feature — 27 December 2026

- Branch: `feat/safety-emergency-landing-zone-verification-history`
- Base: `feat/safety-emergency-landing-zone-verification-currency`
- Migration: `a6d9c2e4f180` (both parents applied successfully).
- Validation: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_verification_history_preserves_each_check_and_is_append_only -q` — **1 passed, 49 deselected in 7.81s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#346 — Preserve emergency landing-zone verification history](https://github.com/SPETD-Ltd/camp-operations-manager/pull/346), targeting `feat/safety-emergency-landing-zone-verification-currency`; open, draft and unmerged.

### Current feature

- Next branch: `feat/safety-emergency-landing-zone-review-events`
- Base: `feat/safety-emergency-landing-zone-verification-history`
- Scope: evidence-backed management actions to mark a landing zone review-required or retire it, preserving immutable verification history and explicitly avoiding any implication that a verified record is currently available or operationally suitable.

 
### Current feature implementation checkpoint

- Branch: `feat/safety-emergency-landing-zone-review-events`
- Base: `feat/safety-emergency-landing-zone-verification-history`
- Implementation: an authenticated, company-scoped action marks a currently verified landing zone as `review_required`, requiring timezone-aware timestamp, reason, evidence and durable reference. The transition is audited, preserves prior verification details and immutable history, and cannot be repeated or applied to unverified/retired records.
- Regression: `test_safety_emergency_landing_zone_can_be_marked_review_required_with_audited_evidence`.
- No migration required. Focused guarded local validation pending.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-landing-zone-review-events`, draft PR #347, based on `feat/safety-emergency-landing-zone-verification-history`.
- Focused guarded test passed: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_can_be_marked_review_required_with_audited_evidence -q` — **1 passed, 50 deselected in 9.27s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required.
- Current feature: `feat/safety-emergency-landing-zone-retirement`, based on `feat/safety-emergency-landing-zone-review-events`. Add an evidence-backed retirement action for verified or review-required landing zones, preserving verification history and never implying a replacement or live availability.


### Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-landing-zone-retirement`, draft PR #348, based on `feat/safety-emergency-landing-zone-review-events`.
- Focused guarded test passed: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_retirement_requires_evidence_and_preserves_history -q` — **1 passed, 51 deselected in 8.45s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required.
- Landing-zone verification history, review-required and retirement actions are now covered. Do not retest green work. Next: add a read-only, company-scoped landing-zone lifecycle history combining immutable verification snapshots with audited review-required and retirement transitions, in chronological order. Preserve event provenance and avoid implying live suitability or availability.


### Current feature — 27 December 2026

- Branch: `feat/safety-emergency-landing-zone-lifecycle-history`; base: `feat/safety-emergency-landing-zone-retirement`.
- Scope: read-only, company-scoped chronological lifecycle history combining immutable verification snapshots and audited creation, review-required and retirement actions. Each event retains its recorded timestamp, actor and event-specific evidence. This is historical recordkeeping only, not a live landing-suitability or availability assessment.
- Focused guarded local validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_landing_zone_lifecycle_history_combines_verification_and_audit_events -q`. No migration required.


## Current development checkpoint — 27 December 2026

The active safety/emergency development sequence is on `feat/safety-emergency-landing-zone-lifecycle-history`, stacked on `feat/safety-emergency-landing-zone-retirement`. Draft PR #349 remains open and unmerged.

The lifecycle-history feature passed its focused guarded local test: **1 passed, 52 deselected in 11.57s**. The test database safety check confirmed `camp_operations_test`, `campops_test` and `127.0.0.1:5433`. Its result is recorded in the Progress Log and PR #349.

**Immediate next feature:** add a terminal-state guard preventing retired emergency landing zones from being reverified. A record in `review_required` remains eligible for evidence-backed reverification. Continue development directly on GitHub, use one feature branch stacked on the lifecycle-history branch, and request only the focused guarded local test when implementation is ready. Do not run CI, merge PRs, create local worktrees, or revisit green work.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-landing-zone-database-terminal-guard`, based on `feat/safety-emergency-landing-zone-retirement-terminal-guard`; draft PR #351 remains open, draft and unmerged.
- Migration `b7e4c9a2d610` applied successfully. The database rejects direct or alternate updates that reactivate a retired emergency landing-zone record. Focused guarded test passed **1 passed, 53 deselected in 7.93s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`.
- Immediate next feature in progress: enforce full database-level immutability of retired landing-zone parent records, preventing later edits to their operational details while preserving verification snapshots and retirement evidence. Branch: `feat/safety-emergency-landing-zone-retired-record-immutability`, stacked on the validated database terminal guard.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-emergency-landing-zone-retired-record-immutability`, draft PR #352, based on `feat/safety-emergency-landing-zone-database-terminal-guard`. Migration `c9a4e2d7b610` applied successfully. PostgreSQL rejects every UPDATE to a retired emergency landing-zone parent record. Focused guarded test passed **1 passed, 53 deselected in 7.82s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. PR #352 remains open, draft and unmerged; do not retest.
- Current feature: `feat/safety-emergency-landing-zone-retired-record-deletion-guard`, stacked on `feat/safety-emergency-landing-zone-retired-record-immutability`. Add a database-level BEFORE DELETE guard rejecting deletion of retired emergency landing-zone records, including direct SQL and alternate write paths. Keep historical verification snapshots, audit evidence and lifecycle records intact. Add focused regression coverage and update the safety data model and interface design. Request only the focused guarded local migration upgrade and test when implementation is ready.
- Continue the established workflow: no CI, no merges, no local worktrees, and no reopening green work.


## Current feature checkpoint — 27 December 2026

- Branch: `feat/safety-emergency-landing-zone-retired-record-deletion-guard`; base: `feat/safety-emergency-landing-zone-retired-record-immutability`.
- Scope: database-enforced prevention of DELETE against retired emergency landing-zone records. Migration `d4e8a2c6f190` adds a BEFORE DELETE trigger; focused regression attempts direct SQL deletion and confirms the retired parent and its evidence remain present. Data model and interface design updated. Focused guarded local migration upgrade and regression test pending.
- Draft PR to remain open and unmerged. Continue with one focused guarded local test when ready; no CI, no merges, no local worktrees.


## Current repository checkpoint — 27 December 2026

- Latest green feature: `feat/safety-emergency-landing-zone-retired-record-deletion-guard` (draft PR #353), based on `feat/safety-emergency-landing-zone-retired-record-immutability`.
- Latest commit: `dcc0ae1143561bf75d320d8f9bdb7039ca80182d`.
- Migration `d4e8a2c6f190` applied locally; focused guarded regression passed: **1 passed, 53 deselected in 8.63s**. Database safety check passed against `camp_operations_test` on `127.0.0.1:5433` as `campops_test`.
- PR #353 remains draft, open and unmerged. No CI was run.
- Next feature: immutable verification history for emergency evacuation arrangements, on a new branch stacked on the retired landing-zone deletion-guard branch.


## Active feature checkpoint — 27 December 2026

- Completed green feature: `feat/safety-emergency-landing-zone-retired-record-deletion-guard`, draft PR #353, based on `feat/safety-emergency-landing-zone-retired-record-immutability`; latest commit `dcc0ae1143561bf75d320d8f9bdb7039ca80182d`; focused guarded result **1 passed, 53 deselected in 8.63s**.
- Active feature: `feat/safety-evacuation-arrangement-verification-history`, based on the retired landing-zone deletion-guard branch. Implementation adds append-only provider-verification snapshots and a read-only history endpoint for emergency evacuation arrangements.
- Migration and focused local validation are pending. Keep this feature draft and unmerged; no CI runs.


### Validated feature — 27 December 2026

- Feature: immutable, company-scoped verification history for emergency evacuation arrangements. Branch `feat/safety-evacuation-arrangement-verification-history`, based on `feat/safety-emergency-landing-zone-retired-record-deletion-guard`; draft PR #354 remains open and unmerged.
- Migration `e4c8a2d6f190` applied successfully. Follow-up migration `f3a9c6d2e810` adds the model-standard `updated_at` column required by SQLAlchemy's timestamp mixin. PostgreSQL index name shortened to remain within the 63-character identifier limit; model metadata aligned with the migration.
- Focused guarded test `safety_emergency_evacuation_arrangements_require_provider_confirmation_and_preserve_company_scope` passed: **1 passed, 53 deselected in 9.74s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- The test confirms provider confirmation requirements, append-only verification snapshots across repeated checks, company scoping and direct SQL UPDATE/DELETE protection. No CI run; no merge.
- Next: develop the next safety/emergency evacuation-arrangement lifecycle safeguard on a new feature branch stacked on this validated branch. Continue one focused guarded local test at a time; do not retest this green feature.


## Active feature checkpoint — 27 December 2026

- Previous green feature: `feat/safety-evacuation-arrangement-verification-history`, draft PR #354, stacked on `feat/safety-emergency-landing-zone-retired-record-deletion-guard`. Migrations `e4c8a2d6f190` and `f3a9c6d2e810` applied; focused guarded test passed **1 passed, 53 deselected in 9.74s**. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-review-required-action`, stacked on `feat/safety-evacuation-arrangement-verification-history`. Adds an authenticated, company-scoped review-required action for currently verified evacuation arrangements. Requires timezone-aware event time, reason, evidence and reference; preserves previous verification fields and immutable snapshots; rejects repeated transitions and non-verified starting states. A review-required arrangement remains eligible for fresh provider-backed verification, appending a new snapshot.
- Focused guarded local test pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_review_required_preserves_verification_and_allows_reverification -q`. No migration required. Draft PR only; no CI and no merge.

## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-review-required-action`, draft PR #355, based on `feat/safety-evacuation-arrangement-verification-history`.
- Focused guarded test `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_review_required_preserves_verification_and_allows_reverification -q` passed **1 passed, 54 deselected in 6.76s**. Database safety check passed for `camp_operations_test`, `campops_test`, `127.0.0.1:5433`. No migration required. PR #355 remains draft, open and unmerged; no CI run.
- Next feature: add evidence-backed retirement for emergency evacuation arrangements, preserving immutable verification history and making retirement terminal. Stack on `feat/safety-evacuation-arrangement-review-required-action`.
- Continue development-first: no CI, no merges, no local worktrees, and no reopening green work.

## Active feature checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-review-required-action`, draft PR #355. Focused guarded test passed **1 passed, 54 deselected in 6.76s**; database safety check passed for `camp_operations_test`, `campops_test`, `127.0.0.1:5433`. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-retirement`, stacked on `feat/safety-evacuation-arrangement-review-required-action`. Adds evidence-backed retirement for verified or review-required evacuation arrangements, preserves provider verification history, and blocks API reverification after retirement.
- Focused guarded test pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_retirement_requires_evidence_and_blocks_reverification -q`. No migration required.
- Continue with draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.



## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-retirement`, draft PR #356, based on `feat/safety-evacuation-arrangement-review-required-action`. Focused guarded test passed **1 passed, 55 deselected in 8.23s**; database safety check passed for `camp_operations_test`, `campops_test`, `127.0.0.1:5433`. No migration required. PR #356 remains open, draft and unmerged; no CI run.
- Current feature: `feat/safety-evacuation-arrangement-retired-record-immutability`, stacked on `feat/safety-evacuation-arrangement-retirement`. Migration `a2d9c6e4f810` adds a database BEFORE UPDATE OR DELETE guard for retired arrangement rows. The focused regression attempts direct SQL update and delete and confirms the retired record and provider confirmation remain unchanged.
- Focused guarded migration upgrade and test pending: `set -a && source .env.test && set +a && APP_ENV=development alembic upgrade heads && APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_retirement_requires_evidence_and_blocks_reverification -q`.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-retired-record-immutability`, draft PR #357, based on `feat/safety-evacuation-arrangement-retirement`. Migration `a2d9c6e4f810` applied successfully; PostgreSQL rejects UPDATE and DELETE against retired evacuation-arrangement records. Focused guarded test passed **1 passed, 55 deselected in 6.99s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. PR #357 remains open, draft and unmerged; no CI run.
- Next feature: add a read-only, company-scoped chronological lifecycle history for emergency evacuation arrangements, combining immutable provider-verification snapshots with audited creation, review-required and retirement transitions. Preserve event provenance and evidence; this is historical recordkeeping, not a claim of current provider availability or capacity.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.


## Current feature checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-retired-record-immutability`, draft PR #357, based on `feat/safety-evacuation-arrangement-retirement`. Migration `a2d9c6e4f810` applied; focused guarded test passed **1 passed, 55 deselected in 6.99s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-lifecycle-history`, stacked on the retired-record immutability branch. Adds a read-only, company-scoped chronological history combining immutable provider-verification snapshots with audited creation, review-required and retirement events. Verification snapshots retain provider-supplied verification time and use their database recording timestamp for timeline chronology. Test covers initial verification, review-required, reverification, retirement, actor/evidence provenance and missing-record handling.
- Focused guarded local validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_lifecycle_history_combines_verification_and_audit_events -q`. No migration required. Draft PR only; no CI and no merge.


## Live handover checkpoint — 27 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-lifecycle-history`, draft PR #358, based on `feat/safety-evacuation-arrangement-retired-record-immutability`. Focused guarded test passed **1 passed, 56 deselected in 8.36s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No migration required. PR #358 remains open, draft and unmerged; no CI run. Do not retest.
- The emergency evacuation-arrangement lifecycle now has provider-verification snapshots, evidence-backed review-required and retirement actions, database-enforced retired-record immutability, and a chronological read-only lifecycle timeline. Historical records must not be represented as live provider availability, capacity or dispatch readiness.
- Next: continue the emergency evacuation-arrangement workflow with a focused safeguard that records explicit replacement/supersession relationships when an arrangement is retired and a new arrangement is established. Preserve the retired record permanently, retain both timelines, and avoid implying that creating a replacement confirms provider readiness. Stack the next feature on `feat/safety-evacuation-arrangement-lifecycle-history`.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.


## Active feature checkpoint — 27 December 2026

- Previous green feature: `feat/safety-evacuation-arrangement-lifecycle-history`, draft PR #358, based on `feat/safety-evacuation-arrangement-retired-record-immutability`. Focused guarded test passed **1 passed, 56 deselected in 8.36s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-linkage`, stacked on `feat/safety-evacuation-arrangement-lifecycle-history`, draft PR #359. Adds an authenticated evidence-backed relationship between a retired arrangement and a separately verified replacement of the same type; retirement, immutable link and audit event commit atomically. Includes company-scoped supersession history and lifecycle integration.
- Migration `b6e2d9a4c710`, down revision `a2d9c6e4f810`. Focused guarded migration upgrade and test pending. Preserve both arrangements and histories. A replacement link does not establish current provider availability, capacity or dispatch readiness.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.


## Live handover checkpoint — 27 December 2026 (supersession regression fixes)

- Active branch: `feat/safety-evacuation-arrangement-supersession-linkage`; base: `feat/safety-evacuation-arrangement-lifecycle-history`; draft PR #359.
- The user applied migrations through `c4f9a2d7e610` successfully. The supersession endpoint now inserts its immutable link with database timestamp defaults; initial missing-default integrity handling was corrected.
- Latest focused test exposed two integration defects after the supersession itself succeeded: the lifecycle response schema omitted the `superseded` event literal, and shared API fixture teardown did not remove immutable supersession links or bypass the retired-arrangement guard for isolated test-company cleanup.
- Fixed the lifecycle event Literal to include `superseded`. Updated `tests/test_api.py` teardown to delete supersession links before parent arrangements with user triggers disabled only during isolated fixture cleanup, and to disable/restore the retired-arrangement trigger around arrangement deletion.
- These fixes are committed on the active branch. Rerun the same focused guarded test; no new migration is required. Do not mark the feature green until it passes. No CI, no merges, no local worktrees.


## Validated feature checkpoint — 27 December 2026

- Feature: `feat/safety-evacuation-arrangement-supersession-linkage`, draft PR #359, based on `feat/safety-evacuation-arrangement-lifecycle-history`.
- Migrations `b6e2d9a4c710` and `c4f9a2d7e610` applied successfully. The follow-up migration supplies database timestamp defaults for immutable supersession records.
- Focused guarded test: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q` — **1 passed, 57 deselected in 11.83s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`.
- Regression includes verified same-type replacement, atomic retirement/link/audit, both-side history, lifecycle event integration, duplicate rejection, append-only enforcement and fixture cleanup. PR #359 remains open, draft and unmerged. No CI run.
- Next: continue the emergency evacuation-arrangement record lifecycle with a focused database safeguard ensuring supersession relationships cannot be detached or bypassed by alternate writes, while allowing a verified replacement to become the prior record in a later legitimate chain. Stack on `feat/safety-evacuation-arrangement-supersession-linkage`.
- No CI, no merges, no local worktrees, and no retesting green work.


## Active feature checkpoint — 27 December 2026 (supersession lineage)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-linkage`, draft PR #359. Migrations `b6e2d9a4c710` and `c4f9a2d7e610` applied; focused guarded test passed **1 passed, 57 deselected in 11.83s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. Do not retest.
- Current branch: `feat/safety-evacuation-arrangement-supersession-lineage`, stacked on the supersession-linkage branch. Adds a read-only company-scoped endpoint that traverses the complete connected supersession chain from any arrangement, returning immutable links in chronological order. Regression extends the supersession scenario to a three-arrangement chain and checks lineage from the predecessor, middle replacement and terminal replacement, plus missing-record handling and cleanup.
- No migration required. Focused guarded test pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`.
- Draft PR only; no CI, no merges, no local worktrees, and no retesting green work.


## Live handover checkpoint — 28 December 2026

- Latest validated feature: `feat/safety-evacuation-arrangement-supersession-lineage`, draft PR #360, based on `feat/safety-evacuation-arrangement-supersession-linkage`. No migration required. Focused guarded test `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q` passed **1 passed, 57 deselected in 7.70s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. PR #360 remains open, draft and unmerged. Do not retest.
- Next feature: add database-level safeguards that prevent supersession relationships from being detached, altered or bypassed through alternate write paths, while allowing a verified replacement to become the prior arrangement in a later legitimate supersession chain. Stack on `feat/safety-evacuation-arrangement-supersession-lineage`.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.


## Active feature checkpoint — 28 December 2026 (supersession database safeguards)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-lineage`, draft PR #360. Focused guarded test passed **1 passed, 57 deselected in 7.70s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-database-immutability`, stacked on the lineage branch, draft PR #361. Migration `d9e4a7c2f610` adds database validation for supersession inserts and blocks TRUNCATE in addition to the existing UPDATE/DELETE append-only guard. Inserts require a retired prior, a verified same-type replacement and valid verification chronology. The existing chain regression proves a replacement can later become the prior record in a legitimate subsequent link.
- Guarded migration upgrade succeeded (`c4f9a2d7e610 -> d9e4a7c2f610`). Focused guarded test `safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only` passed **1 passed, 57 deselected in 14.25s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. Do not retest.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no retesting green work.

- Next: extend supersession-chain read models with an explicit current-terminal/replacement summary, derived from the immutable lineage and current arrangement verification state. Keep history distinct from provider availability; stack on this branch.


## Live handover checkpoint — 28 December 2026

- Latest green feature: `feat/safety-evacuation-arrangement-supersession-database-immutability`, draft PR #361, stacked on `feat/safety-evacuation-arrangement-supersession-lineage`. Migration `d9e4a7c2f610` applied successfully. Focused guarded test passed **1 passed, 57 deselected in 14.25s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-terminal-status`, stacked on the database-immutability branch, draft PR #362. Adds a read-only terminal-status endpoint that resolves the current terminal arrangement from any member of the chain, returning current verification/currency data and complete immutable lineage. It fails closed on ambiguous lineage. No migration required.
- Focused guarded test pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`.
- Continue development-first. No CI, no merges, no local worktrees, and no retesting green work.


## Live handover checkpoint — 28 December 2026 (supersession terminal status validated)

- Latest validated feature: `feat/safety-evacuation-arrangement-supersession-terminal-status`, draft PR #362, stacked on `feat/safety-evacuation-arrangement-supersession-database-immutability`. The read-only, company-scoped terminal-status endpoint resolves the unique terminal arrangement from any chain member and returns terminal verification/currency fields plus complete immutable lineage. Ambiguous chains fail closed with an integrity conflict. No migration required.
- Focused guarded regression `safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only` passed **1 passed, 57 deselected in 7.61s**. Database safety check passed for `camp_operations_test`, `campops_test`, `127.0.0.1:5433`. PR #362 remains open, draft and unmerged; no CI run. Do not retest.
- Next: add an explicit, deterministic currency classification to the terminal-status read model, distinguishing unknown/unverified, expired, review-due and current administrative verification based on an explicit evaluation date. Preserve provider availability and dispatch readiness as separate, unasserted concepts. Stack on this branch.
- Continue development-first: no CI, no merges, no local worktrees, and no reopening green work.


## Active feature checkpoint — 28 December 2026 (terminal verification currency)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-terminal-status`, draft PR #362. Focused guarded regression passed **1 passed, 57 deselected in 7.61s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-terminal-currency`, stacked on the terminal-status branch. Extends the read-only terminal-status response with a deterministic administrative currency classification evaluated against an explicit `as_of` query date (defaults to today): unverified, review-required, retired, expired, review-due, current or undated. Expiry takes precedence over review due; no classification asserts live provider availability, capacity or dispatch readiness. No migration required.
- Focused guarded validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`. Regression covers current, review-due and expired boundaries using explicit dates.
- Continue draft PRs only. No CI, no merges, no local worktrees, and no reopening green work.


## Live handover checkpoint — 28 December 2026 (terminal currency validated)

- Latest green feature: `feat/safety-evacuation-arrangement-supersession-terminal-currency`, draft PR #363, stacked on `feat/safety-evacuation-arrangement-supersession-terminal-status`. The terminal-status read model now classifies administrative verification currency as unverified, review-required, retired, expired, review-due, current or undated, with deterministic optional `as_of` evaluation and expiry precedence. It does not assert provider availability, capacity or dispatch readiness. No migration required.
- Focused guarded test `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q` passed **1 passed, 57 deselected in 8.14s**. Database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. PR #363 remains open, draft and unmerged; no CI run. Do not retest.
- Next: continue evacuation-arrangement supersession capabilities with a read-only company-scoped chain overview that aggregates each chain's terminal arrangement and administrative currency, without implying provider availability. Stack on `feat/safety-evacuation-arrangement-supersession-terminal-currency`.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.


## Active feature checkpoint — 28 December 2026 (supersession chain overview)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-terminal-currency`, draft PR #363. Focused guarded test passed **1 passed, 57 deselected in 8.14s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-chain-overview`, stacked on the terminal-currency branch. Adds a read-only company-scoped `GET /supersession-chains` endpoint with optional deterministic `as_of` date. Each chain summary identifies its unique root and terminal arrangements, arrangement/link counts, full chronological lineage, and terminal administrative verification currency. Ambiguous components fail closed unless they resolve to exactly one root and one terminal. No migration required.
- Regression extends the existing three-arrangement chain test to verify the overview summary and lineage. Focused guarded validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`.
- No CI run; draft PR only; no merge. Continue development-first.


## Live handover checkpoint — 28 December 2026 (supersession chain overview validated)

- Latest green feature: `feat/safety-evacuation-arrangement-supersession-chain-overview`, draft PR #364, stacked on `feat/safety-evacuation-arrangement-supersession-terminal-currency`. The read-only company-scoped `GET /supersession-chains` endpoint returns each connected chain once, with unique root and terminal arrangements, counts, full chronological immutable lineage, and terminal administrative verification currency evaluated on an optional `as_of` date. Ambiguous components fail closed. No migration required.
- Focused guarded test `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q` passed **1 passed, 57 deselected in 13.03s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. PR #364 remains open, draft and unmerged; no CI run. Do not retest.
- Next: continue emergency evacuation arrangement governance with a focused read-only integrity/reconciliation view that identifies disconnected, malformed or inconsistent supersession records without implying live provider availability. Stack on `feat/safety-evacuation-arrangement-supersession-chain-overview`.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.


## Live handover checkpoint — 28 December 2026 (supersession reconciliation implementation)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-chain-overview`, draft PR #364. Focused guarded test passed **1 passed, 57 deselected in 13.03s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-reconciliation`, stacked on the chain-overview branch. Adds a read-only, company-scoped `GET /supersession-reconciliation` report that evaluates each connected component, returning record identifiers/counts, root/terminal counts, and stable finding codes for structural and record-level inconsistencies. It reports malformed components instead of failing the entire listing, and never mutates historical records. No migration required.
- Regression extends the supersession workflow test with a legitimate second incoming link that creates a multi-root component; reconciliation must report `issues_found`, two roots, one terminal, and the relevant finding code. Focused guarded validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`.
- No CI run; draft PR only; no merge. Continue development-first.


## Live handover checkpoint — 28 December 2026 (supersession reconciliation validated)

- Latest green feature: `feat/safety-evacuation-arrangement-supersession-reconciliation`, draft PR #365, stacked on `feat/safety-evacuation-arrangement-supersession-chain-overview`. The read-only company-scoped `GET /supersession-reconciliation` report evaluates connected components independently and returns identifiers/counts, root/terminal counts, integrity status and stable findings for malformed or inconsistent supersession history. It reports issues without aborting the listing or mutating immutable records. No migration required.
- Focused guarded test `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q` passed **1 passed, 57 deselected in 8.90s**. Database safety check passed for `camp_operations_test`, role `campops_test`, server `127.0.0.1:5433`. No CI run; PR #365 remains open, draft and unmerged. Do not retest.
- Next: extend evacuation-arrangement governance with a read-only, per-arrangement reconciliation/detail view that exposes individual record-level findings alongside the component report, while preserving strict company scoping and administrative-only semantics. Stack on `feat/safety-evacuation-arrangement-supersession-reconciliation`.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.


## Active feature checkpoint — 28 December 2026 (per-arrangement supersession reconciliation)

- Previous green feature: `feat/safety-evacuation-arrangement-supersession-reconciliation`, draft PR #365. Focused guarded test passed **1 passed, 57 deselected in 8.90s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration required. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-record-detail`, stacked on the reconciliation branch. Adds read-only company-scoped `GET /{arrangement_id}/supersession-reconciliation`, returning the selected record's identity/status, connected component IDs and integrity counts/findings, plus direct incoming/outgoing immutable links. Records without supersession history are explicitly `not_linked`; missing or cross-company records return 404. No migration required.
- Regression extends the supersession workflow test to cover a linked record's component findings and direct outgoing link, an unlinked arrangement, and a missing arrangement. Focused guarded validation pending: `APP_ENV=development ./scripts/run_tests.sh tests/test_safety_incidents.py -k safety_emergency_evacuation_arrangement_supersession_links_verified_replacement_and_is_append_only -q`.
- No CI run; draft PR only; no merge. Continue development-first.



## Live development checkpoint — 28 December 2026

- Most recent green feature: `feat/safety-evacuation-arrangement-supersession-record-detail`, draft PR #366, stacked on `feat/safety-evacuation-arrangement-supersession-reconciliation`. Focused guarded test: **1 passed, 57 deselected in 9.86s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration; no CI; no merge. Do not retest.
- Most recent green feature: `feat/safety-evacuation-arrangement-supersession-register`, draft PR #367, stacked on `feat/safety-evacuation-arrangement-supersession-record-detail`. Focused guarded test passed **1 passed, 57 deselected in 7.41s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. The company-wide read-only register returns each arrangement exactly once, including unlinked records, with component integrity, root/terminal context, findings and terminal administrative verification currency; ambiguous terminal identity/currency is not guessed. Supports deterministic evaluation date and pagination. No migration; no CI; no merge. Do not retest.
- Current development should extend the same governance area with a read-only register query/filter capability that allows operators to narrow the company-wide arrangement register by lifecycle/verification state and integrity status while preserving deterministic ordering, pagination, and company scoping. Stack on `feat/safety-evacuation-arrangement-supersession-register`.
- Continue development-first. Do not audit/reopen green features, run CI, merge PRs, or use local worktrees. Ask the user only to run the focused local test when implementation is ready.


## Active development checkpoint — 28 December 2026 (supersession register filters)

- Most recent green feature: `feat/safety-evacuation-arrangement-supersession-register`, draft PR #367. Focused guarded test passed **1 passed, 57 deselected in 7.41s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration; no CI; no merge. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-register-filters`, draft PR #368, stacked on the green register branch. Adds optional verification-status and integrity-status filters to the company-wide register. Filters combine, apply before pagination, and determine the total-count header; invalid values are rejected. Focused guarded validation pending.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.


## Active development checkpoint — 28 December 2026 (supersession register summary)

- Most recent green feature: `feat/safety-evacuation-arrangement-supersession-register-filters`, draft PR #368. Focused guarded test passed **1 passed, 57 deselected in 8.38s**; database safety check passed for `camp_operations_test` / `campops_test` / `127.0.0.1:5433`. No migration; no CI; no merge. Do not retest.
- Current feature: `feat/safety-evacuation-arrangement-supersession-register-summary`, draft PR #369, stacked on the green register-filter branch. Adds a read-only full-register summary with deterministic evaluation date, total and linked arrangement counts, distinct component count, and counts by integrity, verification and terminal currency classifications. Focused guarded validation pending.
- Continue development-first. No CI, no merges, no local worktrees, and no reopening green work.
