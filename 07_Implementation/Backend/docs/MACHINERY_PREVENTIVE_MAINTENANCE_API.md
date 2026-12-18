# Machinery Preventive Maintenance API

**Status:** Initial implementation slice, subject to local validation.

## Purpose

This slice adds preventive maintenance planning on top of the machinery and equipment register. It supports reusable maintenance intervals scoped either to a machinery type or to one specific asset, then allows authorised users to schedule calendar- or meter-triggered maintenance occurrences.

## Routes

All routes are under `/api/v1/companies/{company_id}/machinery`.

| Method | Route | Permission |
|---|---|---|
| GET | `/maintenance-plans` | `machinery.read` |
| POST | `/maintenance-plans` | `machinery.manage` |
| GET | `/maintenance-events` | `machinery.read` |
| POST | `/assets/{asset_id}/maintenance-events` | `machinery.manage` |

## Rules

- A maintenance plan targets exactly one machinery type or one asset.
- Type and asset targets must be active and belong to the requested company.
- Plan codes are canonicalised to uppercase; interval values must be positive.
- Calendar-day intervals must be whole numbers. Operating-hour and distance intervals support decimal precision.
- Effective end dates cannot precede effective start dates.
- A scheduled occurrence must have at least one due trigger: a timezone-aware calendar due date or a nonnegative meter due value.
- Meter due values require a meter type, and the meter type must match the asset's machinery type.
- A linked plan must be active, effective on the current date, and applicable to the selected asset.
- Scheduling is limited to active machinery assets.
- Mutations are permission-gated and audited; reads and event lists are company-scoped.
- Existing maintenance tables are reused. No migration or sync-policy change is included; production sync remains disabled.

## Deliberate next steps

This slice establishes plans and scheduled occurrences. Later work will add lifecycle transitions (start, defer, complete, cancel), meter readings and automatic due/overdue evaluation, followed by inspections, breakdowns, defects and repair workflows.
