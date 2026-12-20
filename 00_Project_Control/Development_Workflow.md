# Camp Operations Manager — Development Workflow

**This is the authoritative working procedure for ChatGPT-assisted development. Read this document at the start of every new project chat before taking development action.** The Progress Log is the source of truth for completed implementation and validation details; this document records the workflow and the live handover checkpoint.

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

### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-parts-return-attribution`
- Base: `feat/machinery-repair-rework-cycle`
- Scope: reconcile controlled inventory stock returns against the exact posted issue lines attributed to machinery repair work orders.
- Implementation: the repair execution summary reports issued, returned and outstanding quantities per item and unit. Only posted or acknowledged stock returns are counted, linked through the original issue transaction line; draft returns do not reduce outstanding quantities. The summary continues to distinguish stock issued/returned from actual consumption.
- Regression coverage extends `test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line` to post a usable stock return against the linked issue line and verify the outstanding balance.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 247 deselected in 10.05s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#190 — Reconcile machinery repair parts returns](https://github.com/SPETD-Ltd/camp-operations-manager/pull/190), targeting `feat/machinery-repair-rework-cycle`; open, draft and unmerged.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-fuel-issue-attribution`
- Base: `feat/machinery-repair-parts-return-attribution`
- Scope: attribute existing posted machinery fuel issues to repair work orders and include those issues in the repair execution summary.
- Implementation: added nullable, company-and-asset-constrained `repair_id` linkage to `machinery_fuel_issues`; a repair endpoint links an existing asset-level fuel attribution to one open repair, with company/asset validation, closed-repair rejection, duplicate-link prevention and audit evidence. Added a paginated repair fuel-issues read endpoint.
- Execution summary now reports repair-linked fuel issue count and litres by inventory item, separately from parts and labour. It continues to label all quantities as issued, not consumed.
- Migration: `c61a8f3d2e90`, adding the nullable repair link, composite foreign key and lookup index.
- Regression coverage extends `test_machinery_fuel_issue_attribution_uses_posted_inventory_line`, including valid linkage, duplicate rejection, closed-repair rejection, cross-asset rejection and execution-summary totals.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_fuel_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 247 deselected in 7.11s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. The focused test exercises the new linkage and summary as well as the existing fuel interval date filters.



### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-cancellation-closeout-evidence`
- Base: `feat/machinery-repair-fuel-issue-attribution`
- Scope: make repair cancellation an explicitly evidenced terminal close-out, parallel to the existing independently verified return-to-service outcome.
- Implementation: add `cancelled_at` and `cancelled_by_employee_id` to repair work orders and API reads. Cancellation transitions populate both fields from the recorded event and responsible active employee. Database constraints require both fields for cancelled repairs, forbid them on other statuses, enforce same-company employee attribution and prevent cancellation before repair start. Existing cancelled records are backfilled from their append-only cancellation progress events; migration fails safely if any legacy cancelled repair lacks that evidence.
- Regression coverage verifies cancellation metadata, actor attribution and rejection of attempts to reopen a cancelled work order.
- Migration: `d7a4c9e1b620`, based on `c61a8f3d2e90`.
- Draft PR: pending focused local validation.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-assignment-closeout`
- Base: `feat/machinery-repair-cancellation-closeout-evidence`
- Scope: ensure mechanic assignment records close with the repair work order so workshop staffing records cannot remain active after a repair has been cancelled or returned to service.
- Implementation: terminal repair transitions automatically set `unassigned_at` on all active mechanic assignments to the transition timestamp, write an audit event for each closure, and reject close-out if an active assignment is scheduled to begin after the close-out timestamp. Assignment history remains readable and attributable.
- Regression coverage extends `test_machinery_repair_cancellation_records_terminal_closeout_evidence` to verify that cancellation closes the active mechanic assignment at the exact cancellation timestamp.
- **Validation:** Focused local API regression passed: 1 passed, 248 deselected.
- Draft PR: pending focused local validation; target `feat/machinery-repair-cancellation-closeout-evidence`.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-assignment-overlap-protection`
- Base: `feat/machinery-repair-assignment-closeout`
- Scope: prevent one mechanic from being assigned to multiple repair work orders over overlapping time periods.
- Implementation: assignment creation locks the active employee row to serialize competing assignment attempts, then checks the employee's company-scoped assignment history. An assignment whose end is absent or at/after the proposed start blocks the new assignment with HTTP 409. Previously ended assignments remain reusable after their end timestamp.
- Regression coverage extends `test_machinery_repair_cancellation_records_terminal_closeout_evidence` with a second repair work order and verifies that the same mechanic cannot be assigned to both concurrently.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_cancellation_records_terminal_closeout_evidence -q` — **1 passed, 248 deselected in 12.29s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#194 — Prevent overlapping mechanic assignments](https://github.com/SPETD-Ltd/camp-operations-manager/pull/194), targeting `feat/machinery-repair-assignment-closeout`; open, draft and unmerged.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-assignment-history`
- Base: `feat/machinery-repair-assignment-overlap-protection`
- Scope: provide immutable, attributable history for mechanic assignment and release on machinery repair work orders.
- Implementation: added a company-scoped append-only event ledger; assignment creation, explicit unassignment and terminal repair close-out write events transactionally. Added a chronologically ordered, paginated assignment-event read endpoint. Existing assignment records are backfilled without fabricating historical unassignment actors.
- Migration: `e6b2c9a4d710`, based on `d7a4c9e1b620`.
- Regression coverage extends `test_machinery_repair_cancellation_records_terminal_closeout_evidence` to verify assigned/unassigned events, actor attribution, event immutability and terminal close-out linkage.
- **Validation:** Pending focused local API test and migration upgrade.
- Draft PR: pending local validation; target `feat/machinery-repair-assignment-overlap-protection`.



### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-assignment-history`
- Base: `feat/machinery-repair-assignment-overlap-protection`
- Implementation: company-scoped append-only mechanic assignment history for assignment, explicit release and terminal repair close-out; chronological paginated read endpoint; legacy assignment backfill without fabricated historical actors.
- Migration: `e6b2c9a4d710`, based on `d7a4c9e1b620`.
- **Validation:** migration upgrade succeeded; `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_cancellation_records_terminal_closeout_evidence -q` — **1 passed, 248 deselected in 8.54s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#195 — Add append-only machinery repair assignment history](https://github.com/SPETD-Ltd/camp-operations-manager/pull/195), targeting `feat/machinery-repair-assignment-overlap-protection`; open, draft and unmerged.

### Current next-step checkpoint

Continue machinery repair execution controls on a new feature branch stacked on `feat/machinery-repair-assignment-history`. Keep the feature focused, add meaningful API regression coverage, update this workflow and the Progress Log, and request one local validation milestone before opening the next stacked draft PR.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-labour-interval-boundaries`
- Base: `feat/machinery-repair-assignment-history`
- Scope: ensure recorded mechanic labour intervals fit entirely within the mechanic's assignment and the repair's completion window, rather than validating only the labour start timestamp.
- Implementation: calculate the labour end timestamp from `worked_at + minutes_spent`; reject entries that extend beyond an ended assignment or beyond repair completion. Exact-boundary entries remain valid.
- Regression coverage extends `test_machinery_repair_labour_entries_are_attributable_and_assignment_scoped` to accept an interval ending exactly at assignment release and reject one that crosses the release boundary.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 11.02s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#217 — Require independent review for machinery defect closeout](https://github.com/SPETD-Ltd/camp-operations-manager/pull/217), targeting `feat/machinery-defect-closeout-evidence-required`; open, draft and unmerged.
- Draft PR: pending local validation; target `feat/machinery-repair-assignment-history`.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-labour-overlap-protection`
- Base: `feat/machinery-repair-labour-interval-boundaries`
- Scope: prevent one mechanic from having overlapping recorded labour intervals across machinery repair work orders.
- Implementation: lock the active employee row to serialize concurrent submissions, then check company-scoped labour records using complete interval overlap comparisons. Adjacent intervals remain valid; overlaps return HTTP 409. The lookup window is bounded by the existing maximum labour duration constraint.
- Regression coverage verifies that an overlapping interval for the same employee is rejected.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_labour_entries_are_attributable_and_assignment_scoped -q` — **1 passed, 248 deselected in 9.67s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation; target `feat/machinery-repair-labour-interval-boundaries`.

### Current next-step checkpoint

Continue machinery repair labour controls on a new feature branch stacked on `feat/machinery-repair-labour-overlap-protection`. Keep the next feature focused, add meaningful API regression coverage, update this workflow and the Progress Log, and request one local validation milestone before opening the next stacked draft PR.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-labour-approval`
- Base: `feat/machinery-repair-labour-overlap-protection`
- Scope: enforce the append-only contract of machinery repair labour evidence at the PostgreSQL boundary.
- Implementation: migration `f4c8a2d6e190` adds a database trigger rejecting UPDATE and DELETE operations on repair labour entries. Test fixture cleanup explicitly disables user triggers for this protected evidence table, matching existing guarded-history cleanup.
- Regression coverage extends the focused repair labour API test with direct SQL attempts to alter and delete a recorded entry.
- **Validation:** Pending focused local API test and migration upgrade.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-labour-approval-events`
- Base: `feat/machinery-repair-labour-approval`
- Scope: independent, attributable review decisions for individual machinery repair labour entries.
- Implementation: added append-only approval/rejection events, company-scoped references to the labour entry, repair, reviewer and acting user, plus chronological review history. The mechanic cannot review their own entry; review must occur after the complete recorded labour interval. Subsequent decisions must have strictly later timestamps, preserving the full decision history.
- API: POST and paginated GET under `/repairs/{repair_id}/labour-entries/{labour_entry_id}/approvals`.
- Migration: `a8c4e2d9f610`, based on `f4c8a2d6e190`; adds a composite labour-entry key, approval-event table, company-scoped foreign keys, checks, index and append-only database trigger.
- Regression coverage: independent reviewer, self-review rejection, early-review rejection, approval and later rejection chronology, read history, and database rejection of UPDATE/DELETE.
- **Validation:** Migration `a8c4e2d9f610` applied successfully; `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_labour_entries_are_attributable_and_assignment_scoped -q` — **1 passed, 248 deselected in 8.53s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#198 — Add independent review history for machinery repair labour](https://github.com/SPETD-Ltd/camp-operations-manager/pull/198), targeting `feat/machinery-repair-labour-approval`; open, draft and unmerged.

### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-labour-approval-events`
- Base: `feat/machinery-repair-labour-approval`
- Implementation: append-only, company-scoped approval/rejection events for individual repair labour entries, independent reviewer enforcement, chronological decisions and paginated history.
- Migration: `a8c4e2d9f610`, based on `f4c8a2d6e190`.
- **Validation:** migration upgrade succeeded; focused API test — **1 passed, 248 deselected in 8.53s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#198 — Add independent review history for machinery repair labour](https://github.com/SPETD-Ltd/camp-operations-manager/pull/198), targeting `feat/machinery-repair-labour-approval`; open, draft and unmerged.

