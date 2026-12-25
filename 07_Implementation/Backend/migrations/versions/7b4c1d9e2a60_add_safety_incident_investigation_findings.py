"""add immutable safety incident investigation findings

Revision ID: 7b4c1d9e2a60
Revises: 6e2a9c4f1b80
Create Date: 2026-12-25
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "7b4c1d9e2a60"
down_revision: Union[str, Sequence[str], None] = "6e2a9c4f1b80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "safety_incident_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("finding_type", sa.String(length=32), nullable=False),
        sa.Column("statement", sa.Text(), nullable=False),
        sa.Column("source_person", sa.String(length=200), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_finding_company"),
        sa.ForeignKeyConstraint(["incident_id", "company_id"], ["safety_incidents.id", "safety_incidents.company_id"], name="fk_safety_incident_finding_incident_company"),
        sa.ForeignKeyConstraint(["recorded_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_finding_recorder_membership"),
        sa.CheckConstraint("finding_type IN ('confirmed_fact', 'witness_statement', 'preliminary_observation', 'unverified_assumption', 'unresolved_question')", name="ck_safety_incident_finding_type"),
        sa.CheckConstraint("length(trim(statement)) > 0", name="ck_safety_incident_finding_statement_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_findings"),
    )
    op.create_index("ix_safety_incident_finding_timeline", "safety_incident_findings", ["company_id", "incident_id", "recorded_at", "id"])
    op.execute("""
        CREATE FUNCTION prevent_safety_incident_finding_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Safety incident findings are append-only';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_incident_findings_append_only
        BEFORE UPDATE OR DELETE ON safety_incident_findings
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_finding_mutation()
    """)
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'finding_recorded', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'resolved', 'closed')",
    )
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_findings_append_only ON safety_incident_findings")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_finding_mutation()")
    op.drop_index("ix_safety_incident_finding_timeline", table_name="safety_incident_findings")
    op.drop_table("safety_incident_findings")
