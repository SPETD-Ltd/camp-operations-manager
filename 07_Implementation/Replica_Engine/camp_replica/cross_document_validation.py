"""Conservative cross-document checks for controlled stock returns.

Only deterministic relationships visible in the delivered GM projection are
enforced. History-wide returned-quantity totals and withheld targets remain
outside this validator.
"""
from __future__ import annotations

import json
from typing import Any


class CrossDocumentValidationError(ValueError):
    """Delivered warehouse documents contradict one another."""


def _entities(db: Any, entity_type: str) -> list[dict[str, Any]]:
    rows = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type=? AND is_tombstone=0",
        (entity_type,),
    ).fetchall()
    return [json.loads(row[0]) for row in rows]


def _entity(db: Any, entity_type: str, entity_id: str) -> dict[str, Any] | None:
    row = db.execute(
        "SELECT payload_json FROM replica_entities "
        "WHERE entity_type=? AND entity_id=? AND is_tombstone=0",
        (entity_type, entity_id),
    ).fetchone()
    return json.loads(row[0]) if row else None


def _target_root(db: Any, entity_type: str, target_id: str, target_path: str) -> str | None:
    row = db.execute(
        "SELECT root_entity_id FROM replica_reference_targets "
        "WHERE target_entity_type=? AND target_id=? AND target_path=?",
        (entity_type, target_id, target_path),
    ).fetchone()
    return row[0] if row else None


def _line(payload: dict[str, Any], line_id: str) -> dict[str, Any] | None:
    return next(
        (value for value in payload.get("lines", [])
         if isinstance(value, dict) and value.get("id") == line_id),
        None,
    )


def validate_stock_return_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate available issue/return documents and their movement lines.

    Delta callers identify the changed family so unrelated events avoid a
    full stock-return scan. A missing target is deliberately skipped here:
    the durable reference index tracks whether it is pending because of
    delivery scope/order.
    """
    if changed_entity_type is not None and changed_entity_type not in {
        "inventory_stock_return", "inventory_stock_issue",
        "inventory_stock_transaction",
    }:
        return
    returns = _entities(db, "inventory_stock_return")
    transactions = _entities(db, "inventory_stock_transaction")
    transaction_by_id = {value["id"]: value for value in transactions}
    for return_doc in returns:
        return_id = return_doc["id"]
        issue_doc = _entity(db, "inventory_stock_issue", return_doc["original_issue_id"])
        if issue_doc is not None:
            issue_tx = transaction_by_id.get(issue_doc["stock_transaction_id"])
            if issue_tx is not None:
                if issue_tx.get("transaction_type") != "issue" or issue_tx.get("status") != "posted":
                    raise CrossDocumentValidationError(
                        f"Stock return {return_id} points to an issue that is not a posted issue transaction."
                    )
                if issue_doc.get("status") not in {"posted", "acknowledged"}:
                    raise CrossDocumentValidationError(
                        f"Stock return {return_id} points to an issue that is not posted or acknowledged."
                    )
                for return_line in return_doc.get("lines", []):
                    original_line_id = return_line["original_issue_transaction_line_id"]
                    original_root = _target_root(
                        db, "inventory_stock_transaction", original_line_id, "lines[].id"
                    )
                    if original_root is None:
                        continue
                    if original_root != issue_tx["id"]:
                        raise CrossDocumentValidationError(
                            f"Stock return {return_id} references an issue movement outside its original issue."
                        )
                    original_line = _line(issue_tx, original_line_id)
                    if original_line is None:
                        continue
                    if (
                        original_line.get("movement_type") != "issue"
                        or original_line.get("item_id") != return_line.get("item_id")
                        or original_line.get("unit") != return_line.get("unit")
                    ):
                        raise CrossDocumentValidationError(
                            f"Stock return {return_id} line does not match its original issue movement."
                        )

        return_tx = transaction_by_id.get(return_doc["stock_transaction_id"])
        if return_tx is None:
            continue
        if return_tx.get("transaction_type") != "return":
            raise CrossDocumentValidationError(
                f"Stock return {return_id} is linked to a non-return transaction."
            )
        if return_doc.get("status") in {"posted", "acknowledged"} and return_tx.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Posted stock return {return_id} is linked to an unposted transaction."
            )
        if return_tx.get("status") != "posted":
            continue

        return_lines = return_doc.get("lines", [])
        movement_lines = return_tx.get("lines", [])
        if len(return_lines) != len(movement_lines) or not return_lines:
            raise CrossDocumentValidationError(
                f"Posted return transaction for {return_id} does not contain exactly one movement per return line."
            )
        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movement_lines:
            line_id = movement.get("return_line_id")
            if movement.get("movement_type") != "return" or not line_id:
                raise CrossDocumentValidationError(
                    f"Posted return transaction for {return_id} contains a movement without a return-line link."
                )
            target_root = _target_root(
                db, "inventory_stock_return", line_id, "lines[].id"
            )
            if target_root is None:
                pending = db.execute(
                    "SELECT 1 FROM replica_reference_links "
                    "WHERE source_entity_type='inventory_stock_transaction' "
                    "AND source_entity_id=? AND source_path='lines[].return_line_id' "
                    "AND source_occurrence_id=? AND status='pending'",
                    (return_tx["id"], movement["id"]),
                ).fetchone()
                if pending:
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Posted return transaction for {return_id} references an unknown return line."
                )
            if target_root != return_id:
                raise CrossDocumentValidationError(
                    f"Return transaction for {return_id} contains a movement from another return."
                )
            source_line = _line(return_doc, line_id)
            if source_line is None:
                continue
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Return transaction for {return_id} repeats a return line."
                )
            matched.add(line_id)
            if (
                movement.get("movement_type") != "return"
                or movement.get("item_id") != source_line.get("item_id")
                or movement.get("quantity") != source_line.get("quantity_returned")
                or movement.get("unit") != source_line.get("unit")
                or movement.get("stock_condition") != source_line.get("stock_condition")
                or movement.get("to_container_state") != source_line.get("container_state")
                or movement.get("from_location_id") is not None
                or movement.get("to_location_id") != return_doc.get("location_id")
            ):
                raise CrossDocumentValidationError(
                    f"Return movement for {return_id} does not match its return line and receiving location."
                )
        if not delivery_incomplete and len(matched) != len(return_lines):
            raise CrossDocumentValidationError(
                f"Posted return transaction for {return_id} does not match every return line exactly once."
            )
