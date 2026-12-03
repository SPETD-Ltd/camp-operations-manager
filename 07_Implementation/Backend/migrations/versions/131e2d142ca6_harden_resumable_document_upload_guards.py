"""harden resumable document upload guards

Revision ID: 131e2d142ca6
Revises: 61d2ff58feac
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "131e2d142ca6"
down_revision: Union[str, Sequence[str], None] = "61d2ff58feac"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_document_upload_session_complete_before_assembly",
        "document_upload_sessions",
        "status NOT IN ('assembling', 'quarantined', 'verified') "
        "OR received_size_bytes = expected_size_bytes",
    )

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_chunk_insert()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        session_status text;
        session_received bigint;
        session_next_chunk integer;
        session_max_chunk integer;
        session_expected bigint;
        session_expires_at timestamptz;
    BEGIN
        SELECT status, received_size_bytes, next_chunk_number,
               max_chunk_size_bytes, expected_size_bytes, expires_at
          INTO session_status, session_received, session_next_chunk,
               session_max_chunk, session_expected, session_expires_at
          FROM document_upload_sessions
         WHERE id = NEW.upload_session_id
           AND company_id = NEW.company_id
         FOR UPDATE;

        IF NOT FOUND OR session_status <> 'open' THEN
            RAISE EXCEPTION 'Upload chunks can only be added to an open session';
        END IF;
        IF clock_timestamp() >= session_expires_at THEN
            RAISE EXCEPTION 'Upload session has expired';
        END IF;
        IF NEW.chunk_number <> session_next_chunk
           OR NEW.offset_bytes <> session_received THEN
            RAISE EXCEPTION 'Upload chunks must be sequential and contiguous';
        END IF;
        IF NEW.size_bytes > session_max_chunk
           OR session_received + NEW.size_bytes > session_expected THEN
            RAISE EXCEPTION 'Upload chunk exceeds session limits';
        END IF;
        IF session_received + NEW.size_bytes < session_expected
           AND NEW.size_bytes <> session_max_chunk THEN
            RAISE EXCEPTION 'Non-final upload chunks must use the configured chunk size';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_session_update()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        chunk_size bigint;
    BEGIN
        IF NEW.id IS DISTINCT FROM OLD.id
           OR NEW.company_id IS DISTINCT FROM OLD.company_id
           OR NEW.document_id IS DISTINCT FROM OLD.document_id
           OR NEW.document_version_id IS DISTINCT FROM OLD.document_version_id
           OR NEW.created_by_user_id IS DISTINCT FROM OLD.created_by_user_id
           OR NEW.originating_device_id IS DISTINCT FROM OLD.originating_device_id
           OR NEW.expected_size_bytes IS DISTINCT FROM OLD.expected_size_bytes
           OR NEW.expected_sha256 IS DISTINCT FROM OLD.expected_sha256
           OR NEW.max_chunk_size_bytes IS DISTINCT FROM OLD.max_chunk_size_bytes
           OR NEW.expires_at IS DISTINCT FROM OLD.expires_at
           OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
            RAISE EXCEPTION 'Upload session identity and limits are immutable';
        END IF;

        IF NEW.received_size_bytes < OLD.received_size_bytes
           OR NEW.next_chunk_number < OLD.next_chunk_number THEN
            RAISE EXCEPTION 'Upload session progress cannot move backwards';
        END IF;

        IF NEW.received_size_bytes IS DISTINCT FROM OLD.received_size_bytes
           OR NEW.next_chunk_number IS DISTINCT FROM OLD.next_chunk_number THEN
            IF OLD.status <> 'open' OR NEW.status <> 'open'
               OR NEW.next_chunk_number <> OLD.next_chunk_number + 1 THEN
                RAISE EXCEPTION 'Upload progress can advance by one chunk only while open';
            END IF;
            IF clock_timestamp() >= OLD.expires_at THEN
                RAISE EXCEPTION 'Expired upload sessions cannot advance';
            END IF;

            SELECT size_bytes
              INTO chunk_size
              FROM document_upload_chunks
             WHERE company_id = OLD.company_id
               AND upload_session_id = OLD.id
               AND chunk_number = OLD.next_chunk_number;

            IF NOT FOUND
               OR NEW.received_size_bytes <> OLD.received_size_bytes + chunk_size THEN
                RAISE EXCEPTION 'Upload progress must match the inserted chunk receipt';
            END IF;
        END IF;

        IF NEW.status IS DISTINCT FROM OLD.status THEN
            IF NOT (
                (OLD.status = 'open' AND NEW.status IN ('assembling', 'failed', 'expired'))
                OR (OLD.status = 'assembling' AND NEW.status IN ('quarantined', 'failed'))
                OR (OLD.status = 'quarantined' AND NEW.status IN ('verified', 'failed'))
            ) THEN
                RAISE EXCEPTION 'Invalid document upload session state transition';
            END IF;

            IF OLD.status = 'open' AND NEW.status = 'assembling' THEN
                IF clock_timestamp() >= OLD.expires_at THEN
                    RAISE EXCEPTION 'Expired upload sessions cannot be assembled';
                END IF;
                IF NEW.received_size_bytes <> NEW.expected_size_bytes
                   OR NEW.next_chunk_number <= 0 THEN
                    RAISE EXCEPTION 'An upload must be complete before assembly';
                END IF;
            END IF;
        END IF;

        IF NEW.quarantine_storage_key IS DISTINCT FROM OLD.quarantine_storage_key
           OR NEW.quarantined_at IS DISTINCT FROM OLD.quarantined_at THEN
            IF OLD.status <> 'assembling'
               OR NEW.status <> 'quarantined'
               OR OLD.quarantine_storage_key IS NOT NULL
               OR NEW.quarantine_storage_key IS NULL
               OR OLD.quarantined_at IS NOT NULL
               OR NEW.quarantined_at IS NULL THEN
                RAISE EXCEPTION 'Quarantine metadata can only be sealed once';
            END IF;
        END IF;

        RETURN NEW;
    END;
    $$;
    """)

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_session_delete()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        RAISE EXCEPTION 'Document upload session receipts cannot be deleted';
    END;
    $$;
    """)

    op.execute("""
    CREATE TRIGGER trg_document_upload_session_delete_guard
    BEFORE DELETE ON document_upload_sessions
    FOR EACH ROW EXECUTE FUNCTION guard_document_upload_session_delete();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_document_upload_session_delete_guard "
        "ON document_upload_sessions"
    )
    op.execute("DROP FUNCTION IF EXISTS guard_document_upload_session_delete()")

    op.drop_constraint(
        "ck_document_upload_session_complete_before_assembly",
        "document_upload_sessions",
        type_="check",
    )

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_chunk_insert()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        session_status text;
        session_received bigint;
        session_next_chunk integer;
        session_max_chunk integer;
        session_expected bigint;
    BEGIN
        SELECT status, received_size_bytes, next_chunk_number,
               max_chunk_size_bytes, expected_size_bytes
          INTO session_status, session_received, session_next_chunk,
               session_max_chunk, session_expected
          FROM document_upload_sessions
         WHERE id = NEW.upload_session_id
           AND company_id = NEW.company_id
         FOR UPDATE;

        IF NOT FOUND OR session_status <> 'open' THEN
            RAISE EXCEPTION 'Upload chunks can only be added to an open session';
        END IF;
        IF NEW.chunk_number <> session_next_chunk
           OR NEW.offset_bytes <> session_received THEN
            RAISE EXCEPTION 'Upload chunks must be sequential and contiguous';
        END IF;
        IF NEW.size_bytes > session_max_chunk
           OR session_received + NEW.size_bytes > session_expected THEN
            RAISE EXCEPTION 'Upload chunk exceeds session limits';
        END IF;
        RETURN NEW;
    END;
    $$;
    """)

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_session_update()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        chunk_size bigint;
    BEGIN
        IF NEW.id IS DISTINCT FROM OLD.id
           OR NEW.company_id IS DISTINCT FROM OLD.company_id
           OR NEW.document_id IS DISTINCT FROM OLD.document_id
           OR NEW.document_version_id IS DISTINCT FROM OLD.document_version_id
           OR NEW.created_by_user_id IS DISTINCT FROM OLD.created_by_user_id
           OR NEW.originating_device_id IS DISTINCT FROM OLD.originating_device_id
           OR NEW.expected_size_bytes IS DISTINCT FROM OLD.expected_size_bytes
           OR NEW.expected_sha256 IS DISTINCT FROM OLD.expected_sha256
           OR NEW.max_chunk_size_bytes IS DISTINCT FROM OLD.max_chunk_size_bytes
           OR NEW.expires_at IS DISTINCT FROM OLD.expires_at
           OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
            RAISE EXCEPTION 'Upload session identity and limits are immutable';
        END IF;

        IF NEW.received_size_bytes < OLD.received_size_bytes
           OR NEW.next_chunk_number < OLD.next_chunk_number THEN
            RAISE EXCEPTION 'Upload session progress cannot move backwards';
        END IF;

        IF NEW.status IS DISTINCT FROM OLD.status THEN
            IF NOT (
                (OLD.status = 'open' AND NEW.status IN ('assembling', 'failed', 'expired'))
                OR (OLD.status = 'assembling' AND NEW.status IN ('quarantined', 'failed'))
                OR (OLD.status = 'quarantined' AND NEW.status IN ('verified', 'failed'))
            ) THEN
                RAISE EXCEPTION 'Invalid document upload session state transition';
            END IF;
        END IF;

        IF NEW.received_size_bytes IS DISTINCT FROM OLD.received_size_bytes
           OR NEW.next_chunk_number IS DISTINCT FROM OLD.next_chunk_number THEN
            IF OLD.status <> 'open' OR NEW.status <> 'open'
               OR NEW.next_chunk_number <> OLD.next_chunk_number + 1 THEN
                RAISE EXCEPTION 'Upload progress can advance by one chunk only while open';
            END IF;

            SELECT size_bytes
              INTO chunk_size
              FROM document_upload_chunks
             WHERE company_id = OLD.company_id
               AND upload_session_id = OLD.id
               AND chunk_number = OLD.next_chunk_number;

            IF NOT FOUND
               OR NEW.received_size_bytes <> OLD.received_size_bytes + chunk_size THEN
                RAISE EXCEPTION 'Upload progress must match the inserted chunk receipt';
            END IF;
        END IF;

        IF NEW.quarantine_storage_key IS DISTINCT FROM OLD.quarantine_storage_key
           OR NEW.quarantined_at IS DISTINCT FROM OLD.quarantined_at THEN
            IF OLD.status <> 'assembling'
               OR NEW.status <> 'quarantined'
               OR OLD.quarantine_storage_key IS NOT NULL
               OR NEW.quarantine_storage_key IS NULL
               OR OLD.quarantined_at IS NOT NULL
               OR NEW.quarantined_at IS NULL THEN
                RAISE EXCEPTION 'Quarantine metadata can only be sealed once';
            END IF;
        END IF;

        RETURN NEW;
    END;
    $$;
    """)
