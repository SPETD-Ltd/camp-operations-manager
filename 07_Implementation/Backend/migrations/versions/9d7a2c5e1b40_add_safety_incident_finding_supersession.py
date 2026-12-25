"""add immutable safety incident finding supersession history

Revision ID: 9d7a2c5e1b40
Revises: 8c5e2a7d1b40
Create Date: 2026-12-25
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "9d7a2c5e1b40"
down_revision: Union[str, Sequence[str], None] = "8c5e2a7d1b40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_finding_supersessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("superseded_finding_id", sa.Uuid(), nullable=False),
        sa.Column("replacement_finding_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("superseded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_finding_supersession_company"),
        sa.ForeignKeyConstraint(["superseded_finding_id", "company_id", "incident_id"], ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"], name="fk_safety_incident_finding_supersession_original_scope"),
        sa.ForeignKeyConstraint(["replacement_finding_id", "company_id", "incident_id"], ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"], name="fk_safety_incident_finding_supersession_replacement_scope"),
        sa.ForeignKeyConstraint(["superseded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_finding_supersession_actor_membership"),
        sa.UniqueConstraint("superseded_finding_id", "company_id", "incident_id", name="uq_safety_incident_finding_superseded_once"),
        sa.UniqueConstraint("replacement_finding_id", "company_id", "incident_id", name="uq_safety_incident_finding_replacement_once"),
        sa.CheckConstraint("superseded_finding_id <> replacement_finding_id", name="ck_safety_incident_finding_supersession_distinct"),
        sa.CheckConstraint("length(trim(reason)) > 0", name="ck_safety_incident_finding_supersession_reason_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_finding_supersessions"),
    )
    op.create_index("ix_safety_incident_finding_supersession_timeline", "safety_incident_finding_supersessions", ["company_id", "incident_id", "superseded_at", "id"])
    op.execute("""
        CREATE FUNCTION prevent_safety_incident_finding_supersession_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Safety incident finding supersessions are append-only';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_incident_finding_supersessions_append_only
        BEFORE UPDATE OR DELETE ON safety_incident_finding_supersessions
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_finding_supersession_mutation()
    """)
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'finding_recorded', 'finding_review_recorded', 'finding_superseded', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'finding_recorded', 'finding_review_recorded', 'resolved', 'closed')",
    )
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_finding_supersessions_append_only ON safety_incident_finding_supersessions")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_finding_supersession_mutation()")
    op.drop_index("ix_safety_incident_finding_supersession_timeline", table_name="safety_incident_finding_supersessions")
    op.drop_table("safety_incident_finding_supersessions")
