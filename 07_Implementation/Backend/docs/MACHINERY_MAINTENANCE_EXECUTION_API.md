# Machinery Maintenance Execution API

## Purpose

Provides controlled execution workflows for scheduled machinery maintenance occurrences, building on the preventive maintenance planning API.

## Endpoints

- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/start` records a timezone-aware start timestamp. Scheduled, due, overdue and deferred events may be started.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/defer` records a future deferral timestamp and mandatory reason for work that has not started.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/complete` records completion time, performing employee, optional service meter reading, next due date and/or next meter threshold, reference and notes.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/cancel` cancels an unstarted event.
- `POST /companies/{company_id}/machinery/assets/{asset_id}/meter-readings` records an append-only manual, telematics or service-report meter observation.\n- `GET /companies/{company_id}/machinery/assets/{asset_id}/meter-readings` lists the asset's recorded meter history.\n- `GET /companies/{company_id}/machinery/maintenance-events` projects due state from calendar and latest compatible meter readings.

## Integrity and permissions

All mutations require `machinery.manage`; meter history requires `machinery.read`. Event rows are locked during state transitions. Completion requires an in-progress event, a company employee as performer, completion after start, and a next due date or meter threshold. A completion meter value is checked against the latest same-type reading and recorded as an append-only `service_report` meter observation in the same transaction. Next meter thresholds must exceed the performed reading. All mutations create audit events.

No migration or sync-policy changes are introduced. Production sync remains disabled.

## Current boundaries

Due status is projected at read time without mutating stored workflow state: an event is due when its calendar or meter threshold is reached, and overdue when the calendar deadline has passed or the meter reading exceeds its threshold. Deferred events remain deferred until their deferral time. Inspections, defects and repair workflows remain separate future slices. Meter readings are append-only and cannot move backwards in value or recorded time.
