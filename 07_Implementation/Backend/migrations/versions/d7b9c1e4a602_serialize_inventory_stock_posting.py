"""serialize concurrent inventory stock postings

Revision ID: d7b9c1e4a602
Revises: c2a4d8e7f901
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d7b9c1e4a602"
down_revision: Union[str, Sequence[str], None] = "c2a4d8e7f901"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(r"""
    CREATE OR REPLACE FUNCTION campops_lock_inventory_stock_posting()
    RETURNS trigger AS $$
    DECLARE
        v_lock record;
        v_request record;
    BEGIN
        IF NEW.status <> 'posted' OR OLD.status = 'posted' THEN
            RETURN NEW;
        END IF;

        -- Match the stock-bucket lock keys used by reservation creation
        -- and the existing reserved-stock availability guard.
        FOR v_lock IN
            WITH affected_buckets AS (
                SELECT item_id, from_location_id AS location_id,
                       from_container_state AS container_state
                FROM inventory_stock_transaction_lines
                WHERE transaction_id = NEW.id
                  AND company_id = NEW.company_id
                  AND from_location_id IS NOT NULL

                UNION

                SELECT item_id, to_location_id AS location_id,
                       to_container_state AS container_state
                FROM inventory_stock_transaction_lines
                WHERE transaction_id = NEW.id
                  AND company_id = NEW.company_id
                  AND to_location_id IS NOT NULL
            )
            SELECT DISTINCT item_id, location_id,
                   coalesce(container_state, 'none') AS container_state
            FROM affected_buckets
            ORDER BY item_id, location_id,
                     coalesce(container_state, 'none')
        LOOP
            PERFORM pg_advisory_xact_lock(
                hashtextextended(
                    'stock:' || NEW.company_id::text || ':' ||
                    v_lock.item_id::text || ':' ||
                    v_lock.location_id::text || ':' ||
                    'available' || ':' || v_lock.container_state,
                    0
                )
            );
        END LOOP;

        -- Lock every request line represented directly or through a
        -- reservation. This uses the same namespace as reservation creation
        -- and the existing request-issue limit guard.
        FOR v_request IN
            SELECT request_line_id
            FROM (
                SELECT stock_request_line_id AS request_line_id
                FROM inventory_stock_transaction_lines
                WHERE transaction_id = NEW.id
                  AND company_id = NEW.company_id
                  AND stock_request_line_id IS NOT NULL

                UNION

                SELECT r.request_line_id
                FROM inventory_stock_transaction_lines l
                JOIN inventory_stock_reservations r
                  ON r.id = l.reservation_id
                 AND r.company_id = l.company_id
                WHERE l.transaction_id = NEW.id
                  AND l.company_id = NEW.company_id
                  AND l.reservation_id IS NOT NULL
            ) request_lines
            ORDER BY request_line_id
        LOOP
            PERFORM pg_advisory_xact_lock(
                hashtextextended(
                    'request:' || v_request.request_line_id::text,
                    0
                )
            );
        END LOOP;

        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trg_01_lock_inventory_stock_buckets_and_requests
        BEFORE UPDATE ON inventory_stock_transactions
        FOR EACH ROW
        EXECUTE FUNCTION campops_lock_inventory_stock_posting()
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS
        trg_01_lock_inventory_stock_buckets_and_requests
        ON inventory_stock_transactions
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS campops_lock_inventory_stock_posting()
    """)
