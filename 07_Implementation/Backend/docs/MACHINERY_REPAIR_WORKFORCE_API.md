# Machinery Repair Workforce API

The workshop API supports employee assignments and repair progress history without introducing a separate supervisor role.

## Mechanic assignments

- `POST /api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments` assigns an active company employee to an open repair.
- `GET /api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments` returns assignment history. Use `active_only=true` for current assignments.
- `POST /api/v1/companies/{company_id}/machinery/repairs/{repair_id}/assignments/{assignment_id}/end` records the end timestamp.
- Multiple mechanics may be assigned to one repair. A mechanic cannot have duplicate active assignments to the same repair.
- Assignment timestamps must include a timezone. End time cannot precede assignment time.
- Closed repairs cannot receive new assignments.

## Progress history

- `GET /api/v1/companies/{company_id}/machinery/repairs/{repair_id}/progress` returns append-only progress events in chronological order.
- Supports `limit` (1–200, default 100) and `offset` pagination.
- Existing repair transition operations continue to record employee-attributed status history.

## Permissions and boundaries

- Read endpoints require `machinery.read`; assignment and unassignment require `machinery.manage`.
- All records are company-scoped and assignment actions are audited.
- This slice records workforce responsibility and assignment periods. It does not calculate payroll, charge-out rates or certified labour cost.
- Uses existing tables; no migration or sync-policy changes. Production sync remains disabled.
