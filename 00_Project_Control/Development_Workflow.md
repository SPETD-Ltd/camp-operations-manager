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

**State:** Machinery maintenance execution summary is complete and locally validated. The next feature is ready to begin.

### Most recently completed feature

- Branch: `feat/machinery-maintenance-parts-issue-linkage`
- Base branch: `feat/machinery-maintenance-labour-records`
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance -q` — **14 passed, 227 deselected in 21.66s**.
- Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`; migration `c84f1a7d9e20` was applied successfully before validation.
- Focused attribution test: **1 passed, 240 deselected in 6.52s**.
- Progress Log updated with the implementation and validation details.
- Draft PR: [#175 — Add machinery maintenance parts issue linkage](https://github.com/SPETD-Ltd/camp-operations-manager/pull/175), targeting `feat/machinery-maintenance-labour-records`; open, draft and unmerged.

### Current feature branch

- Branch: `feat/machinery-maintenance-execution-summary`
- Base: `feat/machinery-maintenance-parts-issue-linkage`
- Worktree to create: `/mnt/DATA/Documents/Operation management software project/.worktrees/machinery-maintenance-execution-summary-test-20261219`
- Feature direction: add a read-only maintenance-event execution summary combining recorded labour and linked parts issues. Preserve source records as authoritative; report labour duration and parts issued by item/unit without inventing consumption, valuation or payroll cost.
- Implementation: read-only event execution summary groups recorded labour by employee and parts by item/unit; source records remain authoritative. No cost, consumption, stock movement, migration or sync-policy inference.
- Focused local validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 240 deselected in 5.92s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: pending creation, targeting `feat/machinery-maintenance-parts-issue-linkage`.

### Immediate next steps

1. Create a draft PR targeting `feat/machinery-maintenance-parts-issue-linkage`; keep it open and unmerged.
2. Continue to the next feature without re-auditing green modules.

### Previous green checkpoints

- [#174 — Add machinery maintenance labour records](https://github.com/SPETD-Ltd/camp-operations-manager/pull/174), open, draft and unmerged; **1 passed, 239 deselected in 6.49s**.
- [#173 — Effective-meter maintenance due-status projection](https://github.com/SPETD-Ltd/camp-operations-manager/pull/173), open, draft and unmerged.
- [#172 — Machinery maintenance plan event generation](https://github.com/SPETD-Ltd/camp-operations-manager/pull/172), open, draft and unmerged.

All stacked PRs remain unmerged until the January 2027 review and integration phase.
