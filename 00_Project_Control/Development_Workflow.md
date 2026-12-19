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

**State:** Machinery maintenance finding-to-defect linkage is implemented; focused local validation is pending.

### Most recently completed feature

- Branch: `feat/machinery-maintenance-execution-summary`
- Base: `feat/machinery-maintenance-parts-issue-linkage`
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_parts_issue_attribution_uses_posted_inventory_line -q` — **1 passed, 240 deselected in 5.92s**.
- Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#176 — Add machinery maintenance execution summary](https://github.com/SPETD-Ltd/camp-operations-manager/pull/176), targeting `feat/machinery-maintenance-parts-issue-linkage`; open, draft and unmerged.
- Progress Log records the implementation and exact local validation.

### Most recently completed feature

- Branch: `feat/machinery-maintenance-completion-findings`
- Base: `feat/machinery-maintenance-execution-summary`
- Validation: `./scripts/run_tests.sh tests/test_api.py -k machinery_maintenance_completion_findings_are_append_only_and_scoped -q` — **1 passed, 241 deselected in 9.36s**. Migration `a91d6f4c2e80` upgraded successfully; database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
- Draft PR: [#177 — Add machinery maintenance completion findings](https://github.com/SPETD-Ltd/camp-operations-manager/pull/177), targeting `feat/machinery-maintenance-execution-summary`; open, draft and unmerged.

### Current feature branch

- Branch: `feat/machinery-maintenance-finding-defect-linkage`
- Base: `feat/machinery-maintenance-completion-findings`
- Implementation: explicitly link a structured maintenance completion finding to an existing formal defect for the same company and machinery asset. No automatic defect creation or machinery readiness change.
- Migration: `b4e8c1d7a620`.
- Focused local validation: pending

### Immediate next steps

1. Run one focused guarded local API test for `machinery_maintenance_finding_can_link_only_same_asset_defects`.
2. After green validation, record the exact result and create a draft PR targeting `feat/machinery-maintenance-completion-findings`.
3. Continue to the next feature without re-auditing green modules.

### Previous green checkpoints

- [#175 — Add machinery maintenance parts issue linkage](https://github.com/SPETD-Ltd/camp-operations-manager/pull/175), open, draft and unmerged; **14 passed, 227 deselected in 21.66s**.
- [#174 — Add machinery maintenance labour records](https://github.com/SPETD-Ltd/camp-operations-manager/pull/174), open, draft and unmerged; **1 passed, 239 deselected in 6.49s**.
- [#173 — Effective-meter maintenance due-status projection](https://github.com/SPETD-Ltd/camp-operations-manager/pull/173), open, draft and unmerged.
- [#172 — Machinery maintenance plan event generation](https://github.com/SPETD-Ltd/camp-operations-manager/pull/172), open, draft and unmerged.

All stacked PRs remain unmerged until the January 2027 review and integration phase.