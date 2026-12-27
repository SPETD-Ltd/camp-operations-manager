"""Enforce evacuation arrangement supersession integrity at the database layer."""

from alembic import op

revision = "d9e4a7c2f610"
down_revision = "c4f9a2d7e610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION validate_safety_evac_arrangement_supersession_insert()
        RETURNS trigger AS $$
        DECLARE
            prior_status text;
            prior_type text;
            replacement_status text;
            replacement_type text;
            replacement_verified_at timestamptz;
        BEGIN
            SELECT verification_status, arrangement_type
              INTO prior_status, prior_type
              FROM safety_emergency_evacuation_arrangements
             WHERE id = NEW.superseded_arrangement_id
               AND company_id = NEW.company_id
             FOR UPDATE;

            IF NOT FOUND OR prior_status <> 'retired' THEN
                RAISE EXCEPTION 'The superseded arrangement must already be retired.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_evac_supersession_prior_retired';
            END IF;

            SELECT verification_status, arrangement_type, verified_at
              INTO replacement_status, replacement_type, replacement_verified_at
              FROM safety_emergency_evacuation_arrangements
             WHERE id = NEW.replacement_arrangement_id
               AND company_id = NEW.company_id
             FOR UPDATE;

            IF NOT FOUND OR replacement_status <> 'verified' THEN
                RAISE EXCEPTION 'The replacement arrangement must be verified.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_evac_supersession_replacement_verified';
            END IF;

            IF prior_type <> replacement_type THEN
                RAISE EXCEPTION 'Supersession arrangements must have the same type.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_evac_supersession_matching_type';
            END IF;

            IF replacement_verified_at IS NULL
               OR replacement_verified_at > NEW.superseded_at THEN
                RAISE EXCEPTION 'The replacement must be verified no later than supersession.'
                    USING ERRCODE = '23514',
                          CONSTRAINT = 'ck_safety_evac_supersession_verification_chronology';
            END IF;

            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_evac_arrangement_supersession_validate_insert
        BEFORE INSERT ON safety_emergency_evacuation_arrangement_supersessions
        FOR EACH ROW
        EXECUTE FUNCTION validate_safety_evac_arrangement_supersession_insert();
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_evac_arrangement_supersession_no_truncate
        BEFORE TRUNCATE ON safety_emergency_evacuation_arrangement_supersessions
        FOR EACH STATEMENT
        EXECUTE FUNCTION prevent_safety_evac_arrangement_supersession_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_evac_arrangement_supersession_no_truncate "
        "ON safety_emergency_evacuation_arrangement_supersessions"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_evac_arrangement_supersession_validate_insert "
        "ON safety_emergency_evacuation_arrangement_supersessions"
    )
    op.execute("DROP FUNCTION IF EXISTS validate_safety_evac_arrangement_supersession_insert()")
