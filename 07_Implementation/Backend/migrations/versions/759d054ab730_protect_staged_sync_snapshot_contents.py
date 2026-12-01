"""protect staged sync snapshot contents

Revision ID: 759d054ab730
Revises: 4789c1a1a320
Create Date: 2026-12-02

"""
from typing import Sequence, Union

from alembic import op


revision: str = "759d054ab730"
down_revision: Union[str, Sequence[str], None] = "4789c1a1a320"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
    CREATE FUNCTION prevent_sync_device_snapshot_item_update()
    RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        RAISE EXCEPTION 'Staged sync snapshot items are immutable.'
            USING ERRCODE = '55000';
    END;
    $$
    """)
    op.execute("""
    CREATE TRIGGER trg_sync_device_snapshot_item_immutable
    BEFORE UPDATE ON sync_device_snapshot_items
    FOR EACH ROW EXECUTE FUNCTION prevent_sync_device_snapshot_item_update()
    """)
    op.execute("""
    CREATE FUNCTION protect_sync_device_snapshot_manifest()
    RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF ROW(NEW.id, NEW.device_id, NEW.company_id, NEW.policy_epoch,
               NEW.policy_fingerprint, NEW.snapshot_revision, NEW.item_count,
               NEW.manifest_sha256, NEW.created_at, NEW.expires_at)
           IS DISTINCT FROM
           ROW(OLD.id, OLD.device_id, OLD.company_id, OLD.policy_epoch,
               OLD.policy_fingerprint, OLD.snapshot_revision, OLD.item_count,
               OLD.manifest_sha256, OLD.created_at, OLD.expires_at) THEN
            RAISE EXCEPTION 'Staged sync snapshot manifest fields are immutable.'
                USING ERRCODE = '55000';
        END IF;
        IF NEW.status IS DISTINCT FROM OLD.status
           AND NOT (OLD.status = 'ready' AND NEW.status IN
                    ('acknowledged', 'invalidated', 'expired')) THEN
            RAISE EXCEPTION 'Invalid staged sync snapshot status transition.'
                USING ERRCODE = '55000';
        END IF;
        IF NEW.acknowledged_at IS DISTINCT FROM OLD.acknowledged_at
           AND NOT (OLD.status = 'ready' AND NEW.status = 'acknowledged'
                    AND NEW.acknowledged_at IS NOT NULL) THEN
            RAISE EXCEPTION 'Snapshot acknowledgement timestamp is immutable.'
                USING ERRCODE = '55000';
        END IF;
        IF NEW.status = 'acknowledged' AND NEW.acknowledged_at IS NULL THEN
            RAISE EXCEPTION 'Acknowledged snapshots require an acknowledgement timestamp.'
                USING ERRCODE = '55000';
        END IF;
        RETURN NEW;
    END;
    $$
    """)
    op.execute("""
    CREATE TRIGGER trg_sync_device_snapshot_manifest_protected
    BEFORE UPDATE ON sync_device_snapshots
    FOR EACH ROW EXECUTE FUNCTION protect_sync_device_snapshot_manifest()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_sync_device_snapshot_manifest_protected ON sync_device_snapshots")
    op.execute("DROP FUNCTION IF EXISTS protect_sync_device_snapshot_manifest()")
    op.execute("DROP TRIGGER IF EXISTS trg_sync_device_snapshot_item_immutable ON sync_device_snapshot_items")
    op.execute("DROP FUNCTION IF EXISTS prevent_sync_device_snapshot_item_update()")
