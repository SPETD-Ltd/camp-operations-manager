"""record explicit machinery repair cancellation close-out evidence

Revision ID: d7a4c9e1b620
Revises: c61a8f3d2e90
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d7a4c9e1b620"
down_revision: Union[str, Sequence[str], None] = "c61a8f3d2e90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "machinery_repairs",
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "machinery_repairs",
        sa.Column("cancelled_by_employee_id", sa.Uuid(), nullable=True),
    )
    op.execute(
        sa.text(
            """
            UPDATE machinery_repairs AS repair
            SET cancelled_at = event.recorded_at,
                cancelled_by_employee_id = event.recorded_by_employee_id
            FROM (
                SELECT DISTINCT ON (company_id, repair_id)
                    company_id, repair_id, recorded_at, recorded_by_employee_id
                FROM machinery_repair_progress_events
                WHERE event_type = 'status_change'
                  AND status_after = 'cancelled'
                ORDER BY company_id, repair_id, recorded_at DESC, id DESC
            ) AS event
            WHERE repair.company_id = event.company_id
              AND repair.id = event.repair_id
              AND repair.status = 'cancelled'
            """
        )
    )
    op.execute(
        sa.text(
            """
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1
                    FROM machinery_repairs
                    WHERE status = 'cancelled'
                      AND (cancelled_at IS NULL OR cancelled_by_employee_id IS NULL)
                ) THEN
                    RAISE EXCEPTION
                        'Cannot enforce repair cancellation evidence: a cancelled repair has no attributable cancellation progress event';
                END IF;
            END
            $$;
            """
        )
    )
    op.create_foreign_key(
        "fk_machinery_repair_cancel_employee_company",
        "machinery_repairs",
        "employees",
        ["cancelled_by_employee_id", "company_id"],
        ["id", "company_id"],
    )
    op.create_check_constraint(
        "ck_machinery_repair_cancellation_evidence",
        "machinery_repairs",
        "(status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by_employee_id IS NOT NULL) OR (status <> 'cancelled' AND cancelled_at IS NULL AND cancelled_by_employee_id IS NULL)",
    )
    op.create_check_constraint(
        "ck_machinery_repair_cancellation_after_start",
        "machinery_repairs",
        "cancelled_at IS NULL OR started_at IS NULL OR cancelled_at >= started_at",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_machinery_repair_cancellation_after_start",
        "machinery_repairs",
        type_="check",
    )
    op.drop_constraint(
        "ck_machinery_repair_cancellation_evidence",
        "machinery_repairs",
        type_="check",
    )
    op.drop_constraint(
        "fk_machinery_repair_cancel_employee_company",
        "machinery_repairs",
        type_="foreignkey",
    )
    op.drop_column("machinery_repairs", "cancelled_by_employee_id")
    op.drop_column("machinery_repairs", "cancelled_at")
