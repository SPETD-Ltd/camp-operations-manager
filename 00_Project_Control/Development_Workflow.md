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

**State:** Draft PRs #179–#183 remain open, draft and unmerged. PR #183, `feat/machinery-breakdown-lifecycle-history`, is locally validated against #182. Current branch `feat/machinery-breakdown-repair-linkage` is stacked on #183; implementation is pending.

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

1. Implement and locally validate explicit company-scoped breakdown-to-repair linkage, preserving multiple repair attempts and lifecycle context.
2. On green validation, record the exact result and create a draft PR targeting `feat/machinery-breakdown-lifecycle-history`; then continue to the next focused machinery feature.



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

### Current feature

- Branch: `feat/machinery-breakdown-repair-linkage`
- Base: `feat/machinery-breakdown-lifecycle-history`
- Scope: link breakdowns to repair work orders with explicit many-to-many linkage, preserving multiple repair attempts and preventing repair cancellation from silently losing breakdown context; add company-scoped validation and a focused API test.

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
