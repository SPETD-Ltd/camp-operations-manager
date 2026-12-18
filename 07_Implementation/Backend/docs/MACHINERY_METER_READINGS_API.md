# Machinery Meter Reading API

## Record a reading
`POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings`

Fields: `meter_type` (`hour_meter`, `odometer`, `other`), non-negative `reading_value`, `unit`, timezone-aware `reading_at`, `source` (`manual`, `telematics`, `service_report`, `import`) and optional notes.

- Hour meters use `hours`; odometers use `km`.
- Meter type must match the registered machinery type. Types configured with no meter cannot accept readings.
- Readings are append-only. Duplicate timestamps and values inconsistent with earlier or later observations are rejected, including backdated entries.
- Requires `machinery.manage`; successful records are audited.

## Read history
`GET /api/v1/companies/{company_id}/machinery/assets/{asset_id}/meter-readings`

Optional `meter_type`, `limit` (1–200, default 100), and `offset`. Results are newest first. Requires `machinery.read`.

This API records observations only. It does not infer machine activity or automatically close maintenance events.
