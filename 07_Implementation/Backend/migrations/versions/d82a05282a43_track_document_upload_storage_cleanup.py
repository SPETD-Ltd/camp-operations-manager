"""Track document upload storage cleanup

Revision ID: d82a05282a43
Revises: 131e2d142ca6
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d82a05282a43"
down_revision: Union[str, Sequence[str], None] = "131e2d142ca6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "document_upload_chunks",
        sa.Column("storage_deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "document_upload_sessions",
        sa.Column(
            "quarantine_cleanup_completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_chunk_immutable()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    DECLARE
        parent_status text;
    BEGIN
        IF OLD.storage_deleted_at IS NOT NULL
           OR NEW.storage_deleted_at IS NULL
           OR (to_jsonb(NEW) - 'storage_deleted_at')
              IS DISTINCT FROM
              (to_jsonb(OLD) - 'storage_deleted_at') THEN
            RAISE EXCEPTION 'Document upload chunk receipts are immutable except for one-way storage cleanup marking';
        END IF;

        SELECT status
          INTO parent_status
          FROM document_upload_sessions
         WHERE id = OLD.upload_session_id
           AND company_id = OLD.company_id
         FOR SHARE;

        IF NOT FOUND
           OR parent_status NOT IN ('quarantined', 'verified', 'failed', 'expired') THEN
            RAISE EXCEPTION 'Staged storage can only be marked deleted after upload completion or failure';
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
        IF NEW.quarantine_cleanup_completed_at
           IS DISTINCT FROM OLD.quarantine_cleanup_completed_at THEN
            IF OLD.quarantine_cleanup_completed_at IS NOT NULL
               OR NEW.quarantine_cleanup_completed_at IS NULL
               OR NEW.status NOT IN ('failed', 'expired') THEN
                RAISE EXCEPTION 'Quarantine cleanup can only be marked once for failed or expired sessions';
            END IF;
        END IF;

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


def downgrade() -> None:
    op.execute("""
    CREATE OR REPLACE FUNCTION guard_document_upload_chunk_immutable()
    RETURNS trigger
    LANGUAGE plpgsql
    AS $$
    BEGIN
        RAISE EXCEPTION 'Document upload chunk receipts are immutable';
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

    op.drop_column(
        "document_upload_sessions", "quarantine_cleanup_completed_at"
    )
    op.drop_column("document_upload_chunks", "storage_deleted_at")
