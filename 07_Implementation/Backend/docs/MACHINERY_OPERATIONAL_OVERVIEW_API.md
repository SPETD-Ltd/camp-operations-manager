# Machinery Operational Overview API

## Endpoint

`GET /api/v1/companies/{company_id}/machinery/overview`

Requires `machinery.read` company permission.

### Query parameters

- `limit`: maximum rows per operational list, 1–100 (default 20).
- `due_within_days`: calendar window for scheduled maintenance due dates, 0–90 (default 14).

### Response

The response contains:

- `generated_at` and the selected maintenance due window.
- `summary`: active asset count; distinct assets with recorded operational restrictions; open breakdown, defect and repair counts; critical safety-related defect count; repairs awaiting parts; and maintenance due/overdue counts.
- `breakdowns`: recent unresolved breakdowns with asset identity, stop state and safety concern.
- `defects`: unresolved defects prioritised by severity.
- `repairs`: open work orders prioritised by urgency.
- `maintenance`: scheduled, due, overdue and in-progress maintenance occurrences that are due or approaching by date.
- `truncated`: per-list indicators that the configured row limit was reached.

### Interpretation notes

- The endpoint is a read model over existing authoritative records. It creates no new operational state and requires no migration.
- `assets_with_recorded_operational_restrictions` is based on unresolved defects marked operation-restricted and unresolved breakdowns marked machine-stopped. It is not a live telemetry or independently verified availability calculation.
- Maintenance due by operating hours or distance is evaluated against the latest matching meter reading. If no matching reading exists, the meter trigger cannot yet be evaluated.
- Each list is independently limited. A `truncated` value of true means more records exist than are shown.
- Production sync remains disabled; the endpoint reads only the local company database.


## Meter-triggered maintenance in the overview

The overview evaluates each open maintenance event against its latest recorded meter reading as well as its calendar due date. Meter-triggered work is included in the due/overdue summary and priority list even if the maintenance-events listing endpoint has not previously been called.

- A reading equal to the due threshold is **due**.
- A reading above the due threshold is **overdue**.
- A future deferral remains deferred until its deferral timestamp.
- Scheduled calendar work inside the requested due window remains visible.
- The overview returns the latest meter value used for the projection.

The projection is read-only. It does not rewrite maintenance event status or generate new maintenance occurrences.

## Current operator assignments

The overview also returns current operator appointments from the existing operator-assignment records:

- `summary.current_operator_assignments`: total appointments active at the overview generation timestamp.
- `active_operators`: limited current appointments with asset code/name, employee number/name, assignment type, optional supervisor employee ID and assignment start timestamp.
- `truncated.active_operators`: indicates that additional current appointments exist beyond the configured `limit`.

Only assignments whose start timestamp has been reached and whose end timestamp is absent or later than the overview generation timestamp are included. The list is read-only and does not infer availability from an operator appointment. It creates no new records, tables or migrations.
