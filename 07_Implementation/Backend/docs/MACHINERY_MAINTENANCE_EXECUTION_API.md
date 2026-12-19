# Machinery Maintenance Execution API

## Purpose

Provides controlled execution workflows for scheduled machinery maintenance occurrences, building on the preventive maintenance planning API.

## Endpoints

- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/labour-entries` records append-only employee labour against a started maintenance event.
- `GET /companies/{company_id}/machinery/maintenance-events/{event_id}/labour-entries` returns event labour history, optionally filtered by employee and paginated.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/parts-issues` attributes a posted inventory issue line to a maintenance event.
- `GET /companies/{company_id}/machinery/maintenance-events/{event_id}/parts-issues` returns the event's attributed stock issue lines with bounded pagination.

- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/start` records a timezone-aware start timestamp. Scheduled, due, overdue and deferred events may be started.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/defer` records a future deferral timestamp and mandatory reason for work that has not started.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/complete` records completion time, performing employee, optional service meter reading, next due date and/or next meter threshold, reference and notes.
- `POST /companies/{company_id}/machinery/maintenance-events/{event_id}/cancel` cancels an unstarted event.
- `POST /companies/{company_id}/machinery/assets/{asset_id}/meter-readings` records an append-only manual, telematics or service-report meter observation.\n- `GET /companies/{company_id}/machinery/assets/{asset_id}/meter-readings` lists the asset's recorded meter history.\n- `GET /companies/{company_id}/machinery/maintenance-events` projects due state from calendar and latest compatible meter readings.

## Integrity and permissions

All mutations require `machinery.manage`; reads require `machinery.read`. Event rows are locked during state transitions. Completion requires an in-progress event, a company employee as performer, completion after start, and a next due date or meter threshold. A completion meter value is checked against the latest same-type reading and recorded as an append-only `service_report` meter observation in the same transaction. Next meter thresholds must exceed the performed reading. All mutations create audit events. Labour entries require a company employee, a timezone-aware work timestamp within the maintenance event's start/completion window, and a duration between 1 and 1,440 minutes. Entries are append-only; recording them does not create payroll costs or alter the event's completion state. Maintenance parts attribution requires a posted non-fuel inventory issue line, preserves the exact stock issue, item, location, recipient and project references, and prevents one issue line from being attributed to multiple machinery records. The reported quantity is the quantity issued, not measured consumption; returns remain governed by the inventory return workflow.

The labour-entry table is introduced by an additive migration. No sync-policy changes are introduced; production sync remains disabled.

## Current boundaries

Due status is projected at read time without mutating stored workflow state: an event is due when its calendar or meter threshold is reached, and overdue when the calendar deadline has passed or the meter reading exceeds its threshold. Deferred events remain deferred until their deferral time. Inspection, defect and repair records remain separate from preventive maintenance execution. Maintenance labour is recorded against the maintenance event and does not create a repair work order. Meter readings are append-only and cannot move backwards in value or recorded time.
