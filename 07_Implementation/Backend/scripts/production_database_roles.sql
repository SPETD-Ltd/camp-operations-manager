-- Production PostgreSQL role separation.
-- Run as a database administrator while connected to the application database.
-- Run once before initial migrations and again after migrations to apply grants
-- to newly-created objects. Set passwords separately with psql's \\password.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'campops_owner') THEN
        CREATE ROLE campops_owner LOGIN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'campops_app') THEN
        CREATE ROLE campops_app LOGIN;
    END IF;
END
$$;

ALTER ROLE campops_owner NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
ALTER ROLE campops_app NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

REVOKE campops_owner FROM campops_app;

DO $$
BEGIN
    EXECUTE format(
        'GRANT CONNECT ON DATABASE %I TO campops_owner, campops_app',
        current_database()
    );
END
$$;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO campops_owner;
GRANT USAGE ON SCHEMA public TO campops_app;
REVOKE CREATE ON SCHEMA public FROM campops_app;

-- Existing objects.
GRANT SELECT, INSERT, UPDATE, DELETE
    ON ALL TABLES IN SCHEMA public TO campops_app;

GRANT USAGE, SELECT
    ON ALL SEQUENCES IN SCHEMA public TO campops_app;

-- Future objects created by the migration owner.
ALTER DEFAULT PRIVILEGES FOR ROLE campops_owner IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO campops_app;

ALTER DEFAULT PRIVILEGES FOR ROLE campops_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO campops_app;

-- The application may read and append audit events, never rewrite or erase them.
DO $$
BEGIN
    IF to_regclass('public.audit_logs') IS NOT NULL THEN
        REVOKE ALL PRIVILEGES ON TABLE public.audit_logs FROM PUBLIC;
        REVOKE ALL PRIVILEGES ON TABLE public.audit_logs FROM campops_app;
        GRANT SELECT, INSERT ON TABLE public.audit_logs TO campops_app;
    END IF;
END
$$;

-- Operational review histories and the synchronisation outbox are append-only.
-- Revoke mutation privileges as defence in depth; database triggers enforce the
-- same rule even if a broader grant is accidentally reintroduced later.
DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'sync_outbox_events',
        'attendance_review_events',
        'overtime_review_events',
        'document_scan_attempts'
    ] LOOP
        IF to_regclass('public.' || table_name) IS NOT NULL THEN
            EXECUTE format(
                'REVOKE UPDATE, DELETE, TRUNCATE ON TABLE public.%I FROM PUBLIC, campops_app',
                table_name
            );
            EXECUTE format(
                'GRANT SELECT, INSERT ON TABLE public.%I TO campops_app',
                table_name
            );
        END IF;
    END LOOP;
END
$$;

-- Fail immediately if effective privileges or ownership undermine the
-- append-only boundary. Missing tables are skipped on the documented
-- pre-migration invocation; the post-migration invocation verifies all of them.
DO $$
DECLARE
    protected_table text;
    table_reference text;
    privilege_name text;
    schema_installed boolean;
BEGIN
    IF EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname IN ('campops_owner', 'campops_app')
          AND (
              rolsuper OR rolcreatedb OR rolcreaterole
              OR rolreplication OR rolbypassrls
          )
    ) THEN
        RAISE EXCEPTION
            'campops_owner and campops_app must not have superuser, database/role creation, replication, or BYPASSRLS privileges';
    END IF;

    IF pg_has_role('campops_app', 'campops_owner', 'MEMBER') THEN
        RAISE EXCEPTION
            'campops_app must not inherit membership in campops_owner';
    END IF;

    IF has_schema_privilege('campops_app', 'public', 'CREATE') THEN
        RAISE EXCEPTION
            'campops_app must not have CREATE privilege on schema public';
    END IF;

    schema_installed := to_regclass('public.companies') IS NOT NULL;

    FOREACH protected_table IN ARRAY ARRAY[
        'audit_logs',
        'sync_outbox_events',
        'attendance_review_events',
        'overtime_review_events',
        'document_scan_attempts'
    ] LOOP
        table_reference := format('public.%I', protected_table);

        IF to_regclass(table_reference) IS NULL THEN
            IF schema_installed THEN
                RAISE EXCEPTION
                    'expected protected table % is missing after migrations',
                    table_reference;
            END IF;
            CONTINUE;
        END IF;

        IF EXISTS (
            SELECT 1
            FROM pg_class
            WHERE oid = to_regclass(table_reference)
              AND pg_get_userbyid(relowner) = 'campops_app'
        ) THEN
            RAISE EXCEPTION
                'campops_app must not own protected table %', table_reference;
        END IF;

        IF NOT has_table_privilege('campops_app', table_reference, 'SELECT')
           OR NOT has_table_privilege('campops_app', table_reference, 'INSERT') THEN
            RAISE EXCEPTION
                'campops_app must retain SELECT and INSERT on %', table_reference;
        END IF;

        FOREACH privilege_name IN ARRAY ARRAY['UPDATE', 'DELETE', 'TRUNCATE'] LOOP
            IF has_table_privilege(
                'campops_app',
                table_reference,
                privilege_name
            ) THEN
                RAISE EXCEPTION
                    'campops_app still has % privilege on %',
                    privilege_name,
                    table_reference;
            END IF;
        END LOOP;
    END LOOP;
END
$$;
