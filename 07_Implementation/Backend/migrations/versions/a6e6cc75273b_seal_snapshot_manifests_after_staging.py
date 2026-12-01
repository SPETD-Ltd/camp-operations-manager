"""seal snapshot manifests after staging

Revision ID: a6e6cc75273b
Revises: 20f776a8fabb
Create Date: 2026-12-02

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a6e6cc75273b"
down_revision: Union[str, Sequence[str], None] = "20f776a8fabb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


PARENT_TRIGGER_FUNCTION = """
CREATE OR REPLACE FUNCTION protect_sync_device_snapshot_manifest()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status <> 'building' OR NEW.acknowledged_at IS NOT NULL THEN
            RAISE EXCEPTION 'New sync snapshots must begin in building state.'
                USING ERRCODE = '55000';
        END IF;
        RETURN NEW;
    END IF;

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
       AND NOT (
           (OLD.status = 'building' AND NEW.status = 'ready')
           OR (OLD.status = 'ready' AND NEW.status IN
               ('acknowledged', 'invalidated', 'expired'))
       ) THEN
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
"""

ITEM_TRIGGER_FUNCTION = """
CREATE OR REPLACE FUNCTION prevent_sync_device_snapshot_item_update()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    parent_status text;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT status INTO parent_status
        FROM sync_device_snapshots
        WHERE id = NEW.snapshot_id
          AND device_id = NEW.device_id
          AND company_id = NEW.company_id
        FOR SHARE;
        IF parent_status IS DISTINCT FROM 'building' THEN
            RAISE EXCEPTION 'Snapshot items can only be inserted while the manifest is building.'
                USING ERRCODE = '55000';
        END IF;
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'Staged sync snapshot items are immutable.'
        USING ERRCODE = '55000';
END;
$$
"""


def upgrade() -> None:
    op.drop_constraint(
        "ck_sync_device_snapshot_status",
        "sync_device_snapshots",
        type_="check",
    )
    op.create_check_constraint(
        "ck_sync_device_snapshot_status",
        "sync_device_snapshots",
        "status IN ('building', 'ready', 'acknowledged', 'invalidated', 'expired')",
    )
    op.alter_column(
        "sync_device_snapshots",
        "status",
        existing_type=sa.String(length=20),
        server_default="building",
    )

    op.execute(
        "DROP TRIGGER IF EXISTS trg_sync_device_snapshot_manifest_protected "
        "ON sync_device_snapshots"
    )
    op.execute("DROP TRIGGER IF EXISTS trg_sync_device_snapshot_item_immutable ON sync_device_snapshot_items")
    op.execute(PARENT_TRIGGER_FUNCTION)
    op.execute(ITEM_TRIGGER_FUNCTION)
    op.execute("""
        CREATE TRIGGER trg_sync_device_snapshot_manifest_protected
        BEFORE INSERT OR UPDATE ON sync_device_snapshots
        FOR EACH ROW EXECUTE FUNCTION protect_sync_device_snapshot_manifest()
    """)
    op.execute("""
        CREATE TRIGGER trg_sync_device_snapshot_item_immutable
        BEFORE INSERT OR UPDATE ON sync_device_snapshot_items
        FOR EACH ROW EXECUTE FUNCTION prevent_sync_device_snapshot_item_update()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_sync_device_snapshot_manifest_protected ON sync_device_snapshots")
    op.execute("DROP TRIGGER IF EXISTS trg_sync_device_snapshot_item_immutable ON sync_device_snapshot_items")
    op.execute("""
        CREATE OR REPLACE FUNCTION protect_sync_device_snapshot_manifest()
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
        CREATE OR REPLACE FUNCTION prevent_sync_device_snapshot_item_update()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Staged sync snapshot items are immutable.'
                USING ERRCODE = '55000';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_sync_device_snapshot_manifest_protected
        BEFORE UPDATE ON sync_device_snapshots
        FOR EACH ROW EXECUTE FUNCTION protect_sync_device_snapshot_manifest()
    """)
    op.execute("""
        CREATE TRIGGER trg_sync_device_snapshot_item_immutable
        BEFORE UPDATE ON sync_device_snapshot_items
        FOR EACH ROW EXECUTE FUNCTION prevent_sync_device_snapshot_item_update()
    """)
    op.alter_column(
        "sync_device_snapshots",
        "status",
        existing_type=sa.String(length=20),
        server_default="ready",
    )
    op.drop_constraint(
        "ck_sync_device_snapshot_status",
        "sync_device_snapshots",
        type_="check",
    )
    op.create_check_constraint(
        "ck_sync_device_snapshot_status",
        "sync_device_snapshots",
        "status IN ('ready', 'acknowledged', 'invalidated', 'expired')",
    )
