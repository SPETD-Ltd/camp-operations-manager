"""add immutable safety incident investigation conclusions

Revision ID: a4c8e2d6f190
Revises: 9d2f6a1c4e80
Create Date: 2026-12-25
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
revision: str = "a4c8e2d6f190"
down_revision: Union[str, Sequence[str], None] = "9d2f6a1c4e80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        "safety_incident_investigation_conclusions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("incident_id", sa.Uuid(), nullable=False),
        sa.Column("conclusion_type", sa.String(length=40), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("basis", sa.Text(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recorded_by_user_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_incident_conclusion_company"),
        sa.ForeignKeyConstraint(["incident_id","company_id"],["safety_incidents.id","safety_incidents.company_id"],name="fk_safety_incident_conclusion_incident_scope"),
        sa.ForeignKeyConstraint(["recorded_by_user_id","company_id"],["company_memberships.user_id","company_memberships.company_id"],name="fk_safety_incident_conclusion_actor_membership"),
        sa.CheckConstraint("conclusion_type IN ('substantiated','partially_substantiated','not_substantiated','inconclusive')",name="ck_safety_incident_conclusion_type"),
        sa.CheckConstraint("length(trim(summary)) > 0",name="ck_safety_incident_conclusion_summary_nonempty"),
        sa.CheckConstraint("length(trim(basis)) > 0",name="ck_safety_incident_conclusion_basis_nonempty"),
        sa.CheckConstraint("length(trim(limitations)) > 0",name="ck_safety_incident_conclusion_limitations_nonempty"),
        sa.PrimaryKeyConstraint("id",name="pk_safety_incident_investigation_conclusions"),
        sa.UniqueConstraint("incident_id",name="uq_safety_incident_conclusion_once"),
    )
    op.create_index("ix_safety_incident_conclusion_company_recorded","safety_incident_investigation_conclusions",["company_id","recorded_at","id"])
    op.execute("""CREATE FUNCTION prevent_safety_incident_investigation_conclusion_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Safety incident investigation conclusions are append-only'; END; $$""")
    op.execute("""CREATE TRIGGER trg_safety_incident_investigation_conclusions_append_only BEFORE UPDATE OR DELETE ON safety_incident_investigation_conclusions FOR EACH ROW EXECUTE FUNCTION prevent_safety_incident_investigation_conclusion_mutation()""")
    op.drop_constraint("ck_safety_incident_event_type","safety_incident_events",type_="check")
    op.create_check_constraint("ck_safety_incident_event_type","safety_incident_events","event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','finding_recorded','finding_review_recorded','finding_superseded','investigation_concluded','resolved','closed')")

def downgrade() -> None:
    op.drop_constraint("ck_safety_incident_event_type","safety_incident_events",type_="check")
    op.create_check_constraint("ck_safety_incident_event_type","safety_incident_events","event_type IN ('reported','acknowledged','investigation_started','status_changed','assignment_changed','note_added','evidence_linked','corrective_action_created','corrective_action_status_changed','corrective_action_completed','finding_recorded','finding_review_recorded','finding_superseded','resolved','closed')")
    op.execute("DROP TRIGGER IF EXISTS trg_safety_incident_investigation_conclusions_append_only ON safety_incident_investigation_conclusions")
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_incident_investigation_conclusion_mutation()")
    op.drop_index("ix_safety_incident_conclusion_company_recorded",table_name="safety_incident_investigation_conclusions")
    op.drop_table("safety_incident_investigation_conclusions")
