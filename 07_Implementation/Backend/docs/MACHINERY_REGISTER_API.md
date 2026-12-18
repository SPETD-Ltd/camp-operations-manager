# Machinery and Equipment Register API

**Status:** Initial implementation slice, subject to local validation.

## Scope

This API exposes the existing machinery register foundation to authorised company users. It does not create a second equipment identity system and does not replace the reusable-tool custody ledger in Inventory.

The register currently supports:

- Company-owned machinery categories.
- Machinery and equipment type definitions linked to a category.
- Permanent asset registration linked to a machinery type.
- Company-scoped asset listing and filtering by type or lifecycle status.
- Append-only lifecycle events for activation, retirement, disposal, sale and loss.
- Audit events for category/type creation, asset registration and lifecycle changes.

## API routes

All routes are under `/api/v1/companies/{company_id}/machinery`.

| Method | Route | Permission |
|---|---|---|
| GET | `/categories` | `machinery.read` |
| POST | `/categories` | `machinery.manage` |
| GET | `/types` | `machinery.read` |
| POST | `/types` | `machinery.manage` |
| GET | `/assets` | `machinery.read` |
| POST | `/assets` | `machinery.manage` |
| GET | `/assets/{asset_id}/lifecycle-events` | `machinery.read` |
| POST | `/assets/{asset_id}/lifecycle-events` | `machinery.manage` |

## Behaviour and boundaries

- Every query is constrained by the supplied company ID.
- A machinery type can only reference an active category in the same company.
- An asset can only reference an active machinery type in the same company.
- Category, type and asset codes are canonicalised to uppercase.
- Asset manufacture year and acquisition/commissioning dates are validated before persistence.
- Asset codes are unique within a company. Non-empty serial and registration numbers retain their company-level uniqueness constraints.
- Lifecycle changes lock the asset row, update the current status and append the corresponding immutable-history record in one transaction.
- Lifecycle event timestamps must move forward relative to the previous event for that asset.
- Mutations are permission-gated and audited.
- This slice does not yet implement maintenance plans, inspections, defects, breakdowns, repairs, operator assignments, project assignments, location history or meter readings.
- No database migration or sync-policy change is included. Production sync remains disabled.

## Local validation

Run the focused machinery API tests from the Backend directory using the dedicated test database configuration:

```bash
./scripts/run_tests.sh tests/test_api.py -k machinery -q
```

The full backend API suite should be run at the next substantial machinery-module milestone.
