# Machinery Project Allocation and Physical Location API

This slice adds project allocation and physical-location history for registered machinery assets. It reuses the existing `MachineryProjectAssignment`, `MachineryLocationEvent`, `Project`, and `ProjectLocation` records. It introduces no database tables or migrations.

All routes are company-scoped and require the corresponding machinery permission.

## Project assignments

- `POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/project-assignments`
  - Requires `machinery.manage`.
  - Body: `project_id`, timezone-aware `start_at`, optional `purpose` and `notes`.
  - Only active machinery assets and active, non-closed projects can receive an assignment.
  - Prevents overlapping assignments for the same asset, including an existing open assignment.
  - Records the assigning user and an audit event.
- `GET /api/v1/companies/{company_id}/machinery/assets/{asset_id}/project-assignments`
  - Requires `machinery.read`.
  - Returns the assignment active at the current time by default.
  - Set `include_history=true` to return the full assignment history.
  - Optional timezone-aware `as_of` selects the point in time for the default active-assignment view.
- `POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/project-assignments/{assignment_id}/end`
  - Requires `machinery.manage`.
  - Body: timezone-aware `end_at`, strictly later than `start_at`.
  - Assignments are ended rather than deleted.

## Physical location history

- `POST /api/v1/companies/{company_id}/machinery/assets/{asset_id}/location-events`
  - Requires `machinery.manage`.
  - Body includes `event_type`, timezone-aware `effective_at`, `reason`, and either a registered `to_location_id` or an `external_location_name`.
  - Arrival and transfer events require a registered active company location. Departure and external-service events require an external location name.
  - The previous destination is recorded automatically as `from_location_id`.
  - Events must be strictly later than the previous event. The endpoint rejects backdated or duplicate-order changes rather than rewriting history.
  - Records the actor and an audit event.
- `GET /api/v1/companies/{company_id}/machinery/assets/{asset_id}/location-events`
  - Requires `machinery.read`.
  - Returns newest events first, with bounded `limit` and `offset` pagination.

Project locations are managed through the existing Project Locations API. No duplicate camp/site or location catalogue is introduced. The existing `Site` relationship on `ProjectLocation` remains the camp/operating-site scope.

## Boundaries

This feature does not allocate operators, calculate machine utilisation, change maintenance schedules, create inventory movements, or alter production sync policy. All history remains append-only.
