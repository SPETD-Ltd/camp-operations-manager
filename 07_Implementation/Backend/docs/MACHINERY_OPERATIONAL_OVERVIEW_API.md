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
- Maintenance due by operating hours or distance remains visible when its event status is already `due` or `overdue`. Scheduled meter-based events cannot be predicted without a current matching meter reading.
- Each list is independently limited. A `truncated` value of true means more records exist than are shown.
- Production sync remains disabled; the endpoint reads only the local company database.
