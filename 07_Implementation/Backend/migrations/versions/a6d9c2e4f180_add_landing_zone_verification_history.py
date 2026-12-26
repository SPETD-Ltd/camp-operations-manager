"""Preserve immutable emergency landing-zone verification snapshots.

Revision ID: a6d9c2e4f180
Revises: 9f6c2a8d1e40, 7c4e1a9d2b60
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "a6d9c2e4f180"
down_revision = ("9f6c2a8d1e40", "7c4e1a9d2b60")
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_safety_landing_zone_id_company",
        "safety_emergency_landing_zones",
        ["id", "company_id"],
    )
    op.create_table(
        "safety_emergency_landing_zone_verification_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("landing_zone_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verification_evidence", sa.Text(), nullable=False),
        sa.Column("operator_confirmed_by", sa.String(length=200), nullable=False),
        sa.Column("operator_confirmation_reference", sa.String(length=500), nullable=False),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("length(trim(verification_evidence)) > 0", name="ck_safety_landing_zone_verification_event_evidence"),
        sa.CheckConstraint("length(trim(operator_confirmed_by)) > 0", name="ck_safety_landing_zone_verification_event_operator"),
        sa.CheckConstraint("length(trim(operator_confirmation_reference)) > 0", name="ck_safety_landing_zone_verification_event_reference"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_landing_zone_verification_event_company"),
        sa.ForeignKeyConstraint(
            ["landing_zone_id", "company_id"],
            ["safety_emergency_landing_zones.id", "safety_emergency_landing_zones.company_id"],
            name="fk_safety_landing_zone_verification_event_zone",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_landing_zone_verification_event_actor",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_safety_emergency_landing_zone_verification_events"),
    )
    op.create_index(
        "ix_safety_landing_zone_verification_event_company_zone_time",
        "safety_emergency_landing_zone_verification_events",
        ["company_id", "landing_zone_id", "verified_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_landing_zone_verification_event_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'Emergency landing-zone verification history is append-only.'
                USING ERRCODE = '23514';
        END;
        $$;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_landing_zone_verification_event_append_only
        BEFORE UPDATE OR DELETE ON safety_emergency_landing_zone_verification_events
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_landing_zone_verification_event_mutation();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_safety_landing_zone_verification_event_append_only
        ON safety_emergency_landing_zone_verification_events;
    """)
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_landing_zone_verification_event_mutation();")
    op.drop_index(
        "ix_safety_landing_zone_verification_event_company_zone_time",
        table_name="safety_emergency_landing_zone_verification_events",
    )
    op.drop_table("safety_emergency_landing_zone_verification_events")
    op.drop_constraint(
        "uq_safety_landing_zone_id_company",
        "safety_emergency_landing_zones",
        type_="unique",
    )
