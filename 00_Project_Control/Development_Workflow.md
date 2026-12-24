# Camp Operations Manager Development Workflow

## Purpose

This document is the standing operating procedure for developing the Camp Operations Manager. It is intended to carry the agreed workflow across conversations. When a new chat starts, use this document together with the repository's progress records and current GitHub branches and pull requests to recover the current position.

## Current phase: Development first (through December 2026)

The priority is to build new functionality and move the project forward. Auditing is deliberately deferred until January 2027.

1. **Develop first.** Continue implementing planned functionality. Do not spend the current development phase auditing completed modules.
2. **Work sequentially on GitHub.** Inspect the repository and carry out code changes directly through GitHub on one feature branch at a time. Keep each feature on its own branch, based on the appropriate preceding feature branch.
3. **Work independently and quietly.** Carry implementation, documentation, progress-log updates, and commits forward without unnecessary user interruptions or status messages.
4. **Request meaningful local tests.** When an implementation reaches a meaningful test milestone, provide the user with the necessary local test command. Do not request tests after every tiny change or run broad checks without a concrete reason.
5. **Green means move on.** When the requested local test passes:
   - Update relevant project documentation and the progress log.
   - Commit the completed work and push/update its feature branch.
   - Create a draft pull request against the appropriate preceding feature branch.
   - Leave the pull request open and unmerged.
   - Proceed to the next planned feature.
6. **Handle failures and continue.** If a requested test fails, investigate and fix the issue, then request another focused test when needed. Do not treat a failed test as permission to start a broad audit.
7. **Do not revisit green work unnecessarily.** Do not reopen, audit, or retest a completed feature merely because a new conversation has started. Revisit it only when a genuine dependency, regression, integration issue, or specific failure requires it.
8. **Minimise user input and eliminate between-test commentary.** The user has delegated technical development to ChatGPT and does not need or want explanations of SQL engineering, Python implementation details, or routine development decisions. Such explanations are not useful to the user and create unnecessary manual input and reading overhead. Do not send progress narration, implementation summaries, technical explanations, or conversational filler between test milestones. The normal interaction must be strictly:
   - Provide one meaningful, focused local test command when the implementation is ready.
   - Wait for the user to paste the test result.
   - If green, silently continue to the next module/feature, complete the implementation, and provide the next focused test command. Do not send an intervening explanation or ask for approval.
   - If red, investigate and fix the failure directly, then provide only the focused rerun command, with a brief explanation only if the user must make a decision or take a specific action.
   - Interrupt this sequence only for a genuine blocker, a material product/business decision that requires the user's input, or a meaningful test request.
   The user should not have to repeat this instruction in future conversations. This rule applies to every new chat and takes precedence over any general tendency to explain work or provide status updates.
9. **Separate GitHub development from local testing.** Repository inspection, code editing, migrations, documentation, progress-log updates, commits, pushes, and pull-request work happen directly on GitHub. The user's laptop is used to run the requested focused tests with the guarded local test runners and return the results. GitHub Actions free allowance is exhausted: do not run, dispatch, re-run, request, or otherwise attempt tests or CI workflows on GitHub. Do not use GitHub Actions as a verification step, and do not ask the user to inspect or report GitHub workflow results. Treat Actions allowance failures as expected and irrelevant to feature acceptance. Avoid unnecessary actions that trigger workflow runs or notification emails.
10. **Do not merge during this phase.** Keep feature pull requests as drafts, open and unmerged.

## Delegated development authority and client handoff boundary

The user has delegated the technical development process to ChatGPT until the project reaches the client-side implementation stage involving printable forms and operational dashboards.

Within the established product scope, architecture decisions, data-model boundaries, safety constraints and recorded business decisions, ChatGPT may independently:
- Select and sequence the next backend/database feature from the project control documents and verified dependencies.
- Design and implement migrations, models, services, APIs, permissions, database safeguards and focused regression coverage.
- Create and use feature branches directly on GitHub. Do not create local repository copies, detached worktrees, or duplicate development checkouts. The GitHub repository is the single development workspace.
- Update technical documentation, the database completion tracker and the progress log.
- Commit and push completed implementation and validation records, and create stacked draft pull requests against the correct preceding feature branch.
- Continue to the next feature after a green local test without asking for permission or sending unnecessary progress messages.

The user runs the requested guarded local tests and supplies their results. A green focused test is the acceptance checkpoint for that feature during this development phase. Do not audit, reopen or retest green work merely for reassurance. Fix genuine failures and regressions when they arise.

