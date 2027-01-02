"""count acknowledged returns against original issue quantities

Revision ID: b8d2f4a6c910
Revises: d9f4a6c2e810
Create Date: 2027-01-02
"""

from typing import Sequence, Union

from alembic import op


revision: str = "b8d2f4a6c910"
down_revision: Union[str, Sequence[str], None] = "d9f4a6c2e810"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _replace_posting_guard(return_status_predicate: str) -> None:
    op.execute(f"""
    CREATE OR REPLACE FUNCTION campops_guard_inventory_stock_return_posting_limit()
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
               AND r.status {return_status_predicate}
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


def upgrade() -> None:
    # Acknowledgement is a later lifecycle state, not a reversal of the
    # physical return. Its posted stock movement must remain in the cap.
    _replace_posting_guard("IN ('posted', 'acknowledged')")


def downgrade() -> None:
    _replace_posting_guard("= 'posted'")
