"""Add immutable verification history for emergency evacuation arrangements."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "e4c8a2d6f190"
down_revision = "d4e8a2c6f190"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_safety_evacuation_arrangement_id_company",
        "safety_emergency_evacuation_arrangements",
        ["id", "company_id"],
    )
    op.create_table(
        "safety_emergency_evacuation_arrangement_verification_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("arrangement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verification_evidence", sa.Text(), nullable=False),
        sa.Column("provider_name", sa.String(length=200), nullable=False),
        sa.Column("service_or_contract_reference", sa.String(length=500), nullable=False),
        sa.Column("provider_confirmed_by", sa.String(length=200), nullable=False),
        sa.Column("provider_confirmation_reference", sa.String(length=500), nullable=False),
        sa.Column("activation_instructions", sa.Text(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("review_due_date", sa.Date(), nullable=True),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_safety_evacuation_verification_event_company"),
        sa.ForeignKeyConstraint(
            ["arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evacuation_verification_event_arrangement",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_evacuation_verification_event_actor",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_safety_emergency_evacuation_arrangement_verification_events"),
    )
    op.create_index(
        "ix_safety_evac_verif_evt_company_arrangement_time",
        "safety_emergency_evacuation_arrangement_verification_events",
        ["company_id", "arrangement_id", "verified_at"],
    )
    op.execute("""
        CREATE FUNCTION prevent_safety_evacuation_verification_event_mutation()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION
                'Emergency evacuation arrangement verification history is append-only.'
                USING ERRCODE = '23514',
                      CONSTRAINT = 'ck_safety_evacuation_verification_event_append_only';
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_safety_evacuation_verification_event_immutable
        BEFORE UPDATE OR DELETE ON safety_emergency_evacuation_arrangement_verification_events
        FOR EACH ROW
        EXECUTE FUNCTION prevent_safety_evacuation_verification_event_mutation();
    """)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_safety_evacuation_verification_event_immutable "
        "ON safety_emergency_evacuation_arrangement_verification_events"
    )
    op.execute("DROP FUNCTION IF EXISTS prevent_safety_evacuation_verification_event_mutation()")
    op.drop_index(
        "ix_safety_evac_verif_evt_company_arrangement_time",
        table_name="safety_emergency_evacuation_arrangement_verification_events",
    )
    op.drop_table("safety_emergency_evacuation_arrangement_verification_events")
    op.drop_constraint(
        "uq_safety_evacuation_arrangement_id_company",
        "safety_emergency_evacuation_arrangements",
        type_="unique",
    )
