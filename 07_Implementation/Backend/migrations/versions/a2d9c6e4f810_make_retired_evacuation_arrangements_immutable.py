"""Make retired emergency evacuation arrangements immutable."""

from alembic import op

revision = "a2d9c6e4f810"
down_revision = "f3a9c6d2e810"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_safety_evacuation_arrangement_retired_record_mutation()
        RETURNS trigger AS $$
        BEGIN
            IF OLD.verification_status = 'retired' THEN
                RAISE EXCEPTION
                    'Retired emergency evacuation arrangements cannot be changed or deleted.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_evacuation_arrangement_retired_immutable';
            END IF;
            IF TG_OP = 'DELETE' THEN
                RETURN OLD;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_evacuation_arrangement_retired_immutable
        BEFORE UPDATE OR DELETE ON safety_emergency_evacuation_arrangements
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_evacuation_arrangement_retired_record_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_evacuation_arrangement_retired_immutable "
        "ON safety_emergency_evacuation_arrangements"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS prevent_safety_evacuation_arrangement_retired_record_mutation()"
    )
