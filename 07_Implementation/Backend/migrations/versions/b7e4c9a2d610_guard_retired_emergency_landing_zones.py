"""Prevent retired emergency landing zones from being reactivated."""

from alembic import op

revision = "b7e4c9a2d610"
down_revision = "a6d9c2e4f180"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_safety_landing_zone_retirement_reactivation()
        RETURNS trigger AS $$
        BEGIN
            IF OLD.verification_status = 'retired'
               AND NEW.verification_status <> 'retired' THEN
                RAISE EXCEPTION
                    'Retired emergency landing zones cannot be reactivated.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_landing_zone_retirement_terminal';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_landing_zone_retirement_terminal
        BEFORE UPDATE OF verification_status ON safety_emergency_landing_zones
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_landing_zone_retirement_reactivation();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_safety_landing_zone_retirement_terminal ON safety_emergency_landing_zones")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_landing_zone_retirement_reactivation()")
