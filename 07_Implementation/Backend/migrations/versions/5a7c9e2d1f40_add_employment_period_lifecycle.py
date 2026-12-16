"""Add employment periods and immutable employment status history.

Revision ID: 5a7c9e2d1f40
Revises: 4d8e2a6f91c3
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5a7c9e2d1f40"
down_revision: Union[str, Sequence[str], None] = "4d8e2a6f91c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "employment_periods",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(20), server_default="active", nullable=False),
        sa.Column("status_changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status_changed_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("status_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('active', 'resigned', 'dismissed', 'deceased')", name="ck_employment_period_status"),
        sa.CheckConstraint("end_date IS NULL OR end_date >= start_date", name="ck_employment_period_dates"),
        sa.CheckConstraint(
            "(status = 'active' AND end_date IS NULL AND status_changed_at IS NULL "
            "AND status_changed_by_user_id IS NULL AND status_reason IS NULL) OR "
            "(status <> 'active' AND end_date IS NOT NULL AND status_changed_at IS NOT NULL "
            "AND status_changed_by_user_id IS NOT NULL AND status_reason IS NOT NULL "
            "AND length(trim(status_reason)) > 0)",
            name="ck_employment_period_status_shape",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_employment_period_company"),
        sa.ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_employment_period_employee"),
        sa.ForeignKeyConstraint(["status_changed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_employment_period_status_actor"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id", "company_id", "employee_id", name="uq_employment_period_id_company_employee"),
        sa.UniqueConstraint("company_id", "employee_id", "start_date", name="uq_employment_period_employee_start"),
    )
    op.create_index("uq_employment_period_one_active", "employment_periods", ["company_id", "employee_id"], unique=True, postgresql_where=sa.text("status = 'active'"))
    op.create_index("ix_employment_period_history", "employment_periods", ["company_id", "employee_id", "start_date"])

    op.create_table(
        "employment_status_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("company_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("employment_period_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(20), nullable=False),
        sa.Column("from_status", sa.String(20), nullable=True),
        sa.Column("to_status", sa.String(20), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("event_type IN ('commenced', 'rehired', 'resigned', 'dismissed', 'deceased')", name="ck_employment_status_event_type"),
        sa.CheckConstraint("to_status IN ('active', 'resigned', 'dismissed', 'deceased')", name="ck_employment_status_event_to_status"),
        sa.CheckConstraint(
            "(event_type IN ('commenced', 'rehired') AND from_status IS NULL AND to_status = 'active' AND reason IS NULL) OR "
            "(event_type = 'resigned' AND from_status = 'active' AND to_status = 'resigned' AND reason IS NOT NULL AND length(trim(reason)) > 0) OR "
            "(event_type = 'dismissed' AND from_status = 'active' AND to_status = 'dismissed' AND reason IS NOT NULL AND length(trim(reason)) > 0) OR "
            "(event_type = 'deceased' AND from_status = 'active' AND to_status = 'deceased' AND reason IS NOT NULL AND length(trim(reason)) > 0)",
            name="ck_employment_status_event_shape",
        ),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], name="fk_employment_status_event_company"),
        sa.ForeignKeyConstraint(
            ["employment_period_id", "company_id", "employee_id"],
            ["employment_periods.id", "employment_periods.company_id", "employment_periods.employee_id"],
            name="fk_employment_status_event_period",
        ),
        sa.ForeignKeyConstraint(["actor_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_employment_status_event_actor"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_employment_status_event_history", "employment_status_events", ["company_id", "employee_id", "effective_date"])

    op.execute("""
    CREATE FUNCTION campops_guard_employment_period_write()
    RETURNS trigger AS $$
    BEGIN
        IF TG_OP = 'DELETE' THEN
            RAISE EXCEPTION 'Employment periods cannot be deleted' USING ERRCODE = '55000';
        END IF;
        IF TG_OP = 'UPDATE' AND OLD.status <> 'active' THEN
            RAISE EXCEPTION 'A closed employment period is immutable' USING ERRCODE = '55000';
        END IF;
        IF TG_OP = 'UPDATE' AND (
            NEW.company_id <> OLD.company_id OR NEW.employee_id <> OLD.employee_id
            OR NEW.start_date <> OLD.start_date
        ) THEN
            RAISE EXCEPTION 'Employment period identity and start date are immutable' USING ERRCODE = '55000';
        END IF;
        PERFORM pg_advisory_xact_lock(hashtextextended(NEW.company_id::text || ':' || NEW.employee_id::text, 0));
        IF EXISTS (
            SELECT 1 FROM employment_periods p
            WHERE p.company_id = NEW.company_id AND p.employee_id = NEW.employee_id
              AND p.status IN ('dismissed', 'deceased') AND p.id <> NEW.id
        ) THEN
            RAISE EXCEPTION 'A dismissed or deceased employee cannot be rehired' USING ERRCODE = '23514';
        END IF;
        IF EXISTS (
            SELECT 1 FROM employment_periods p
            WHERE p.company_id = NEW.company_id AND p.employee_id = NEW.employee_id
              AND p.id <> NEW.id
              AND daterange(p.start_date, COALESCE(p.end_date, 'infinity'::date), '[]')
                  && daterange(NEW.start_date, COALESCE(NEW.end_date, 'infinity'::date), '[]')
        ) THEN
            RAISE EXCEPTION 'Employment periods for one employee cannot overlap' USING ERRCODE = '23P01';
        END IF;
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    CREATE TRIGGER trg_employment_period_write_guard
    BEFORE INSERT OR UPDATE OR DELETE ON employment_periods
    FOR EACH ROW EXECUTE FUNCTION campops_guard_employment_period_write();
    """)

    op.execute("""
    CREATE FUNCTION campops_prevent_employment_status_event_mutation()
    RETURNS trigger AS $$
    BEGIN
        RAISE EXCEPTION 'Employment status events are append-only' USING ERRCODE = '55000';
    END;
    $$ LANGUAGE plpgsql;
    CREATE TRIGGER trg_employment_status_events_immutable
    BEFORE UPDATE OR DELETE ON employment_status_events
    FOR EACH ROW EXECUTE FUNCTION campops_prevent_employment_status_event_mutation();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_employment_status_events_immutable ON employment_status_events")
    op.execute("DROP FUNCTION IF EXISTS campops_prevent_employment_status_event_mutation()")
    op.execute("DROP TRIGGER IF EXISTS trg_employment_period_write_guard ON employment_periods")
    op.execute("DROP FUNCTION IF EXISTS campops_guard_employment_period_write()")
    op.drop_index("ix_employment_status_event_history", table_name="employment_status_events")
    op.drop_table("employment_status_events")
    op.drop_index("ix_employment_period_history", table_name="employment_periods")
    op.drop_index("uq_employment_period_one_active", table_name="employment_periods")
    op.drop_table("employment_periods")
