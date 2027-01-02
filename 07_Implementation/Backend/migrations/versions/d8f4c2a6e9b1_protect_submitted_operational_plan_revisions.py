"""Protect submitted operational plan revision content from mutation.

Revision ID: d8f4c2a6e9b1
Revises: f4a8c2d6e9b1
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d8f4c2a6e9b1"
down_revision: Union[str, Sequence[str], None] = "f4a8c2d6e9b1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION campops_protect_submitted_operational_plan_revision()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION 'operational_plan_revisions cannot be truncated'
                    USING ERRCODE = '23514';
            END IF;

            IF TG_OP = 'DELETE' THEN
                IF OLD.submitted_at IS NOT NULL THEN
                    RAISE EXCEPTION 'submitted operational plan revisions cannot be deleted'
                        USING ERRCODE = '23514';
                END IF;
                RETURN OLD;
            END IF;

            IF OLD.submitted_at IS NOT NULL THEN
                IF ROW(
                    NEW.id,
                    NEW.company_id,
                    NEW.project_id,
                    NEW.plan_id,
                    NEW.revision_number,
                    NEW.title,
                    NEW.description,
                    NEW.objective,
                    NEW.project_location_id,
                    NEW.responsible_team_leader_appointment_id,
                    NEW.planned_start_date,
                    NEW.planned_completion_date,
                    NEW.estimated_duration_hours,
                    NEW.priority,
                    NEW.revision_reason,
                    NEW.created_by_user_id,
                    NEW.created_at,
                    NEW.submitted_by_user_id,
                    NEW.submitted_at
                ) IS DISTINCT FROM ROW(
                    OLD.id,
                    OLD.company_id,
                    OLD.project_id,
                    OLD.plan_id,
                    OLD.revision_number,
                    OLD.title,
                    OLD.description,
                    OLD.objective,
                    OLD.project_location_id,
                    OLD.responsible_team_leader_appointment_id,
                    OLD.planned_start_date,
                    OLD.planned_completion_date,
                    OLD.estimated_duration_hours,
                    OLD.priority,
                    OLD.revision_reason,
                    OLD.created_by_user_id,
                    OLD.created_at,
                    OLD.submitted_by_user_id,
                    OLD.submitted_at
                ) THEN
                    RAISE EXCEPTION 'submitted operational plan revision content is immutable'
                        USING ERRCODE = '23514';
                END IF;

                IF OLD.status = 'proposed' THEN
                    IF NEW.status NOT IN ('proposed', 'approved', 'rejected') THEN
                        RAISE EXCEPTION 'submitted operational plan revision cannot return to draft'
                            USING ERRCODE = '23514';
                    END IF;
                    IF NEW.status = 'proposed'
                       AND ROW(
                           NEW.decision_by_user_id,
                           NEW.decision_at,
                           NEW.decision_reason
                       ) IS DISTINCT FROM ROW(
                           OLD.decision_by_user_id,
                           OLD.decision_at,
                           OLD.decision_reason
                       ) THEN
                        RAISE EXCEPTION 'decision metadata cannot change before a management decision'
                            USING ERRCODE = '23514';
                    END IF;
                ELSIF OLD.status IN ('approved', 'rejected') THEN
                    IF ROW(
                        NEW.status,
                        NEW.decision_by_user_id,
                        NEW.decision_at,
                        NEW.decision_reason
                    ) IS DISTINCT FROM ROW(
                        OLD.status,
                        OLD.decision_by_user_id,
                        OLD.decision_at,
                        OLD.decision_reason
                    ) THEN
                        RAISE EXCEPTION 'operational plan revision decisions are immutable'
                            USING ERRCODE = '23514';
                    END IF;
                END IF;
            END IF;

            RETURN NEW;
        END;
        $$
    """)

    op.execute("""
        CREATE TRIGGER trg_operational_plan_revisions_protect_submitted
        BEFORE UPDATE OR DELETE ON operational_plan_revisions
        FOR EACH ROW
        EXECUTE FUNCTION campops_protect_submitted_operational_plan_revision()
    """)
    op.execute("""
        CREATE TRIGGER trg_operational_plan_revisions_reject_truncate
        BEFORE TRUNCATE ON operational_plan_revisions
        FOR EACH STATEMENT
        EXECUTE FUNCTION campops_protect_submitted_operational_plan_revision()
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_operational_plan_revisions_protect_submitted "
        "ON operational_plan_revisions"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_operational_plan_revisions_reject_truncate "
        "ON operational_plan_revisions"
    )
    op.execute(
        "DROP FUNCTION IF EXISTS campops_protect_submitted_operational_plan_revision()"
    )
