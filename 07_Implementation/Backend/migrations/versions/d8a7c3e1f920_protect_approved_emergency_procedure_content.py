"""Protect approved emergency response procedure content from mutation.

Revision ID: d8a7c3e1f920
Revises: 9a3e7c1d5b20
"""
from alembic import op

revision = "d8a7c3e1f920"
down_revision = "9a3e7c1d5b20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION prevent_approved_safety_emergency_procedure_content_change()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            IF OLD.approval_status IN ('approved', 'review_required', 'retired')
               AND (
                    NEW.company_id IS DISTINCT FROM OLD.company_id
                    OR NEW.procedure_type IS DISTINCT FROM OLD.procedure_type
                    OR NEW.procedure_name IS DISTINCT FROM OLD.procedure_name
                    OR NEW.version_number IS DISTINCT FROM OLD.version_number
                    OR NEW.scope_or_location IS DISTINCT FROM OLD.scope_or_location
                    OR NEW.procedure_content IS DISTINCT FROM OLD.procedure_content
               )
            THEN
                RAISE EXCEPTION
                    'Approved emergency procedure content is immutable; create a new version.'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_emergency_procedure_content_immutable
        BEFORE UPDATE ON safety_emergency_response_procedures
        FOR EACH ROW
        EXECUTE FUNCTION prevent_approved_safety_emergency_procedure_content_change();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_safety_emergency_procedure_content_immutable
        ON safety_emergency_response_procedures;
    """)
    op.execute("DROP FUNCTION IF EXISTS prevent_approved_safety_emergency_procedure_content_change();")
