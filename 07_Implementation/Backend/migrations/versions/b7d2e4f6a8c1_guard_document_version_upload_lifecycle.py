"""Guard document version identity while permitting upload lifecycle transitions."""

from alembic import op


revision = "b7d2e4f6a8c1"
down_revision = "a9d3e7c1f5b2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_ao_document_versions_w "
        "ON document_versions"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_document_versions_append_only "
        "ON document_versions"
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION campops_guard_document_version_lifecycle()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION
                    'document_versions is protected history; DELETE is not permitted'
                    USING ERRCODE = 'check_violation';
            END IF;

            IF ROW(
                NEW.id,
                NEW.company_id,
                NEW.document_id,
                NEW.version_number,
                NEW.original_filename,
                NEW.captured_at,
                NEW.change_reason,
                NEW.created_by_user_id,
                NEW.created_at
            ) IS DISTINCT FROM ROW(
                OLD.id,
                OLD.company_id,
                OLD.document_id,
                OLD.version_number,
                OLD.original_filename,
                OLD.captured_at,
                OLD.change_reason,
                OLD.created_by_user_id,
                OLD.created_at
            ) THEN
                RAISE EXCEPTION
                    'document version identity and original metadata are immutable'
                    USING ERRCODE = 'check_violation';
            END IF;

            IF NEW.upload_status IS DISTINCT FROM OLD.upload_status
               AND NOT (
                    (OLD.upload_status = 'pending_upload'
                     AND NEW.upload_status IN ('uploading', 'failed'))
                 OR (OLD.upload_status = 'failed'
                     AND NEW.upload_status IN ('uploading', 'failed'))
                 OR (OLD.upload_status = 'uploading'
                     AND NEW.upload_status IN ('quarantined', 'failed'))
                 OR (OLD.upload_status = 'quarantined'
                     AND NEW.upload_status IN ('stored', 'verified', 'failed'))
                 OR (OLD.upload_status = 'stored'
                     AND NEW.upload_status IN ('verified', 'failed'))
               ) THEN
                RAISE EXCEPTION
                    'document version upload lifecycle transition is not permitted'
                    USING ERRCODE = 'check_violation';
            END IF;

            IF NEW.upload_status = 'quarantined'
               AND OLD.upload_status = 'uploading' THEN
                IF NEW.file_size_bytes IS NULL
                   OR NEW.sha256_checksum IS NULL
                   OR NEW.uploaded_at IS NULL
                   OR NEW.uploaded_by_user_id IS NULL THEN
                    RAISE EXCEPTION
                        'quarantined document versions require complete upload provenance'
                        USING ERRCODE = 'check_violation';
                END IF;
            ELSIF ROW(
                NEW.mime_type,
                NEW.file_size_bytes,
                NEW.sha256_checksum,
                NEW.uploaded_at,
                NEW.uploaded_by_user_id
            ) IS DISTINCT FROM ROW(
                OLD.mime_type,
                OLD.file_size_bytes,
                OLD.sha256_checksum,
                OLD.uploaded_at,
                OLD.uploaded_by_user_id
            ) THEN
                RAISE EXCEPTION
                    'document upload metadata may only be set during quarantine transition'
                    USING ERRCODE = 'check_violation';
            END IF;

            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_document_versions_lifecycle_guard
        BEFORE UPDATE OR DELETE ON document_versions
        FOR EACH ROW
        EXECUTE FUNCTION campops_guard_document_version_lifecycle()
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_document_versions_lifecycle_guard "
        "ON document_versions"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_ao_document_versions_w "
        "ON document_versions"
    )
    op.execute("DROP FUNCTION IF EXISTS campops_guard_document_version_lifecycle()")
    op.execute(
        """
        CREATE TRIGGER trg_ao_document_versions_w
        BEFORE UPDATE OR DELETE ON document_versions
        FOR EACH STATEMENT
        EXECUTE FUNCTION campops_reject_append_only_history_mutation()
        """
    )
