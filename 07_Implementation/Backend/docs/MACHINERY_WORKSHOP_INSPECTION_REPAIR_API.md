# Machinery inspections, defects, breakdowns and repair API

All routes are under `/api/v1/companies/{company_id}/machinery`. Read operations require `machinery.read`; writes require `machinery.manage`. Every operation is company-scoped and write operations are audited.

## Inspections

- `POST /inspection-checklist-templates`
- `GET /inspection-checklist-templates?include_inactive=false`
- `POST /assets/{asset_id}/inspections`
- `GET /assets/{asset_id}/inspections`

Inspection records capture inspector, inspection type, timezone-aware inspection time, machine condition, readiness outcome, optional project/location context, findings and restrictions. A `ready_with_restrictions` outcome requires explicit restrictions.

Company-managed checklist templates are scoped to exactly one machinery category or machinery type and one inspection type. Creating a template with an existing template code creates the next immutable version and deactivates the previous version; the code cannot be reused for a different scope or inspection type. Listing defaults to active versions and can include inactive historical versions.

An inspection may reference an active applicable template instead of submitting manual checklist results. Template items are copied into the inspection as `not_checked` evidence, and the inspection stores the template ID and version alongside the item/label snapshot. Later template versions do not rewrite historical inspection evidence. Template writes require `machinery.manage`; listing requires `machinery.read`.

## Breakdowns

- `POST /assets/{asset_id}/breakdowns`
- `GET /assets/{asset_id}/breakdowns`

Breakdown reports preserve the original field report, reporter, time, location, symptoms, whether the machine stopped, safety concern, operational impact and initial response. A repair work order may reference the breakdown; creating that work order moves the breakdown to `repair_created`.

## Defects

- `POST /assets/{asset_id}/defects`
- `GET /assets/{asset_id}/defects`

Defects may originate from an inspection, breakdown or direct observation. Each record captures category, severity, safety relevance, operation restriction, description, immediate action and optional assigned employee. Critical safety-related defects must restrict operation. Defect records remain as history after repair.

## Repair work orders

- `POST /assets/{asset_id}/repairs`
- `GET /assets/{asset_id}/repairs`
- `POST /repairs/{repair_id}/transition`

A repair work order can link one breakdown and multiple defects from the same asset. Creating a repair marks linked defects `repair_planned`. Repair transitions are checked against the permitted lifecycle and append a progress event with employee, timestamp and notes. Time spent is accumulated when supplied. Diagnosis, work performed, external assistance, test results and readiness evidence are retained.

Supported transitions:
- `reported` → `assessed` or `cancelled`
- `assessed` → `awaiting_parts`, `awaiting_external_assistance`, `in_progress` or `cancelled`
- `awaiting_parts` / `awaiting_external_assistance` → `in_progress`, the other waiting state, or `cancelled`
- `in_progress` → waiting state, `testing`, `completed` or `cancelled`
- `testing` → `in_progress`, `completed` or `cancelled`
- `completed` → `returned_to_service`

Completion requires a readiness outcome. Returning to service requires a ready or ready-with-restrictions outcome and records the responsible employee and timestamp. Linked defects move to `in_repair` when work starts and to `resolved` when the asset is returned to service. A linked breakdown is also marked resolved with the return-to-service time and transition notes.

All employee references are validated against active employees in the same company. Cross-asset, cross-company and invalid lifecycle references are rejected. Existing database tables are reused; this slice adds no migration and makes no sync-policy changes. Production sync remains disabled.


## Repair return-to-service inspection gate

A repair cannot be returned to service until a `post_repair` inspection for the same asset has been recorded strictly after the latest repair completion event and no later than the proposed release time. The latest qualifying inspection must have a `ready` or `ready_with_restrictions` outcome, contain no failed checklist item, and be performed by an active company employee other than the employee who recorded that repair completion. This reuses the existing inspection record and checklist evidence; it does not create a duplicate inspection or close-out ledger.


## Defect resolution after repair handover

Defects linked to a repair remain in `in_repair` when the repair is returned to service. They are resolved only after the receiving employee acknowledges handover. Where a defect is linked to multiple repair work orders, all linked repairs must be terminal and every returned-to-service repair must have its own handover acknowledgement before the defect is resolved. Resolution is recorded in the existing defect lifecycle event ledger with the receiving employee and acknowledgement timestamp.


## Defect assignment lifecycle guard

The assignment endpoint `POST /defects/{defect_id}/assignment` supports initial assignment, reassignment and unassignment while a defect remains operationally active. Assignment changes are rejected with HTTP 409 once a defect is `accepted_risk` or `closed`. A defect in `resolved` status may still be reassigned if it is subsequently reopened through the lifecycle transition to `in_repair`; the guard follows the explicit accepted-risk and closed states rather than preventing legitimate corrective work.


## Defect lifecycle event chronology

Defect lifecycle transitions must be recorded strictly later than the latest existing lifecycle event for that defect. The API rejects backdated or equal-timestamp transitions with HTTP 409, preserving a single chronological sequence for assessment, repair planning, accepted-risk decisions, resolution and closure. The original report timestamp remains the lower boundary. Assignment history remains a separate event stream.


## Defect closure and active repair work orders

A defect cannot transition to `closed` while any linked repair work order remains active. This applies to both resolved and formally accepted-risk defects. The repair must first reach a terminal disposition (returned to service, cancelled or superseded), preventing defect closure from hiding unfinished workshop work.


## Safety-related accepted-risk defect closeout

A safety-related defect accepted as risk may be closed only while a current formal operational restriction still applies to the same machine at the recorded closure time. If the restriction has expired or been cleared, closure is rejected until a current restriction is established. Non-safety accepted-risk defects are unaffected.


## Defect resolution evidence

A standalone transition to `resolved` requires nonblank notes describing the corrective action or resolution evidence. The API rejects empty or whitespace-only notes with HTTP 422 before changing defect state or appending a lifecycle event. Defects resolved through the linked repair and handover workflow continue to use that workflow's recorded evidence.


## Defect risk acceptance

Transitions to `accepted_risk` require nonblank rationale in the lifecycle event notes. For safety-related defects, the existing formal operational restriction requirements also apply. The rationale is retained in the append-only defect lifecycle history and exposed as the defect's resolution/risk notes.
