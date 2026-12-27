"""Make retired emergency landing-zone records immutable."""

from alembic import op

revision = "c9a4e2d7b610"
down_revision = "b7e4c9a2d610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_safety_landing_zone_retired_record_mutation()
        RETURNS trigger AS $$
        BEGIN
            IF OLD.verification_status = 'retired' THEN
                RAISE EXCEPTION
                    'Retired emergency landing-zone records are immutable.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_landing_zone_retired_record_immutable';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_landing_zone_retired_record_immutable
        BEFORE UPDATE ON safety_emergency_landing_zones
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_landing_zone_retired_record_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_landing_zone_retired_record_immutable "
        "ON safety_emergency_landing_zones"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS prevent_safety_landing_zone_retired_record_mutation()"
    )
