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
        'document_scan_attempts',
        'employee_authorisation_events',
        'employee_competency_assessments',
        'employee_experience_events',
        'employee_qualification_events',
        'machinery_lifecycle_events',
        'machinery_location_events',
        'machinery_maintenance_labour_entries',
        'machinery_meter_readings',
        'machinery_repair_progress_events',
        'machinery_operational_status_events',
        'operational_task_assignment_history',
        'operational_task_status_history',
        'project_priority_history',
        'project_status_history',
        'training_participation_events',
        'training_programme_events',
        'employment_status_events',
        'machinery_breakdown_lifecycle_events',
        'machinery_repair_assignment_events',
        'machinery_repair_labour_approval_events',
        'machinery_defect_lifecycle_events',
        'machinery_defect_assignment_events',
        'safety_incident_events',
        'safety_incident_findings',
        'safety_incident_finding_reviews',
        'safety_incident_finding_supersessions',
        'safety_incident_investigation_conclusions',
        'safety_incident_action_verifications',
        'safety_incident_action_progress_updates',
        'safety_incident_action_assignment_events',
        'safety_incident_action_due_date_revisions',
        'safety_incident_closure_reviews',
        'safety_hazard_risk_assessment_events',
        'safety_hazard_assignment_events',
        'machinery_maintenance_verifications',
        'machinery_maintenance_findings',
        'machinery_repair_part_dispositions',
        'machinery_repair_labour_entries',
        'project_management_decisions',
        'reference_data_item_versions',
        'machinery_inspection_checklist_templates',
        'machinery_meter_reading_corrections',
        'machinery_external_service_records',
        'safety_emergency_evacuation_arrangement_supersessions',
        'safety_emergency_response_procedure_supersessions',
        'inventory_reorder_alert_events',
        'inventory_tool_events',
        'inventory_tool_missing_investigation_notes',
        'operational_task_progress_updates',
        'safety_emergency_landing_zone_verification_events',
        'safety_emergency_evacuation_arrangement_verification_events',
        'safety_emergency_instruction_events'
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
$;

-- Document-version identity is immutable, but the upload pipeline needs a
-- narrowly-scoped lifecycle update. The database trigger validates every
-- transition; the runtime role cannot update original version metadata.
DO $
BEGIN
    IF to_regclass('public.document_versions') IS NOT NULL THEN
        REVOKE UPDATE, DELETE, TRUNCATE
            ON TABLE public.document_versions FROM PUBLIC, campops_app;
        GRANT UPDATE (
            mime_type,
            file_size_bytes,
            sha256_checksum,
            upload_status,
            uploaded_at,
            uploaded_by_user_id
        ) ON TABLE public.document_versions TO campops_app;
    END IF;
END
$;

-- Draft operational-plan revisions remain editable, but TRUNCATE is never
-- permitted; submitted content and deletion are guarded by database triggers.
DO $$
BEGIN
    IF to_regclass('public.operational_plan_revisions') IS NOT NULL THEN
        REVOKE TRUNCATE ON TABLE public.operational_plan_revisions FROM PUBLIC, campops_app;
    END IF;
END
$$;
