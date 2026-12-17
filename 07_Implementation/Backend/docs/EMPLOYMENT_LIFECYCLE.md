# Employment lifecycle API

## Purpose

An employee record is a permanent identity. It is not, by itself, proof of current employment. Each continuous period of employment is represented by an `employment_periods` row, and every commencement, rehire or separation decision is recorded in the append-only `employment_status_events` table.

Initial hiring remains part of `POST /api/v1/employees/onboard`. It creates the employee identity, first active employment period, initial assignment and commencement event in one transaction.

## Formal separation

`POST /api/v1/employees/{employee_id}/employment-periods/close` accepts:

- `status`: `resigned`, `dismissed` or `deceased`.
- `effective_date`: the final employment date.
- `reason`: a required, trimmed explanation.

The operation requires company-wide `employment.manage` and `assignments.manage` permissions. The new permission is added to the central access-control catalogue and the system Company Administrator template. Existing customised company roles are not silently expanded; an authorised administrator must grant the new permission deliberately.

The operation locks the employee, active employment period and assignment rows. It refuses to proceed when a future assignment exists, an assignment already extends beyond the proposed end date, or attendance/overtime history records work after the proposed end date. It then closes the active period and all open assignments, marks the employee inactive, appends the status event, and records audit/outbox changes in one database transaction.

A future effective separation date is not accepted by this immediate-close endpoint. A future-dated assignment must be resolved first rather than silently deleted or rewritten.

## Rehire

`POST /api/v1/employees/{employee_id}/rehire` accepts a new start date and a new assignment (site and position are required; department, project and notes are optional).

Rehire is allowed only when the employee's latest employment period ended with resignation. The new period must start after the previous end date. Dismissed and deceased employees cannot be rehired. Existing assignment history that overlaps the new start date blocks the operation.

The employee identity is reused. A new employment period, new assignment and append-only `rehired` event are created atomically. The employee becomes active again only as part of this transaction.

## Bypass protection

The older employee deactivate/reactivate endpoints remain available only for identity-only records with no employment-period history. Once any employment history exists, neither endpoint can change the employee's active state. Formal separation and rehire must use the lifecycle endpoints.

## Replica boundary

The employee and employment-assignment outbox contracts publish safe active-state and assignment-date changes. The dedicated `employment_period` and `employment_status_event` contracts also publish reason-free, actor-free status facts to authorised GM desktop replicas. The employment-history read permission and separate per-entity delivery gates are both required. Android delivery and inbound writes remain disabled.

## Verification

The API tests cover separation, assignment closure, future-assignment rejection, dedicated permission enforcement, generic activation/deactivation bypass protection, resignation-based rehire, the dismissal/death rehire prohibition, and reason-free employment-history reads with separate permission enforcement. Run them only after applying the current Alembic heads to the isolated backend test database.


## Read-only employment history

`GET /api/v1/employees/{employee_id}/employment-history` returns a bounded list of employment periods and status events, ordered newest first. It requires the separate company-wide `employment.history.read` permission; ordinary `employees.read` access does not grant access to HR lifecycle history.

The history projection deliberately omits free-text separation reasons and actor user IDs. Those details remain in protected central HR/audit records and are not exposed by this summary endpoint. Pagination uses `limit` (1–200, default 100) and `offset`. Periods and events are independently bounded by the same page values. This endpoint is read-only and emits no sync events.


## GM replica employment history

The GM replica registry includes `employment_period` and append-only `employment_status_event` projections. They require their own delivery gates plus the company-wide `employment.history.read` permission. Projections include dates and status facts only; free-text reasons, actor user IDs and other HR narrative are excluded. Onboarding, separation and rehire append their period/event outbox changes in the same database transaction as the underlying employment mutation. Android delivery and inbound writes remain disabled.
