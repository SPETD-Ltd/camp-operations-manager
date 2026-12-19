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

**State:** Machinery maintenance parts issue linkage is implemented and locally validated. The next feature should be selected and started on a new branch stacked on this feature.

### Most recently completed feature

- Branch: `feat/machinery-maintenance-parts-issue-linkage`
- Base branch: `feat/machinery-maintenance-labour-records`
- Test worktree: `/mnt/DATA/Documents/Operation management software project/.worktrees/machinery-maintenance-parts-issue-linkage-test-20261219`
- Latest implementation commit before validation documentation: `704086ff870058a2c74142a34abc71f44958e181`.
- Migration: `c84f1a7d9e20`; it depends on inventory/repair issue schema revision `8a6d3c2e9f41`.
- The feature links exact posted non-fuel inventory issue lines to maintenance events, records quantity issued rather than assumed consumption, preserves the inventory ledger as authoritative, and prevents duplicate attribution across maintenance, repair and fuel workflows.
- Validation command: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance -q`.
- Result: **14 passed, 227 deselected in 21.66s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`. The feature migration was applied successfully to the test database before validation.
- Focused attribution test: **1 passed, 240 deselected in 6.52s**.
- Draft PR: create against `feat/machinery-maintenance-labour-records`; keep open, draft and unmerged.

### Immediate next steps

1. Record the green result in the Progress Log and this checkpoint.
2. Create a draft PR targeting `feat/machinery-maintenance-labour-records`; keep it open and unmerged.
3. Continue to the next feature on a new branch stacked on `feat/machinery-maintenance-parts-issue-linkage`, without re-auditing this green module.

### Previous green checkpoint

- Branch: `feat/machinery-maintenance-labour-records`
- Base: `feat/machinery-maintenance-effective-meter-due-status`
- Focused command:
  `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_labour_entries_are_attributable_and_time_bounded -q`
- Result: **1 passed, 239 deselected in 6.49s**.
- Draft PR: [#174 — Add machinery maintenance labour records](https://github.com/SPETD-Ltd/camp-operations-manager/pull/174), open, draft and unmerged.
- Preceding due-status PR: [#173 — Effective-meter maintenance due-status projection](https://github.com/SPETD-Ltd/camp-operations-manager/pull/173), open, draft and unmerged.

### Recent completed stack

- #171: Machinery fuel issue meter-interval reporting.
- #172: Machinery maintenance plan event generation.
- #173: Effective-meter maintenance due-status projection.
- #174: Machinery maintenance labour records.

All stacked PRs remain unmerged until the January 2027 review and integration phase.