### Most recently implemented feature — 20 December 2026

- Branch: `feat/machinery-repair-labour-approval-gate`
- Base: `feat/machinery-repair-labour-approval-events`
- Scope: require independent approval of every recorded repair labour entry before a repair work order can be completed.
- Implementation: completion now checks each labour entry's latest review decision. Missing or rejected decisions block completion, and an approval timestamp must strictly precede the completion timestamp. Repairs with no recorded labour entries retain the existing completion workflow. The repair row lock serialises labour-entry and review writes against completion.
- Regression coverage: extends `test_machinery_repair_completion_requires_recorded_test_results` with an assigned mechanic labour entry, missing-review and rejected-review completion blocks, subsequent independent approval, and successful completion only after approval.
- **Validation:** Pending focused local API test.
- Draft PR: pending validation; target `feat/machinery-repair-labour-approval-events`.

### Current next-step checkpoint

Continue machinery repair execution controls on a new feature branch stacked on `feat/machinery-repair-labour-approval-gate`. Keep the next feature focused, add meaningful API regression coverage, update this workflow and the Progress Log, and request one local validation milestone before opening the next stacked draft PR.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-labour-approval-gate`
- Base: `feat/machinery-repair-labour-approval-events`
- Implementation: repair completion now requires the latest independent review of every recorded labour entry to be `approved`. Missing or rejected decisions block completion, and approval must precede completion. The regression test covers rejected and missing reviews, subsequent approval, completion, rework, fresh labour approval and recommpletion.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 8.93s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. No migration required.
- Draft PR: pending creation; target `feat/machinery-repair-labour-approval-events`.

### Next feature

Continue machinery repair execution controls on a new feature branch stacked on `feat/machinery-repair-labour-approval-gate`. Keep the next feature focused, add meaningful API regression coverage, update this workflow and the Progress Log, and request one local validation milestone before opening the next stacked draft PR.



### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-parts-disposition`
- Base: `feat/machinery-repair-labour-approval-gate`
- Scope: close the accountability gap between posted stock issues, usable returns and the parts actually dealt with during a repair.
- Implementation: added a one-time, attributable disposition record for each repair-attributed parts issue. It records installed, scrapped and retained quantities, with an active company employee and acting user, timestamp and nonblank notes. The quantities must exactly reconcile to the issued quantity less posted/acknowledged inventory returns. The API locks the repair and issue rows, rejects duplicate or closed-repair dispositions, and exposes a paginated repair-level read endpoint. Disposition records are append-only at the database boundary. These records do not create or alter inventory movements.
- Migration: `b2d7e4a91c60`, based on `a8c4e2d9f610`.
- Regression coverage extends `test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line` to verify returned-quantity reconciliation, under-accounting rejection, duplicate rejection, attribution, listing and database UPDATE/DELETE protection.
- **Validation:** Pending migration upgrade and focused local API test.
- Draft PR: pending local validation; target `feat/machinery-repair-labour-approval-gate`.



### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-parts-closeout-gate`
- Base: `feat/machinery-repair-parts-disposition`
- Implementation: repair completion and cancellation now require every repair-attributed stock issue to reconcile exactly to posted/acknowledged stock returns plus its append-only installed/scrapped/retained disposition. The repair row lock and issue-row locks serialize close-out against repair issue/disposition writes. Inventory remains the authoritative movement ledger; no new stock movements or migration are introduced.
- Regression coverage extends `test_machinery_repair_parts_issue_attribution_uses_posted_inventory_line`: completion is rejected while a 160.000-unit balance remains undispositioned after a 25.500-unit return, then succeeds after the disposition accounts for the balance.
- **Validation:** Pending focused local API test.

- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 248 deselected in 9.27s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. The regression follows the valid `awaiting_parts → in_progress` transition path; completion is blocked until the outstanding issued quantity has a recorded disposition, then succeeds after exact reconciliation. No migration required.
- Draft PR: [#201](https://github.com/SPETD-Ltd/camp-operations-manager/pull/201), open and unmerged; target `feat/machinery-repair-parts-disposition`.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-post-closeout-write-guard`
- Base: `feat/machinery-repair-parts-closeout-gate`
- Scope: prevent execution evidence from being added or amended after a repair has completed or been closed.
- Implementation: new labour entries, labour approval events, mechanic assignments, parts issue attributions, parts dispositions and repair fuel-issue links now reject repairs in `completed`, `returned_to_service`, `cancelled` or `superseded` status with HTTP 409. Reopening a completed repair through the existing controlled rework transition restores the normal write path; historical evidence remains unchanged. Existing transition and independent completion-verification routes are preserved.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to prove that post-completion labour approval and mechanic assignment writes are rejected, while the existing controlled rework cycle still succeeds.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected**; database safety check passed.
- Draft PR: pending creation; target `feat/machinery-repair-parts-closeout-gate`.

### Next feature

Continue machinery repair workflow development on a new branch stacked on `feat/machinery-repair-post-closeout-write-guard`. Prioritise a focused operational control that improves repair close-out traceability without reopening completed evidence or broadening scope into an audit.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-closeout-meter-reading-gate`
- Base: `feat/machinery-repair-post-closeout-write-guard`
- Scope: require a trustworthy final machinery meter observation when a metered asset's repair is completed.
- Implementation: the repair completion payload accepts `final_meter_reading_value`. Metered machinery must supply a nonnegative final value; unmetered machinery rejects an unnecessary value. The API compares it with the latest valid company/asset/meter reading, applying recorded corrections and skipping voided observations, and rejects a decrease. A successful completion appends an immutable machinery meter reading at the repair completion timestamp, attributed to the acting user. Rework completion requires a fresh, nondecreasing final reading. Existing parts, labour, test-result, readiness, independent-verification and return-to-service controls remain in place. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` with missing-reading and regressive-reading rejection, persisted final readings across the rework cycle, and supplies final readings to the existing parts close-out completion test.
- **Validation:** Pending focused local API test.
- Draft PR: pending focused local validation; target `feat/machinery-repair-post-closeout-write-guard`.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-repair-closeout-meter-reading-gate`
- Base: `feat/machinery-repair-post-closeout-write-guard`
- Implementation: repair completion for metered machinery now requires a nonnegative final meter reading. The value must not regress from the latest valid reading after corrections and voids are applied. Successful completion records an attributable meter observation at the completion timestamp; rework requires a fresh nondecreasing reading. Unmetered machinery rejects an unnecessary final reading. Existing close-out, labour, parts, readiness, test-evidence and independent verification controls remain active. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k 'machinery_repair_completion_requires_recorded_test_results or machinery_repair_parts_issue_attribution_uses_posted_inventory_line' -q` — **2 passed, 247 deselected in 11.39s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#203 — Require final meter readings at machinery repair close-out](https://github.com/SPETD-Ltd/camp-operations-manager/pull/203), targeting `feat/machinery-repair-post-closeout-write-guard`; open, draft and unmerged.

### Next feature

Continue machinery repair close-out controls on a new branch stacked on `feat/machinery-repair-closeout-meter-reading-gate`. Prioritise attributable final inspection evidence and a clear, immutable close-out record without duplicating the existing completion-verification or meter-reading ledgers.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-handover-acknowledgement`
- Base: `feat/machinery-repair-closeout-meter-reading-gate`
- Scope: capture the receiving employee's independent acknowledgement when repaired machinery is handed back into operations.
- Implementation: added `POST /repairs/{repair_id}/handover-acknowledgements`. Only repairs already returned to service can be acknowledged; the recipient must be an active company employee distinct from the employee who released the machinery; the timestamp cannot precede release. The repair row is locked to prevent duplicate acknowledgements, and the event is recorded in the existing append-only repair progress ledger with audit attribution. No migration required.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` to verify recipient attribution, progress history and duplicate rejection.
- **Validation:** Pending focused local API test.
- Draft PR: pending local validation; target `feat/machinery-repair-closeout-meter-reading-gate`.


### Current feature validation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-handover-acknowledgement`; base: `feat/machinery-repair-closeout-meter-reading-gate`.
- Focused local API test `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` passed: **1 passed, 248 deselected in 13.38s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#204 — Record independent repair handover acknowledgement](https://github.com/SPETD-Ltd/camp-operations-manager/pull/204), open, draft and unmerged.

### Next feature

Continue machinery repair close-out controls on `feat/machinery-repair-handover-acknowledgement`. Implement attributable final inspection evidence and a clear immutable close-out record, avoiding duplication of the existing completion-verification, meter-reading and handover-acknowledgement ledgers.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-final-inspection-gate`; base: `feat/machinery-repair-handover-acknowledgement`.
- Scope: require attributable final inspection evidence before machinery repair return-to-service.
- Implementation: reuse the existing asset inspection ledger. Return-to-service requires the latest qualifying `post_repair` inspection to be after the latest completion event and no later than release; the inspector must differ from the completion employee; the outcome must be ready/ready-with-restrictions and checklist evidence must contain no failed item. No duplicate close-out or inspection ledger is introduced.
- Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results` for missing inspection, completing-mechanic self-inspection and successful independent final inspection.
- **Validation:** Pending focused local API test.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-repair-defect-handover-resolution`; base: `feat/machinery-repair-final-inspection-gate`.
- Linked defects remain `in_repair` after return-to-service and resolve only after acknowledged handover. For defects linked to multiple repairs, all linked work orders must be terminal and every returned repair must have an acknowledgement before resolution.
- Resolution uses the existing defect lifecycle ledger and records the receiving employee and acknowledgement timestamp. Regression coverage extends `test_machinery_repair_completion_requires_recorded_test_results`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 248 deselected in 12.02s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation against `feat/machinery-repair-final-inspection-gate`.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-terminal-assignment-guard`; base: `feat/machinery-repair-defect-handover-resolution`.
- Scope: prevent reassignment or unassignment after a defect is formally accepted as risk or closed, while preserving assignment changes during active investigation, repair and legitimate resolved-to-repair reopening.
- Implementation: the defect assignment endpoint now rejects `accepted_risk` and `closed` statuses with HTTP 409 before employee resolution or assignment-history writes. Regression coverage exercises both terminal states after valid lifecycle transitions.
- **Validation:** Pending focused local API test.
- Draft PR: pending validation; target `feat/machinery-repair-defect-handover-resolution`.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-lifecycle-chronology-guard`; base: `feat/machinery-defect-terminal-assignment-guard`.
- Scope: preserve strict chronology across the machinery defect lifecycle event stream.
- Implementation: every defect transition now checks the latest company-scoped lifecycle event and rejects an event timestamp that is equal to or earlier than the latest recorded transition. The original defect report timestamp remains the lower bound. Assignment events remain a separate stream.
- Regression coverage extends `test_machinery_defect_assignments_are_attributed_and_append_only` with a backdated lifecycle transition attempt.
- **Validation:** Pending focused local API test.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-closeout-active-repair-guard`; base: `feat/machinery-defect-lifecycle-chronology-guard`.
- Scope: prevent defect closure while any linked repair work order remains active.
- Implementation: the defect transition endpoint rejects `closed` when an active linked repair exists, regardless of whether the defect is resolved or accepted-risk. Terminal repair dispositions remain eligible.
- Regression test: `test_machinery_defect_cannot_close_while_linked_repair_is_active`.
- **Validation:** pending focused local API test.


### Current feature — 20 December 2026

- Branch: feat/machinery-defect-accepted-risk-closeout-restriction-guard
- Base: feat/machinery-defect-closeout-active-repair-guard
- Scope: preserve formal machine restrictions through closure of safety-related accepted-risk defects. Closure requires a current restriction at the recorded closeout time.
- Regression: test_safety_related_accepted_risk_defect_cannot_close_after_restriction_expires.
- Validation: pending focused local API test.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-resolution-evidence-required`; base: `feat/machinery-defect-accepted-risk-closeout-restriction-guard`.
- Standalone machinery defect resolution now requires nonblank corrective-action or resolution evidence in the lifecycle notes. Empty and whitespace-only evidence is rejected with HTTP 422 before the defect state or lifecycle history is changed. Repair-driven resolution after acknowledged handover remains unchanged.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.
- **Validation:** Pending focused local API test.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-risk-acceptance-evidence-required`; base: `feat/machinery-defect-resolution-evidence-required`.
- Scope: require a documented rationale whenever a machinery defect is formally accepted as risk.
- Implementation: transitions to `accepted_risk` now reject empty or whitespace-only lifecycle notes with HTTP 422 before changing defect status or appending lifecycle history. Safety-related accepted-risk transitions retain the existing formal-restriction requirement.
- Regression coverage extends `test_safety_related_accepted_risk_defect_cannot_close_after_restriction_expires` to verify blank rationale rejection, unchanged defect state, and successful acceptance with documented rationale.
- No migration required.
- **Validation:** Pending focused local API test.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-defect-risk-acceptance-evidence-required`; base: `feat/machinery-defect-resolution-evidence-required`.
- Accepted-risk transitions now require nonblank rationale and mitigation notes. Blank evidence is rejected with HTTP 422 before defect state or lifecycle history changes. Existing formal safety-restriction controls remain active.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k safety_related_accepted_risk_defect_cannot_close_after_restriction_expires -q` — **1 passed, 250 deselected in 6.42s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#212 — Require documented rationale for machinery defect risk acceptance](https://github.com/SPETD-Ltd/camp-operations-manager/pull/212), targeting `feat/machinery-defect-resolution-evidence-required`; open, draft and unmerged.

### Current feature

- Branch: `feat/machinery-defect-assessment-evidence-required`
- Base: `feat/machinery-defect-risk-acceptance-evidence-required`
- Scope: require documented inspection findings whenever a machinery defect enters the `assessed` state, including reassessment after other workflow states.
- Implementation: blank or whitespace-only assessment notes are rejected with HTTP 422 before state or lifecycle history changes. No migration required.
- Regression: `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence`.
- **Validation:** Pending focused local API test.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-defect-assessment-evidence-required`; base: `feat/machinery-defect-risk-acceptance-evidence-required`.
- Defect transitions into `assessed` require nonblank inspection findings, including reassessment. Blank evidence is rejected before state/history mutation. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 14.23s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#213 — Require documented assessment findings for machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/213), targeting `feat/machinery-defect-risk-acceptance-evidence-required`; open, draft and unmerged.

### Next feature

- Continue defect lifecycle evidence controls on a new branch stacked on `feat/machinery-defect-assessment-evidence-required`.
- Focus on requiring documented repair-planning rationale when a defect enters `repair_planned`, while preserving the linked repair work-order requirement.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-defect-repair-planning-rationale`; base: `feat/machinery-defect-assessment-evidence-required`.
- Defect transitions into `repair_planned` now require nonblank work-scope and planning-rationale notes. Blank or whitespace-only notes are rejected with HTTP 422 before state or lifecycle-history mutation. The linked repair work-order requirement remains in force. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 13.13s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#214 — Require documented repair-planning rationale for machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/214), targeting `feat/machinery-defect-assessment-evidence-required`; open, draft and unmerged.

### Next feature

- Continue machinery defect lifecycle controls on a new branch stacked on `feat/machinery-defect-repair-planning-rationale`.
- Require documented commencement evidence when a defect transitions into `in_repair`, while preserving the active linked repair work-order requirement and existing repair-driven transitions.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-repair-commencement-evidence`; base: `feat/machinery-defect-repair-planning-rationale`.
- Scope: require documented commencement evidence when a machinery defect enters `in_repair`.
- Implementation: blank or whitespace-only commencement notes are rejected with HTTP 422 before defect state or lifecycle history changes. The existing requirement for a linked repair work order in `in_progress` or `testing` remains active.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify rejection and unchanged `repair_planned` state.
- **Validation:** Pending focused local API test.


### Most recently completed feature — 20 December 2026

- Branch: `feat/machinery-defect-repair-commencement-evidence`; base: `feat/machinery-defect-repair-planning-rationale`.
- Defect transitions into `in_repair` now require nonblank documented work-start evidence. Blank or whitespace-only notes are rejected with HTTP 422 before defect state or lifecycle history changes. The linked repair must still be `in_progress` or `testing`. No migration required.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 14.13s**. Database safety check passed for `camp_operations_test` / `campops_test` at `127.0.0.1:5433`.
- Draft PR: [#215 — Require commencement evidence for machinery defect repairs](https://github.com/SPETD-Ltd/camp-operations-manager/pull/215), targeting `feat/machinery-defect-repair-planning-rationale`; open, draft and unmerged.

### Next feature

- Continue defect lifecycle controls on a new branch stacked on `feat/machinery-defect-repair-commencement-evidence`.
- Require nonblank documented final review and disposition evidence when a defect is closed, rejecting whitespace-only closeout notes before state/history mutation.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-closeout-evidence-required`; base: `feat/machinery-defect-repair-commencement-evidence`.
- Scope: require documented final review and disposition evidence when a machinery defect is closed.
- Implementation: transitions to `closed` now reject blank or whitespace-only notes with HTTP 422 before changing defect state or appending lifecycle history. Existing valid closure paths from `resolved` and `accepted_risk`, including linked-repair and safety-restriction controls, remain in place.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to verify whitespace-only closeout rejection and unchanged `resolved` state.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_defect_lifecycle_transitions_require_valid_workflow_evidence -q` — **1 passed, 250 deselected in 12.94s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#216 — Require final review evidence before closing machinery defects](https://github.com/SPETD-Ltd/camp-operations-manager/pull/216), targeting `feat/machinery-defect-repair-commencement-evidence`; open, draft and unmerged.

### Next feature

- Continue machinery defect lifecycle controls on a new branch stacked on `feat/machinery-defect-closeout-evidence-required`.
- Next, strengthen the terminal defect workflow with a focused control that ensures closed defects cannot be reopened or mutated through alternate lifecycle/assignment paths.


### Current feature implementation checkpoint — 20 December 2026

- Branch: `feat/machinery-defect-independent-closeout-review`; base: `feat/machinery-defect-closeout-evidence-required`.
- Scope: require an independent employee to perform final machinery defect closeout review.
- Implementation: a defect cannot transition to `closed` when the closing employee is the original reporter or current assignee. The closeout event remains attributable to the independent reviewer in the append-only lifecycle history. Existing evidence, linked-repair, chronology and safety-restriction guards remain active. No migration required.
- Regression coverage extends `test_machinery_defect_lifecycle_transitions_require_valid_workflow_evidence` to reject same-person closeout without changing state, then accept closeout by a different employee and verify reviewer attribution.
- **Validation:** Pending focused local API test.
