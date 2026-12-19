 

## 2026-12-20 — Machinery repair completion test-evidence requirement

**Status:** Implemented and locally validated.

- Repair transitions to `completed` now require nonblank recorded test results in addition to the existing readiness outcome requirement. This prevents a repair from being marked complete without documenting the testing performed.
- Added API regression coverage proving completion without test results is rejected with HTTP 422 and completion with recorded results succeeds.
- No database migration or schema change was required.
- Branch: `feat/machinery-repair-clearance-safety-controls`; base: `feat/machinery-breakdown-repair-linkage`.
- **Validation:** `./scripts/run_tests.sh tests/test_api.py -k machinery_repair_completion_requires_recorded_test_results -q` — **1 passed, 247 deselected in 9.46s**. Database safety check passed for `camp_operations_test` / `campops_test` on `127.0.0.1:5433`.