This delegation does not authorise changing agreed product boundaries, inventing unresolved business rules, destructive production-data changes, enabling unfinished production sync/client capabilities, or merging draft pull requests. Ask the user only when a material product decision or genuine blocker cannot be resolved from the existing records.

Continue backend and database development until the work reaches the client implementation stage for printable forms and dashboards. Stop at that handoff point and obtain the user's direction before beginning that client-facing phase.

## January 2027 phase: Independent audit and hardening

In January 2027, change from development-first mode to the planned audit and hardening phase. The GitHub repository remains the authoritative development workspace; use the user's laptop for any required local verification. Desktop Commander is not a prerequisite for this phase.

1. Arrange independent audits using Grok and Claude, using the GitHub repository for inspection and the user's laptop for necessary local testing.
2. Review the findings and identify actionable defects, risks, inconsistencies, and missing safeguards.
3. ChatGPT implements the agreed fixes and hardening work, rather than merely producing audit commentary.
4. Run the relevant tests, resolve failures, and update documentation and progress records as changes are completed.
5. Keep the user informed when decisions or meaningful test input are required, while still avoiding unnecessary interruptions.

## Final integration phase: Reconcile and merge into main

Only after the audit findings have been addressed and the hardening work is verified should the accumulated development be integrated into `main`.

1. Review the accumulated feature branches and draft pull requests, including their dependency order and intended base branches.
2. Reconcile the branch/PR structure into a coherent integration sequence. Do not assume that every feature branch can be merged independently or directly into `main`.
3. Resolve conflicts and dependent changes carefully, preserving the intended feature history and avoiding accidental loss or duplication of work.
4. Run appropriate tests as integration proceeds. A feature's earlier green focused test does not replace verification of the integrated result.
5. Merge completed, audited, and verified work into `main` in a controlled sequence.
6. Perform final verification of `main`, update project documentation and progress records, and confirm that the repository is in a coherent state before resuming ordinary feature development.

## New-conversation continuity

### When to start a new chat

ChatGPT is responsible for recognising when the current conversation is becoming too long or its usable context is getting close to exhaustion. Do not wait until context is lost, instructions are forgotten, or the user has to reconstruct the project state.

1. Do not start a new chat after every feature or test. Continue the normal development cycle while the conversation has sufficient context.
2. When context is getting low, finish the current meaningful milestone first where practical. Prefer to reach a green focused test, update the relevant documentation and progress log, commit and push, and create the stacked draft PR before handing over. Do not rush or skip required work merely to reach a chat boundary.
3. If a meaningful milestone cannot be completed before context becomes unreliable, stop at the safest point and record the exact in-progress state. Never leave the user guessing whether a change was applied, committed, pushed, tested, or still pending.
4. Once the handover point is reached, tell the user plainly that a new chat should be started. Provide a concise, ready-to-carry-forward checkpoint containing the repository and branch, base branch/PR, worktree path, latest commit, migration state if relevant, exact latest test command and result, outstanding changes, and the single next action. Do not add a lengthy technical explanation.
5. Do not begin another feature after deciding that a new chat is needed. Leave the project at the documented handover point for the next conversation.
6. If the user starts a new chat before ChatGPT has prompted them, recover the state from this workflow, the progress records, and GitHub. Do not assume the previous conversation ended cleanly.

### Required actions at the beginning of every new chat

1. Read this workflow and treat it as the standing procedure unless the user explicitly changes it.
2. Check the project progress log and relevant project-control records.
3. Inspect the current GitHub branches, commits, and open draft pull requests to establish the latest completed feature and the next unfinished task.
4. Recover and verify the exact active GitHub feature branch, its base branch/PR, latest commit, test status, and any unfinished changes before continuing. Do not create replacement branches or local copies when the existing branch is the correct continuation point.
5. Continue from the latest unfinished work directly on GitHub. The user's laptop is used only to check out/update the relevant branch as needed and run the requested guarded focused tests; do not ask the user to create or maintain extra worktrees or project copies. Do not restart from an earlier feature or repeat completed tests.
6. If the current position cannot be established reliably, ask one concise question rather than guessing or starting an audit.

## Change control

This document is the durable repository reference for the agreed workflow. Update it when the user explicitly changes the process or when the project moves into a new phase. Do not silently change the workflow or treat the January audit/integration phase as active before the user is ready to begin it.
