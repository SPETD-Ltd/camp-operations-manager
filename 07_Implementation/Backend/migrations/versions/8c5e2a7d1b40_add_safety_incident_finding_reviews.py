"""add append-only safety incident finding reviews

Revision ID: 8c5e2a7d1b40
Revises: 7b4c1d9e2a60
Create Date: 2026-12-25
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "8c5e2a7d1b40"
down_revision: Union[str, Sequence[str], None] = "7b4c1d9e2a60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_safety_incident_finding_scope",
        "safety_incident_findings",
        ["id", "company_id", "incident_id"],
    )
    op.create_table(
        "safety_incident_finding_reviews",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("finding_id", sa.Uuid(), nullable=False),
        sa.Column("review_outcome", sa.String(length=32), nullable=False),
        sa.Column("review_notes", sa.Text(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("reviewed_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_finding_review_company"),
        sa.ForeignKeyConstraint(["finding_id", "company_id", "incident_id"], ["safety_incident_findings.id", "safety_incident_findings.company_id", "safety_incident_findings.incident_id"], name="fk_safety_incident_finding_review_finding_scope"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_safety_incident_finding_review_reviewer_membership"),
        sa.CheckConstraint("review_outcome IN ('corroborated', 'disputed', 'not_substantiated', 'requires_follow_up', 'not_relevant')", name="ck_safety_incident_finding_review_outcome"),
        sa.CheckConstraint("length(trim(review_notes)) > 0", name="ck_safety_incident_finding_review_notes_nonempty"),
        sa.PrimaryKeyConstraint("id", name="pk_safety_incident_finding_reviews"),
    )
    op.create_index("ix_safety_incident_finding_review_timeline", "safety_incident_finding_reviews", ["company_id", "incident_id", "finding_id", "reviewed_at", "id"])
    op.execute("""
        CREATE FUNCTION prevent_safety_incident_finding_review_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Safety incident finding reviews are append-only';
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_incident_finding_reviews_append_only
        BEFORE UPDATE OR DELETE ON safety_incident_finding_reviews
        FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_finding_review_mutation()
    """)
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'finding_recorded', 'finding_review_recorded', 'resolved', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type", "safety_incident_events", type_="check")
    op.create_check_constraint(
        "ck_safety_incident_event_type", "safety_incident_events",
        "event_type IN ('reported', 'acknowledged', 'investigation_started', 'status_changed', 'assignment_changed', 'note_added', 'evidence_linked', 'corrective_action_created', 'corrective_action_status_changed', 'corrective_action_completed', 'finding_recorded', 'resolved', 'closed')",
    )
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_finding_reviews_append_only ON safety_incident_finding_reviews")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_finding_review_mutation()")
    op.drop_index("ix_safety_incident_finding_review_timeline", table_name="safety_incident_finding_reviews")
    op.drop_table("safety_incident_finding_reviews")
    op.drop_constraint("uq_safety_incident_finding_scope", "safety_incident_findings", type_="unique")
