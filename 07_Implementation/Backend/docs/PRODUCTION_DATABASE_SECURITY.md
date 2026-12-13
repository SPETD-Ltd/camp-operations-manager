# Production PostgreSQL Role Separation

## Roles

- `campops_owner`: owns objects created by Alembic and runs migrations.
- `campops_app`: used by the running application; it must not own application tables.

Neither role should be a superuser or have database/role creation privileges.

## Initial production setup

1. Create the production database using the database administrator.
2. Connect to that database as its administrator.
3. Run `scripts/production_database_roles.sql`.
4. Set each role's password interactively with psql:

   \password campops_owner
   \password campops_app

5. Configure the application environment with `DB_USER=campops_app` and
   `DB_PASSWORD` set to the application role's password.
6. Set `APP_ENV=production`. Alembic refuses to run without both migration credentials.
7. In the migration environment, additionally configure
   `MIGRATION_DB_USER=campops_owner` and `MIGRATION_DB_PASSWORD`.
8. Run Alembic migrations using that migration environment.
9. Run the access-control catalogue seeder using the application environment
   (`PYTHONPATH=. python scripts/seed_access_control.py`). This creates newly
   introduced permission records and applies only the explicitly documented
   compatibility grants; it does not overwrite customised company roles.
10. Run `scripts/production_database_roles.sql` again as the administrator.
    This applies permissions to tables and sequences created by migrations,
    including the append-only sync, operational review and document scan-attempt histories.
11. The second execution of the role script performs these checks automatically and aborts on a privilege or ownership violation. It verifies that `campops_app` can SELECT and INSERT, but cannot UPDATE, DELETE or TRUNCATE the audit, sync, attendance-review, overtime-review or document-scan histories; it also verifies that the app role is not privileged, does not inherit `campops_owner`, owns none of those tables and cannot CREATE in schema `public`.

## Operational rules

- Never put migration-owner credentials in the application runtime environment.
- Keep production secrets in the deployment secret manager or protected
  environment configuration, not in source control.
- Run schema migrations as `campops_owner`, never as `campops_app`.
- Re-run the permission script after migrations that create new database objects.
- Verify ownership and effective privileges during deployment.
- This setup is for a fresh production database. Do not use it as an automatic
  ownership-transfer procedure for an existing database.
- Local development can continue using the existing single-role `.env`.
