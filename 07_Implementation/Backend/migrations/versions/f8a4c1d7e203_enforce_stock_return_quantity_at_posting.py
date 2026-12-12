"""enforce original issue quantity limits when posting stock returns

Revision ID: f8a4c1d7e203
Revises: d7b9c1e4a602
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op


revision: str = "f8a4c1d7e203"
down_revision: Union[str, Sequence[str], None] = "d7b9c1e4a602"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(r"""
    CREATE FUNCTION campops_guard_inventory_stock_return_posting_limit()
    RETURNS trigger AS $$
    DECLARE
        v_line record;
        v_original_quantity numeric;
        v_previously_returned numeric;
    BEGIN
        IF NEW.status <> 'posted' OR OLD.status <> 'draft' THEN
            RETURN NEW;
        END IF;

        -- Lock original issue lines in a stable order. Competing return
        -- postings for the same issue line must serialize before checking
        -- the already-posted return total.
        FOR v_line IN
            SELECT original_issue_transaction_line_id,
                   sum(quantity_returned) AS quantity_to_post
            FROM inventory_stock_return_lines
            WHERE return_id = NEW.id
              AND company_id = NEW.company_id
            GROUP BY original_issue_transaction_line_id
            ORDER BY original_issue_transaction_line_id
        LOOP
            SELECT l.quantity
              INTO v_original_quantity
              FROM inventory_stock_transaction_lines l
              JOIN inventory_stock_transactions t
                ON t.id = l.transaction_id
               AND t.company_id = l.company_id
              JOIN inventory_stock_issues i
                ON i.stock_transaction_id = t.id
               AND i.company_id = t.company_id
             WHERE l.id = v_line.original_issue_transaction_line_id
               AND l.company_id = NEW.company_id
               AND i.id = NEW.original_issue_id
               AND l.movement_type = 'issue'
               AND t.status = 'posted'
               AND i.status IN ('posted', 'acknowledged')
             FOR UPDATE OF l;

            IF NOT FOUND THEN
                RAISE EXCEPTION
                    'Stock return no longer references a valid posted issue line'
                    USING ERRCODE = '23514';
            END IF;

            SELECT coalesce(sum(rl.quantity_returned), 0)
              INTO v_previously_returned
              FROM inventory_stock_return_lines rl
              JOIN inventory_stock_returns r
                ON r.id = rl.return_id
               AND r.company_id = rl.company_id
              JOIN inventory_stock_transactions rt
                ON rt.id = r.stock_transaction_id
               AND rt.company_id = r.company_id
             WHERE rl.original_issue_transaction_line_id =
                       v_line.original_issue_transaction_line_id
               AND rl.company_id = NEW.company_id
               AND r.id <> NEW.id
               AND r.status = 'posted'
               AND rt.status = 'posted';

            IF v_previously_returned + v_line.quantity_to_post >
               v_original_quantity THEN
                RAISE EXCEPTION
                    'Posting this return exceeds the unreturned quantity from original issue line %',
                    v_line.original_issue_transaction_line_id
                    USING ERRCODE = '23514';
            END IF;
        END LOOP;

        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trg_guard_inventory_stock_return_posting_limit
        BEFORE UPDATE OF status ON inventory_stock_returns
        FOR EACH ROW
        EXECUTE FUNCTION campops_guard_inventory_stock_return_posting_limit()
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS
        trg_guard_inventory_stock_return_posting_limit
        ON inventory_stock_returns
    """)
    op.execute("""
        DROP FUNCTION IF EXISTS
        campops_guard_inventory_stock_return_posting_limit()
    """)
