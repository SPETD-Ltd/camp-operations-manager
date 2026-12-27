"""Prevent deletion of retired emergency landing-zone records."""

from alembic import op

revision = "d4e8a2c6f190"
down_revision = "c9a4e2d7b610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_safety_landing_zone_retired_record_deletion()
        RETURNS trigger AS $$
        BEGIN
            IF OLD.verification_status = 'retired' THEN
                RAISE EXCEPTION
                    'Retired emergency landing-zone records cannot be deleted.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_landing_zone_retired_record_delete';
            END IF;
            RETURN OLD;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_landing_zone_retired_record_delete
        BEFORE DELETE ON safety_emergency_landing_zones
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_landing_zone_retired_record_deletion();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_landing_zone_retired_record_delete "
        "ON safety_emergency_landing_zones"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS prevent_safety_landing_zone_retired_record_deletion()"
    )
