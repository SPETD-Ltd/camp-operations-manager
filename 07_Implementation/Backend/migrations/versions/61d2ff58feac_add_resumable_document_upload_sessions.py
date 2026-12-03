"""add resumable document upload sessions

Revision ID: 61d2ff58feac
Revises: d3c4b9e7a12f
Create Date: 2026-12-03 14:35:47.932667

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '61d2ff58feac'
down_revision: Union[str, Sequence[str], None] = 'd3c4b9e7a12f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Extend the version state machine with a non-downloadable quarantine state.
    op.drop_constraint(
        'ck_document_version_upload_status',
        'document_versions',
        type_='check',
    )
    op.create_check_constraint(
        'ck_document_version_upload_status',
        'document_versions',
        "upload_status IN ('pending_upload', 'uploading', 'quarantined', 'stored', 'verified', 'failed')",
    )

    op.create_table('document_upload_sessions',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('company_id', sa.Uuid(), nullable=False),
    sa.Column('document_id', sa.Uuid(), nullable=False),
    sa.Column('document_version_id', sa.Uuid(), nullable=False),
    sa.Column('created_by_user_id', sa.Uuid(), nullable=False),
    sa.Column('originating_device_id', sa.Uuid(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='open', nullable=False),
    sa.Column('expected_size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('expected_sha256', sa.String(length=64), nullable=True),
    sa.Column('max_chunk_size_bytes', sa.Integer(), nullable=False),
    sa.Column('received_size_bytes', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('next_chunk_number', sa.Integer(), server_default='0', nullable=False),
    sa.Column('quarantine_storage_key', sa.String(length=700), nullable=True),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('quarantined_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("expected_sha256 IS NULL OR (length(expected_sha256) = 64 AND expected_sha256 ~ '^[0-9a-f]{64}$')", name='ck_document_upload_session_expected_sha256'),
    sa.CheckConstraint('expires_at > created_at', name='ck_document_upload_session_expiry_after_creation'),
    sa.CheckConstraint("status NOT IN ('quarantined', 'verified') OR (quarantine_storage_key IS NOT NULL AND quarantined_at IS NOT NULL)", name='ck_document_upload_session_quarantine_metadata'),
    sa.CheckConstraint("quarantine_storage_key IS NULL OR (quarantine_storage_key <> '' AND quarantine_storage_key NOT LIKE '/%%' AND quarantine_storage_key !~ '(^|/)\\.\\.?(/|$)')", name='ck_document_upload_session_quarantine_key'),
    sa.CheckConstraint("status IN ('open', 'assembling', 'quarantined', 'verified', 'failed', 'expired')", name='ck_document_upload_session_status'),
    sa.CheckConstraint('expected_size_bytes > 0', name='ck_document_upload_session_expected_size'),
    sa.CheckConstraint('max_chunk_size_bytes > 0', name='ck_document_upload_session_chunk_size'),
    sa.CheckConstraint('next_chunk_number >= 0', name='ck_document_upload_session_next_chunk'),
    sa.CheckConstraint('received_size_bytes >= 0 AND received_size_bytes <= expected_size_bytes', name='ck_document_upload_session_received_size'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['created_by_user_id', 'company_id'], ['company_memberships.user_id', 'company_memberships.company_id'], name='fk_document_upload_session_creator_membership'),
    sa.ForeignKeyConstraint(['document_id', 'company_id'], ['documents.id', 'documents.company_id'], name='fk_document_upload_session_document_company'),
    sa.ForeignKeyConstraint(['document_version_id', 'company_id', 'document_id'], ['document_versions.id', 'document_versions.company_id', 'document_versions.document_id'], name='fk_document_upload_session_version_document'),
    sa.ForeignKeyConstraint(['originating_device_id', 'company_id'], ['sync_devices.id', 'sync_devices.company_id'], name='fk_document_upload_session_device_company'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('id', 'company_id', name='uq_document_upload_session_id_company'),
    sa.UniqueConstraint('company_id', 'quarantine_storage_key', name='uq_document_upload_session_quarantine_key')
    )
    op.create_index('ix_document_upload_session_expiry', 'document_upload_sessions', ['status', 'expires_at'], unique=False)
    op.create_index('uq_document_upload_session_active_version', 'document_upload_sessions', ['company_id', 'document_version_id'], unique=True, postgresql_where=sa.text("status IN ('open', 'assembling', 'quarantined')"))
    op.create_table('document_upload_chunks',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('company_id', sa.Uuid(), nullable=False),
    sa.Column('upload_session_id', sa.Uuid(), nullable=False),
    sa.Column('chunk_number', sa.Integer(), nullable=False),
    sa.Column('offset_bytes', sa.BigInteger(), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('sha256_checksum', sa.String(length=64), nullable=False),
    sa.Column('storage_key', sa.String(length=700), nullable=False),
    sa.Column('received_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("length(sha256_checksum) = 64 AND sha256_checksum ~ '^[0-9a-f]{64}$'", name='ck_document_upload_chunk_sha256'),
    sa.CheckConstraint("storage_key <> '' AND storage_key NOT LIKE '/%%' AND storage_key !~ '(^|/)\\.\\.?(/|$)'", name='ck_document_upload_chunk_storage_key'),
    sa.CheckConstraint('chunk_number >= 0', name='ck_document_upload_chunk_number'),
    sa.CheckConstraint('offset_bytes >= 0', name='ck_document_upload_chunk_offset'),
    sa.CheckConstraint('size_bytes > 0', name='ck_document_upload_chunk_size'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ),
    sa.ForeignKeyConstraint(['upload_session_id', 'company_id'], ['document_upload_sessions.id', 'document_upload_sessions.company_id'], name='fk_document_upload_chunk_session_company'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('company_id', 'upload_session_id', 'chunk_number', name='uq_document_upload_chunk_number'),
    sa.UniqueConstraint('company_id', 'upload_session_id', 'offset_bytes', name='uq_document_upload_chunk_offset'),
    sa.UniqueConstraint('company_id', 'storage_key', name='uq_document_upload_chunk_storage_key'),
    sa.UniqueConstraint('id', 'company_id', name='uq_document_upload_chunk_id_company')
    )
    op.create_index('ix_document_upload_chunk_session', 'document_upload_chunks', ['company_id', 'upload_session_id', 'chunk_number'], unique=False)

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

    op.execute("""
    CREATE TRIGGER trg_document_upload_chunk_insert_guard
    BEFORE INSERT ON document_upload_chunks
    FOR EACH ROW EXECUTE FUNCTION guard_document_upload_chunk_insert();
    """)
    op.execute("""
    CREATE TRIGGER trg_document_upload_chunk_immutable
    BEFORE UPDATE OR DELETE ON document_upload_chunks
    FOR EACH ROW EXECUTE FUNCTION guard_document_upload_chunk_immutable();
    """)
    op.execute("""
    CREATE TRIGGER trg_document_upload_session_update_guard
    BEFORE UPDATE ON document_upload_sessions
    FOR EACH ROW EXECUTE FUNCTION guard_document_upload_session_update();
    """)
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.execute("DROP TRIGGER IF EXISTS trg_document_upload_session_update_guard ON document_upload_sessions")
    op.execute("DROP TRIGGER IF EXISTS trg_document_upload_chunk_immutable ON document_upload_chunks")
    op.execute("DROP TRIGGER IF EXISTS trg_document_upload_chunk_insert_guard ON document_upload_chunks")
    op.execute("DROP FUNCTION IF EXISTS guard_document_upload_session_update()")
    op.execute("DROP FUNCTION IF EXISTS guard_document_upload_chunk_immutable()")
    op.execute("DROP FUNCTION IF EXISTS guard_document_upload_chunk_insert()")
    op.drop_index('ix_document_upload_chunk_session', table_name='document_upload_chunks')
    op.drop_table('document_upload_chunks')
    op.drop_index('uq_document_upload_session_active_version', table_name='document_upload_sessions', postgresql_where=sa.text("status IN ('open', 'assembling', 'quarantined')"))
    op.drop_index('ix_document_upload_session_expiry', table_name='document_upload_sessions')
    op.drop_table('document_upload_sessions')
    op.drop_constraint(
        'ck_document_version_upload_status',
        'document_versions',
        type_='check',
    )
    op.create_check_constraint(
        'ck_document_version_upload_status',
        'document_versions',
        "upload_status IN ('pending_upload', 'uploading', 'stored', 'verified', 'failed')",
    )
    # ### end Alembic commands ###
