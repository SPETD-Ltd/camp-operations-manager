"""Conservative cross-document checks for controlled stock returns.

Only deterministic relationships visible in the delivered GM projection are
enforced. Cumulative posted/acknowledged return quantities are checked against their source
issue lines; unrelated history-wide quantities and withheld targets remain
outside this validator.
"""
from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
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
        "inventory_item", "inventory_stock_return", "inventory_stock_issue",
        "inventory_stock_transaction",
    }:
        return
    returns = _entities(db, "inventory_stock_return")
    items = {value["id"]: value for value in _entities(db, "inventory_item")}
    transactions = _entities(db, "inventory_stock_transaction")
    transaction_by_id = {value["id"]: value for value in transactions}
    returned_quantity_by_issue_line: dict[str, Decimal] = {}
    original_quantity_by_issue_line: dict[str, Decimal] = {}
    for return_doc in returns:
        return_id = return_doc["id"]
        if not return_doc.get("original_issue_id") or not return_doc.get("location_id"):
            raise CrossDocumentValidationError(
                f"Stock return {return_id} is missing its original issue or receiving-location link."
            )
        return_status = return_doc.get("status")
        if return_status not in {"draft", "posted", "acknowledged"}:
            raise CrossDocumentValidationError(
                f"Stock return {return_id} has an invalid lifecycle status."
            )
        posted_at = return_doc.get("posted_at")
        acknowledged_at = return_doc.get("acknowledged_at")
        if (
            (return_status == "draft" and (posted_at is not None or acknowledged_at is not None))
            or (return_status == "posted" and (not posted_at or acknowledged_at is not None))
            or (return_status == "acknowledged" and (not posted_at or not acknowledged_at))
        ):
            raise CrossDocumentValidationError(
                f"Stock return {return_id} has inconsistent lifecycle timestamps."
            )

        return_lines = return_doc.get("lines", [])
        if not return_lines:
            raise CrossDocumentValidationError(
                f"Stock return {return_id} has no return lines."
            )
        original_issue_line_ids = [
            line.get("original_issue_transaction_line_id")
            for line in return_lines
        ]
        if len(original_issue_line_ids) != len(set(original_issue_line_ids)):
            raise CrossDocumentValidationError(
                f"Stock return {return_id} repeats an original issue movement line."
            )
        valid_return_conditions = {
            "usable", "damaged", "incomplete", "requires_inspection", "unusable",
        }
        expected_stock_condition = {
            "usable": "available",
            "incomplete": "quarantined",
            "requires_inspection": "quarantined",
            "damaged": "damaged",
            "unusable": "damaged",
        }
        for return_line in return_lines:
            line_id = return_line["id"]
            try:
                quantity_returned = Decimal(str(return_line.get("quantity_returned")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock return line {line_id} has an invalid quantity."
                ) from exc
            condition = return_line.get("return_condition")
            item = items.get(return_line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != return_doc.get("company_id")
                    or return_line.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Stock return {return_id} line does not match its item company or base unit."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    return_line.get("container_state") not in {"full", "empty"}
                    or not quantity_returned.is_finite()
                    or quantity_returned != quantity_returned.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Stock return {return_id} has an invalid full/empty container quantity or state."
                    )
            if (
                not quantity_returned.is_finite()
                or quantity_returned <= 0
                or not isinstance(return_line.get("unit"), str)
                or not return_line["unit"].strip()
                or condition not in valid_return_conditions
                or return_line.get("stock_condition") != expected_stock_condition.get(condition)
                or return_line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Stock return line {line_id} has an invalid quantity, unit or condition disposition."
                )

        issue_doc = _entity(db, "inventory_stock_issue", return_doc["original_issue_id"])
        if issue_doc is not None:
            if issue_doc.get("company_id") != return_doc.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Stock return {return_id} and its original issue belong to different companies."
                )
            if issue_doc.get("status") not in {"posted", "acknowledged"}:
                raise CrossDocumentValidationError(
                    f"Stock return {return_id} points to an issue that is not posted or acknowledged."
                )
            issue_transaction_id = issue_doc.get("stock_transaction_id")
            if not issue_transaction_id:
                raise CrossDocumentValidationError(
                    f"Original issue for stock return {return_id} has no ledger transaction link."
                )
            issue_tx = transaction_by_id.get(issue_transaction_id)
            if issue_tx is not None:
                if issue_tx.get("company_id") != issue_doc.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Original issue for stock return {return_id} and its transaction belong to different companies."
                    )
                if issue_tx.get("transaction_type") != "issue" or issue_tx.get("status") != "posted":
                    raise CrossDocumentValidationError(
                        f"Stock return {return_id} points to an issue that is not a posted issue transaction."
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
                    try:
                        original_quantity = Decimal(str(original_line.get("quantity")))
                        returned_quantity = Decimal(str(return_line.get("quantity_returned")))
                    except (InvalidOperation, TypeError, ValueError) as exc:
                        raise CrossDocumentValidationError(
                            f"Stock return {return_id} or its original issue movement has an invalid quantity."
                        ) from exc
                    if (
                        original_line.get("movement_type") != "issue"
                        or original_line.get("item_id") != return_line.get("item_id")
                        or original_line.get("unit") != return_line.get("unit")
                        or not original_quantity.is_finite()
                        or original_quantity <= 0
                        or returned_quantity > original_quantity
                    ):
                        raise CrossDocumentValidationError(
                            f"Stock return {return_id} line exceeds or disagrees with its original issue movement."
                        )

        return_transaction_id = return_doc.get("stock_transaction_id")
        if not return_transaction_id:
            raise CrossDocumentValidationError(
                f"Posted stock return {return_id} has no ledger transaction link."
            )
        return_tx = transaction_by_id.get(return_transaction_id)
        if return_tx is None:
            continue
        if return_tx.get("company_id") != return_doc.get("company_id"):
            raise CrossDocumentValidationError(
                f"Stock return {return_id} and its transaction belong to different companies."
            )
        if return_tx.get("transaction_type") != "return":
            raise CrossDocumentValidationError(
                f"Stock return {return_id} is linked to a non-return transaction."
            )
        if return_tx.get("status") != "posted":
            if return_status in {"posted", "acknowledged"}:
                raise CrossDocumentValidationError(
                    f"Posted stock return {return_id} is linked to an unposted transaction."
                )
            continue
        if return_status == "draft":
            raise CrossDocumentValidationError(
                f"Draft stock return {return_id} is linked to a posted transaction."
            )

        # The backend prevents posting a return whose cumulative quantity,
        # across all posted/acknowledged returns, exceeds the original issue
        # movement. Recheck that invariant against the complete GM projection.
        if return_status in {"posted", "acknowledged"}:
            issue_doc = _entity(
                db, "inventory_stock_issue", return_doc["original_issue_id"]
            )
            if issue_doc is not None:
                issue_tx = transaction_by_id.get(issue_doc.get("stock_transaction_id"))
                if issue_tx is not None:
                    for return_line in return_lines:
                        original_line_id = return_line["original_issue_transaction_line_id"]
                        original_line = _line(issue_tx, original_line_id)
                        if original_line is None:
                            continue
                        try:
                            original_quantity = Decimal(str(original_line.get("quantity")))
                            returned_quantity = Decimal(str(return_line.get("quantity_returned")))
                        except (InvalidOperation, TypeError, ValueError) as exc:
                            raise CrossDocumentValidationError(
                                f"Stock return {return_id} or its original issue movement has an invalid quantity."
                            ) from exc
                        returned_quantity_by_issue_line[original_line_id] = (
                            returned_quantity_by_issue_line.get(original_line_id, Decimal("0"))
                            + returned_quantity
                        )
                        original_quantity_by_issue_line[original_line_id] = original_quantity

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

    for issue_line_id, returned_quantity in returned_quantity_by_issue_line.items():
        original_quantity = original_quantity_by_issue_line[issue_line_id]
        if returned_quantity > original_quantity:
            raise CrossDocumentValidationError(
                f"Cumulative posted returns exceed original issue movement {issue_line_id}."
            )


def validate_stock_transfer_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate transfer dispatch and receipt source-document relationships."""
    if changed_entity_type is not None and changed_entity_type not in {
        "inventory_item", "inventory_stock_transfer",
        "inventory_stock_transfer_receipt", "inventory_stock_transaction",
    }:
        return
    transfers = _entities(db, "inventory_stock_transfer")
    items = {
        value["id"]: value for value in _entities(db, "inventory_item")
    }
    transactions = {
        value["id"]: value for value in _entities(db, "inventory_stock_transaction")
    }
    receipts = _entities(db, "inventory_stock_transfer_receipt")

    # Check company-wide transfer-code uniqueness before dispatch validation,
    # so an earlier transfer's movement errors cannot mask a duplicate.
    transfer_code_owners: dict[tuple[Any, Any], Any] = {}
    for transfer in transfers:
        transfer_code = transfer.get("transfer_code")
        if not isinstance(transfer_code, str) or transfer_code != transfer_code.upper():
            continue
        transfer_code_key = (transfer.get("company_id"), transfer_code)
        if transfer_code_key in transfer_code_owners:
            raise CrossDocumentValidationError(
                f"Transfer {transfer['id']} duplicates a transfer code within its company."
            )
        transfer_code_owners[transfer_code_key] = transfer["id"]

    seen_transfer_codes: set[tuple[Any, Any]] = set()
    for transfer in transfers:
        transfer_id = transfer["id"]
        transfer_status = transfer.get("status")
        if transfer_status not in {
            "draft", "in_transit", "partially_received", "received",
            "closed_with_discrepancy", "cancelled",
        }:
            raise CrossDocumentValidationError(
                f"Transfer {transfer_id} has an invalid lifecycle status."
            )
        transfer_code = transfer.get("transfer_code")
        if not isinstance(transfer_code, str) or transfer_code != transfer_code.upper():
            raise CrossDocumentValidationError(
                f"Transfer {transfer_id} has an invalid transfer code."
            )
        transfer_code_key = (transfer.get("company_id"), transfer_code)
        if transfer_code_key in seen_transfer_codes:
            raise CrossDocumentValidationError(
                f"Transfer {transfer_id} duplicates a transfer code within its company."
            )
        seen_transfer_codes.add(transfer_code_key)
        if (
            not transfer.get("requested_at")
            or not transfer.get("source_location_id")
            or not transfer.get("destination_location_id")
            or transfer.get("source_location_id") == transfer.get("destination_location_id")
        ):
            raise CrossDocumentValidationError(
                f"Transfer {transfer_id} has invalid required header details."
            )
        if (
            transfer_status in {
                "in_transit", "partially_received", "received", "closed_with_discrepancy"
            }
            and not transfer.get("dispatch_transaction_id")
        ):
            raise CrossDocumentValidationError(
                f"Dispatched transfer {transfer_id} has no dispatch transaction link."
            )
        dispatch_evidence = (
            transfer.get("dispatched_at"),
            transfer.get("dispatched_by_employee_id"),
        )
        if (
            (transfer_status in {"draft", "cancelled"} and any(
                value is not None for value in dispatch_evidence
            ))
            or (transfer_status in {
                "in_transit", "partially_received", "received", "closed_with_discrepancy"
            } and any(not value for value in dispatch_evidence))
        ):
            raise CrossDocumentValidationError(
                f"Transfer {transfer_id} has inconsistent dispatch audit evidence."
            )
        seen_line_numbers: set[int] = set()
        seen_buckets: set[tuple[Any, Any, Any, Any]] = set()
        for transfer_line in transfer.get("lines", []):
            line_number = transfer_line.get("line_number")
            if type(line_number) is not int or line_number <= 0:
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            bucket = (
                transfer_line.get("item_id"),
                transfer_line.get("stock_condition"),
                transfer_line.get("container_state"),
                transfer_line.get("unit"),
            )
            if bucket in seen_buckets:
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} repeats an item stock bucket."
                )
            seen_buckets.add(bucket)
            try:
                dispatched_quantity = Decimal(
                    str(transfer_line.get("quantity_dispatched"))
                )
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} has an invalid dispatched quantity."
                ) from exc
            if (
                not dispatched_quantity.is_finite()
                or dispatched_quantity <= 0
                or not isinstance(transfer_line.get("unit"), str)
                or not transfer_line["unit"].strip()
                or transfer_line.get("stock_condition") not in {
                    "available", "quarantined", "damaged"
                }
                or transfer_line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} has an invalid quantity, unit or stock condition."
                )
            item = items.get(transfer_line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != transfer.get("company_id")
                    or transfer_line.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer {transfer_id} line does not match its item company or base unit."
                    )
                if (
                    item.get("stock_method") == "full_empty_containers"
                    and (
                        transfer_line.get("container_state") not in {"full", "empty"}
                        or dispatched_quantity != dispatched_quantity.to_integral_value()
                    )
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer {transfer_id} has an invalid full/empty container quantity or state."
                    )
        dispatch_id = transfer.get("dispatch_transaction_id")
        if dispatch_id:
            dispatch = transactions.get(dispatch_id)
            if dispatch is not None:
                if dispatch.get("company_id") != transfer.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Transfer {transfer_id} and its dispatch transaction belong to different companies."
                    )
                if dispatch.get("transaction_type") != "issue":
                    raise CrossDocumentValidationError(
                        f"Transfer {transfer_id} is linked to a non-issue dispatch transaction."
                    )
                if transfer.get("status") in {"in_transit", "partially_received", "received", "closed_with_discrepancy"} and dispatch.get("status") != "posted":
                    raise CrossDocumentValidationError(
                        f"Dispatched transfer {transfer_id} is linked to an unposted transaction."
                    )
                transfer_lines = transfer.get("lines", [])
                movement_lines = dispatch.get("lines", [])
                if dispatch.get("status") == "posted":
                    if not transfer_lines or len(transfer_lines) != len(movement_lines):
                        raise CrossDocumentValidationError(
                            f"Transfer {transfer_id} dispatch transaction does not contain exactly one movement per transfer line."
                        )
                matched: set[str] = set()
                delivery_incomplete = False
                for movement in movement_lines:
                    line_id = movement.get("transfer_line_id")
                    if movement.get("movement_type") != "issue" or not line_id:
                        raise CrossDocumentValidationError(
                            f"Transfer {transfer_id} dispatch contains a movement without a transfer-line link."
                        )
                    target_root = _target_root(
                        db, "inventory_stock_transfer", line_id, "lines[].id"
                    )
                    if target_root is None:
                        pending = db.execute(
                            "SELECT 1 FROM replica_reference_links "
                            "WHERE source_entity_type='inventory_stock_transaction' "
                            "AND source_entity_id=? AND source_path='lines[].transfer_line_id' "
                            "AND source_occurrence_id=? AND status='pending'",
                            (dispatch_id, movement["id"]),
                        ).fetchone()
                        if pending:
                            delivery_incomplete = True
                            continue
                        raise CrossDocumentValidationError(
                            f"Transfer {transfer_id} dispatch references an unknown transfer line."
                        )
                    if target_root != transfer_id:
                        raise CrossDocumentValidationError(
                            f"Transfer {transfer_id} dispatch contains a movement from another transfer."
                        )
                    source_line = _line(transfer, line_id)
                    if source_line is None:
                        continue
                    if line_id in matched:
                        raise CrossDocumentValidationError(
                            f"Transfer {transfer_id} dispatch repeats a transfer line."
                        )
                    matched.add(line_id)
                    if (
                        movement.get("item_id") != source_line.get("item_id")
                        or movement.get("quantity") != source_line.get("quantity_dispatched")
                        or movement.get("unit") != source_line.get("unit")
                        or movement.get("stock_condition") != source_line.get("stock_condition")
                        or movement.get("from_container_state") != source_line.get("container_state")
                        or movement.get("to_container_state") is not None
                        or movement.get("from_location_id") != transfer.get("source_location_id")
                        or movement.get("to_location_id") is not None
                        or any(movement.get(field) is not None for field in (
                            "transfer_receipt_line_id", "goods_receipt_line_id",
                            "stock_request_line_id", "reservation_id", "return_line_id",
                        ))
                    ):
                        raise CrossDocumentValidationError(
                            f"Transfer dispatch movement for {transfer_id} does not match its transfer line and source location."
                        )
                if dispatch.get("status") == "posted" and not delivery_incomplete and len(matched) != len(transfer_lines):
                    raise CrossDocumentValidationError(
                        f"Transfer {transfer_id} dispatch does not match every transfer line exactly once."
                    )
        elif transfer.get("status") in {"in_transit", "partially_received", "received", "closed_with_discrepancy"}:
            raise CrossDocumentValidationError(
                f"Dispatched transfer {transfer_id} has no dispatch transaction link."
            )

    # Check company-wide receipt-code uniqueness before validating transaction
    # details, so an earlier receipt's movement errors cannot mask a duplicate.
    receipt_code_owners: dict[tuple[Any, Any], Any] = {}
    for receipt in receipts:
        receipt_code = receipt.get("receipt_code")
        if not isinstance(receipt_code, str) or receipt_code != receipt_code.upper():
            continue
        receipt_code_key = (receipt.get("company_id"), receipt_code)
        if receipt_code_key in receipt_code_owners:
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt['id']} duplicates a receipt code within its company."
            )
        receipt_code_owners[receipt_code_key] = receipt["id"]

    seen_receipt_codes: set[tuple[Any, Any]] = set()
    for receipt in receipts:
        receipt_id = receipt["id"]
        receipt_status = receipt.get("status")
        if receipt_status not in {"draft", "posted"}:
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} has an invalid lifecycle status."
            )
        posted_at = receipt.get("posted_at")
        if (
            (receipt_status == "draft" and posted_at is not None)
            or (receipt_status == "posted" and not posted_at)
        ):
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} has inconsistent lifecycle timestamps."
            )
        receipt_code = receipt.get("receipt_code")
        if not isinstance(receipt_code, str) or receipt_code != receipt_code.upper():
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} has an invalid receipt code."
            )
        receipt_code_key = (receipt.get("company_id"), receipt_code)
        if receipt_code_key in seen_receipt_codes:
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} duplicates a receipt code within its company."
            )
        seen_receipt_codes.add(receipt_code_key)
        if (
            not receipt.get("transfer_id")
            or not receipt.get("received_at")
            or not receipt.get("received_by_employee_id")
        ):
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} has invalid required header details."
            )
        transfer_id = receipt["transfer_id"]
        transfer = _entity(db, "inventory_stock_transfer", transfer_id)
        if (
            transfer is not None
            and receipt.get("company_id") != transfer.get("company_id")
        ):
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} and its transfer belong to different companies."
            )
        item_company_id = (
            transfer.get("company_id") if transfer is not None
            else receipt.get("company_id")
        )
        receipt_lines = receipt.get("lines", [])
        for receipt_line in receipt_lines:
            if (
                not receipt_line.get("id")
                or not receipt_line.get("item_id")
                or not receipt_line.get("transfer_line_id")
            ):
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} has invalid required line details."
                )
            try:
                received_quantity = Decimal(
                    str(receipt_line.get("quantity_received"))
                )
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} has an invalid received quantity."
                ) from exc
            if not received_quantity.is_finite() or received_quantity <= 0:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} has an invalid received quantity."
                )
            if (
                receipt_line.get("stock_condition") not in {
                    "available", "quarantined", "damaged"
                }
                or receipt_line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} has an invalid line condition."
                )
            item = items.get(receipt_line.get("item_id"))
            if item is not None:
                if item.get("company_id") != item_company_id:
                    raise CrossDocumentValidationError(
                        f"Transfer receipt {receipt_id} line item belongs to a different company."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    receipt_line.get("container_state") not in {"full", "empty"}
                    or received_quantity != received_quantity.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer receipt {receipt_id} has an invalid full/empty container quantity or state."
                    )
        transfer_line_ids = [line.get("transfer_line_id") for line in receipt_lines]
        if len(transfer_line_ids) != len(set(transfer_line_ids)):
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} repeats a dispatched transfer line."
            )
        receipt_transaction_id = receipt.get("stock_transaction_id")
        if not receipt_transaction_id:
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} has no ledger transaction link."
            )
        receipt_tx = transactions.get(receipt_transaction_id)
        if receipt_tx is not None:
            if receipt_tx.get("company_id") != receipt.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} and its transaction belong to different companies."
                )
            if receipt_tx.get("transaction_type") != "receipt":
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} is linked to a non-receipt transaction."
                )
            if receipt_status == "posted" and receipt_tx.get("status") != "posted":
                raise CrossDocumentValidationError(
                    f"Posted transfer receipt {receipt_id} is linked to an unposted transaction."
                )
            if receipt_status == "draft" and receipt_tx.get("status") == "posted":
                raise CrossDocumentValidationError(
                    f"Draft transfer receipt {receipt_id} is linked to a posted transaction."
                )
        if transfer is None:
            continue
        for receipt_line in receipt_lines:
            transfer_line_id = receipt_line["transfer_line_id"]
            target_root = _target_root(
                db, "inventory_stock_transfer", transfer_line_id, "lines[].id"
            )
            if target_root is None:
                continue
            if target_root != transfer_id:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} references a line from another transfer."
                )
            transfer_line = _line(transfer, transfer_line_id)
            if transfer_line is not None:
                if (
                    receipt_line.get("item_id") != transfer_line.get("item_id")
                    or receipt_line.get("container_state") != transfer_line.get("container_state")
                    or receipt_line.get("stock_condition") != transfer_line.get("stock_condition")
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer receipt {receipt_id} line does not match its dispatched transfer line."
                    )
        if receipt.get("status") == "posted" and transfer.get("status") not in {
            "in_transit", "partially_received", "received", "closed_with_discrepancy"
        }:
            raise CrossDocumentValidationError(
                f"Posted transfer receipt {receipt_id} belongs to a transfer that was not dispatched."
            )
        if receipt_tx is None or receipt_tx.get("status") != "posted":
            continue
        receipt_lines = receipt.get("lines", [])
        movement_lines = receipt_tx.get("lines", [])
        if not receipt_lines or len(receipt_lines) != len(movement_lines):
            raise CrossDocumentValidationError(
                f"Posted transfer receipt {receipt_id} does not contain exactly one movement per receipt line."
            )
        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movement_lines:
            line_id = movement.get("transfer_receipt_line_id")
            if movement.get("movement_type") != "receipt" or not line_id:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} contains a movement without a receipt-line link."
                )
            target_root = _target_root(
                db, "inventory_stock_transfer_receipt", line_id, "lines[].id"
            )
            if target_root is None:
                pending = db.execute(
                    "SELECT 1 FROM replica_reference_links "
                    "WHERE source_entity_type='inventory_stock_transaction' "
                    "AND source_entity_id=? AND source_path='lines[].transfer_receipt_line_id' "
                    "AND source_occurrence_id=? AND status='pending'",
                    (receipt_tx["id"], movement["id"]),
                ).fetchone()
                if pending:
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} references an unknown receipt line."
                )
            if target_root != receipt_id:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} contains a movement from another receipt."
                )
            source_line = _line(receipt, line_id)
            if source_line is None:
                continue
            transfer_line = _line(transfer, source_line["transfer_line_id"])
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Transfer receipt {receipt_id} repeats a receipt line."
                )
            matched.add(line_id)
            if (
                transfer_line is None
                or movement.get("item_id") != source_line.get("item_id")
                or movement.get("quantity") != source_line.get("quantity_received")
                or movement.get("unit") != transfer_line.get("unit")
                or movement.get("stock_condition") != source_line.get("stock_condition")
                or movement.get("to_container_state") != source_line.get("container_state")
                or movement.get("from_container_state") is not None
                or movement.get("from_location_id") is not None
                or movement.get("to_location_id") != transfer.get("destination_location_id")
                or any(movement.get(field) is not None for field in (
                    "transfer_line_id", "goods_receipt_line_id",
                    "stock_request_line_id", "reservation_id", "return_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Transfer receipt movement for {receipt_id} does not match its receipt line and destination location."
                )
        if not delivery_incomplete and len(matched) != len(receipt_lines):
            raise CrossDocumentValidationError(
                f"Transfer receipt {receipt_id} does not match every receipt line exactly once."
            )


def _pending_source_target(
    db: Any, source_entity: str, source_id: str, source_path: str,
    occurrence_id: str,
) -> bool:
    return db.execute(
        "SELECT 1 FROM replica_reference_links "
        "WHERE source_entity_type=? AND source_entity_id=? AND source_path=? "
        "AND source_occurrence_id=? AND status='pending'",
        (source_entity, source_id, source_path, occurrence_id),
    ).fetchone() is not None


def validate_tool_custody_events(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate immutable tool events against their delivered source records.

    Historical asset state and actor-user identity are intentionally not
    compared: the asset projection is post-event state and actor IDs are not
    delivered to the GM replica.
    """
    if changed_entity_type is not None and changed_entity_type not in {
        "inventory_tool_event", "inventory_stock_transaction",
        "inventory_stock_issue", "inventory_stock_return",
        "inventory_stock_request", "inventory_tool_custody_handover",
        "inventory_tool_missing_investigation",
    }:
        return
    events = _entities(db, "inventory_tool_event")
    assets = {
        value["id"]: value for value in _entities(db, "inventory_tool_asset")
    }
    transactions = {
        value["id"]: value for value in _entities(db, "inventory_stock_transaction")
    }
    issues = _entities(db, "inventory_stock_issue")
    requests = {
        value["id"]: value for value in _entities(db, "inventory_stock_request")
    }
    returns = _entities(db, "inventory_stock_return")
    handovers = {
        value["id"]: value for value in _entities(db, "inventory_tool_custody_handover")
    }
    investigations = {
        value["id"]: value for value in _entities(db, "inventory_tool_missing_investigation")
    }

    issue_by_transaction = {
        value["stock_transaction_id"]: value for value in issues
    }
    return_by_id = {value["id"]: value for value in returns}

    # Mirror the partial unique indexes on the append-only event ledger. The
    # event delivery scope follows visible assets, so all events for each
    # delivered asset are available for these asset/source-key comparisons.
    seen_registered_assets: set[tuple[str, str]] = set()
    seen_stock_sources: set[tuple[str, str, str]] = set()
    seen_handover_lines: set[tuple[str, str]] = set()
    seen_investigation_events: set[tuple[str, str, str]] = set()
    for event in events:
        company_id = event.get("company_id")
        event_type = event.get("event_type")
        asset_id = event.get("tool_asset_id")
        stock_line_id = event.get("stock_transaction_line_id")
        handover_line_id = event.get("custody_handover_line_id")
        investigation_id = event.get("missing_investigation_id")

        if event_type == "registered":
            key = (company_id, asset_id)
            if key in seen_registered_assets:
                raise CrossDocumentValidationError(
                    f"Tool asset {asset_id} has more than one registration event."
                )
            seen_registered_assets.add(key)

        if stock_line_id is not None:
            key = (company_id, stock_line_id, event_type)
            if key in seen_stock_sources:
                raise CrossDocumentValidationError(
                    f"Tool events repeat stock movement {stock_line_id} for event type {event_type}."
                )
            seen_stock_sources.add(key)

        if handover_line_id is not None:
            key = (company_id, handover_line_id)
            if key in seen_handover_lines:
                raise CrossDocumentValidationError(
                    f"Tool events repeat custody handover line {handover_line_id}."
                )
            seen_handover_lines.add(key)

        if investigation_id is not None:
            key = (company_id, investigation_id, event_type)
            if key in seen_investigation_events:
                raise CrossDocumentValidationError(
                    f"Tool events repeat investigation {investigation_id} for event type {event_type}."
                )
            seen_investigation_events.add(key)

    for event in events:
        event_id = event["id"]
        asset = assets.get(event["tool_asset_id"])
        if asset is None:
            continue
        if event.get("company_id") != asset.get("company_id"):
            raise CrossDocumentValidationError(
                f"Tool event {event_id} and its asset belong to different companies."
            )
        event_type = event["event_type"]

        if event_type == "registered":
            if (
                event.get("stock_transaction_line_id") is not None
                or event.get("custody_handover_line_id") is not None
                or event.get("missing_investigation_id") is not None
                or event.get("from_location_id") is not None
                or event.get("from_employee_id") is not None
                or event.get("to_employee_id") is not None
                or event.get("occurred_at") != asset.get("registered_at")
            ):
                raise CrossDocumentValidationError(
                    f"Tool registration event {event_id} does not match its immutable registration timestamp/source shape."
                )
            continue

        if event_type in {"issued", "returned"}:
            line_id = event.get("stock_transaction_line_id")
            if not line_id:
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} is missing its stock transaction line."
                )
            tx_id = _target_root(
                db, "inventory_stock_transaction", line_id, "lines[].id"
            )
            if tx_id is None:
                if _pending_source_target(
                    db, "inventory_tool_event", event_id,
                    "stock_transaction_line_id", "root",
                ):
                    continue
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} references an unknown stock movement line."
                )
            tx = transactions.get(tx_id)
            if tx is None:
                continue
            if tx.get("company_id") != event.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} and its stock transaction belong to different companies."
                )
            movement = _line(tx, line_id)
            if movement is None or movement.get("tool_asset_id") != asset["id"]:
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} movement does not identify the same tool asset."
                )
            if movement.get("item_id") != asset.get("item_id") or movement.get("quantity") != "1.000":
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} movement does not match the asset item and single-unit quantity."
                )
            if event_type == "issued":
                issue = issue_by_transaction.get(tx_id)
                if (
                    tx.get("transaction_type") != "issue"
                    or tx.get("status") != "posted"
                    or movement.get("movement_type") != "issue"
                ):
                    raise CrossDocumentValidationError(
                        f"Tool issue event {event_id} does not belong to a posted issue transaction."
                    )
                # The issue aggregate can be a later delivery than its movement
                # and generated tool event. Revalidate when it arrives.
                if issue is None:
                    continue
                if issue.get("company_id") != event.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Tool issue event {event_id} and its issue belong to different companies."
                    )
                if issue.get("status") == "draft":
                    continue
                if issue.get("status") not in {"posted", "acknowledged"}:
                    raise CrossDocumentValidationError(
                        f"Tool issue event {event_id} points to an issue that is not posted or acknowledged."
                    )
                request = requests.get(issue.get("request_id"))
                if request is None:
                    continue
                if request.get("company_id") != issue.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Tool issue event {event_id} and its request belong to different companies."
                    )
                if (
                    event.get("from_location_id") != issue.get("location_id")
                    or event.get("to_location_id") is not None
                    or event.get("to_employee_id") != issue.get("issued_to_employee_id")
                    or event.get("project_id") != request.get("project_id")
                    or event.get("occurred_at") != issue.get("issued_at")
                ):
                    raise CrossDocumentValidationError(
                        f"Tool issue event {event_id} does not match its issue header and project."
                    )
            else:
                return_line_id = movement.get("return_line_id")
                if (
                    tx.get("transaction_type") != "return"
                    or tx.get("status") != "posted"
                    or movement.get("movement_type") != "return"
                    or not return_line_id
                ):
                    raise CrossDocumentValidationError(
                        f"Tool return event {event_id} does not belong to a posted return movement."
                    )
                return_id = _target_root(
                    db, "inventory_stock_return", return_line_id, "lines[].id"
                )
                if return_id is None:
                    if _pending_source_target(
                        db, "inventory_stock_transaction", tx_id,
                        "lines[].return_line_id", movement["id"],
                    ):
                        continue
                    raise CrossDocumentValidationError(
                        f"Tool return event {event_id} references an unknown return line."
                    )
                return_doc = return_by_id.get(return_id)
                if return_doc is None:
                    continue
                if return_doc.get("company_id") != event.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Tool return event {event_id} and its return document belong to different companies."
                    )
                if return_doc.get("status") == "draft":
                    # The return-posted header event may follow its generated
                    # tool event in the company revision stream.
                    continue
                if (
                    return_doc.get("status") not in {"posted", "acknowledged"}
                    or return_doc.get("stock_transaction_id") != tx_id
                    or event.get("to_location_id") != movement.get("to_location_id")
                    or event.get("to_employee_id") is not None
                    or event.get("occurred_at") != return_doc.get("returned_at")
                ):
                    raise CrossDocumentValidationError(
                        f"Tool return event {event_id} does not match its posted return document."
                    )
            continue

        if event_type == "handed_over":
            line_id = event.get("custody_handover_line_id")
            if not line_id:
                raise CrossDocumentValidationError(
                    f"Tool handover event {event_id} is missing its handover line."
                )
            handover_id = _target_root(
                db, "inventory_tool_custody_handover", line_id, "lines[].id"
            )
            if handover_id is None:
                if _pending_source_target(
                    db, "inventory_tool_event", event_id,
                    "custody_handover_line_id", "root",
                ):
                    continue
                raise CrossDocumentValidationError(
                    f"Tool handover event {event_id} references an unknown handover line."
                )
            handover = handovers.get(handover_id)
            if handover is None:
                continue
            if handover.get("company_id") != event.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Tool handover event {event_id} and its handover belong to different companies."
                )
            line = _line(handover, line_id)
            if line is None:
                continue
            if handover.get("status") == "pending":
                # The acknowledgement header delta can trail its generated event.
                continue
            if (
                handover.get("status") != "acknowledged"
                or line.get("tool_asset_id") != asset["id"]
                or line.get("asset_tag") != asset.get("asset_tag")
                or line.get("from_employee_id") != handover.get("outgoing_employee_id")
                or line.get("to_employee_id") != handover.get("incoming_employee_id")
                or event.get("from_employee_id") != line.get("from_employee_id")
                or event.get("to_employee_id") != line.get("to_employee_id")
                or event.get("project_id") != handover.get("project_id")
                or event.get("from_location_id") is not None
                or event.get("to_location_id") is not None
                or event.get("stock_transaction_line_id") is not None
                or event.get("occurred_at") != handover.get("acknowledged_at")
            ):
                raise CrossDocumentValidationError(
                    f"Tool handover event {event_id} does not match its acknowledged handover and line."
                )
            continue

        if event_type in {"missing_reported", "recovered", "missing_confirmed_lost"}:
            investigation_id = event.get("missing_investigation_id")
            investigation = investigations.get(investigation_id)
            if investigation is None:
                continue
            if investigation.get("company_id") != event.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Tool event {event_id} and its investigation belong to different companies."
                )
            issue_line_id = investigation.get("last_issue_transaction_line_id")
            issue_tx_id = _target_root(
                db, "inventory_stock_transaction", issue_line_id, "lines[].id"
            ) if issue_line_id else None
            if issue_tx_id is None:
                if not _pending_source_target(
                    db, "inventory_tool_missing_investigation", investigation_id,
                    "last_issue_transaction_line_id", "root",
                ):
                    raise CrossDocumentValidationError(
                        f"Tool investigation {investigation_id} references an unknown last issue movement."
                    )
            else:
                issue_tx = transactions.get(issue_tx_id)
                if issue_tx is not None:
                    issue_line = _line(issue_tx, issue_line_id)
                    if (
                        issue_tx.get("transaction_type") != "issue"
                        or issue_tx.get("status") != "posted"
                        or issue_line is None
                        or issue_line.get("movement_type") != "issue"
                        or issue_line.get("tool_asset_id") != asset["id"]
                        or issue_line.get("item_id") != asset.get("item_id")
                        or issue_line.get("quantity") != "1.000"
                    ):
                        raise CrossDocumentValidationError(
                            f"Tool investigation {investigation_id} last issue movement does not match its asset."
                        )
            if (
                event_type != "missing_reported"
                and investigation.get("status") == "open"
                and investigation.get("resolved_at") is None
            ):
                # Defer until the investigation's resolution delta arrives.
                continue
            expected_status = {
                "missing_reported": "open",
                "recovered": "recovered",
                "missing_confirmed_lost": "confirmed_lost",
            }[event_type]
            expected_time = (
                investigation.get("reported_at")
                if event_type == "missing_reported"
                else investigation.get("resolved_at")
            )
            expected_to_employee = (
                investigation.get("last_known_custodian_employee_id")
                if event_type == "recovered" else None
            )
            if (
                investigation.get("tool_asset_id") != asset["id"]
                or investigation.get("status") != expected_status
                or event.get("project_id") != investigation.get("project_id")
                or event.get("from_employee_id") != investigation.get("last_known_custodian_employee_id")
                or event.get("to_employee_id") != expected_to_employee
                or event.get("from_location_id") is not None
                or event.get("to_location_id") is not None
                or event.get("stock_transaction_line_id") is not None
                or event.get("custody_handover_line_id") is not None
                or event.get("occurred_at") != expected_time
            ):
                raise CrossDocumentValidationError(
                    f"Tool missing/recovery event {event_id} does not match its investigation lifecycle."
                )
            continue

        raise CrossDocumentValidationError(
            f"Tool event {event_id} uses an event type without a verified replica source workflow."
        )


def validate_container_reclassification_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate posted full-to-empty container reclassification movements."""
    if changed_entity_type is not None and changed_entity_type not in {
        "inventory_container_reclassification", "inventory_stock_transaction",
        "inventory_item",
    }:
        return

    records = _entities(db, "inventory_container_reclassification")
    items = {value["id"]: value for value in _entities(db, "inventory_item")}
    transactions = {
        value["id"]: value for value in _entities(db, "inventory_stock_transaction")
    }
    for record in records:
        record_id = record["id"]
        status = record.get("status")
        if status not in {"draft", "reviewed", "posted", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Container reclassification {record_id} has an invalid lifecycle status."
            )
        reviewed_at = record.get("reviewed_at")
        posted_at = record.get("posted_at")
        cancelled_at = record.get("cancelled_at")
        transaction_id = record.get("posted_transaction_id")
        # The backend permits only one line per item in a reclassification.
        # Enforce that identity even while the source document is still a draft.
        reclassified_items: set[str] = set()
        line_numbers: set[int] = set()
        # Item metadata is useful before posting too: a draft or reviewed
        # reclassification must not be allowed to target an ordinary stock
        # item or use a unit/state that cannot represent full-to-empty drums.
        for source_line in record.get("lines", []):
            item_id = source_line.get("item_id")
            if item_id in reclassified_items:
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} repeats an item."
                )
            reclassified_items.add(item_id)
            line_number = source_line.get("line_number")
            if line_number in line_numbers:
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} repeats a line number."
                )
            line_numbers.add(line_number)
            item = items.get(item_id)
            if item is None:
                continue
            try:
                source_quantity = Decimal(str(source_line.get("quantity")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Container reclassification line {source_line.get('id')} has an invalid full/empty container quantity."
                ) from exc
            if (
                item.get("company_id") != record.get("company_id")
                or item.get("stock_method") != "full_empty_containers"
                or source_line.get("unit") != item.get("base_unit")
                or source_line.get("from_container_state") != "full"
                or source_line.get("to_container_state") != "empty"
                or not source_quantity.is_finite()
                or source_quantity <= 0
                or source_quantity != source_quantity.to_integral_value()
            ):
                raise CrossDocumentValidationError(
                    f"Container reclassification line {source_line.get('id')} does not match its full/empty item company, base unit, state or whole quantity."
                )

        if transaction_id is None:
            transaction = None
        else:
            transaction = transactions.get(transaction_id)

        if transaction is not None and transaction.get("status") == "posted" and status != "posted":
            raise CrossDocumentValidationError(
                f"Unposted container reclassification {record_id} is linked to a posted ledger transaction."
            )

        # Preserve the established, specific validation errors above and below:
        # line integrity and ledger-state errors should be reported before the
        # more general lifecycle evidence matrix.
        if status == "draft" and any(
            value is not None for value in (reviewed_at, posted_at, cancelled_at, transaction_id)
        ):
            raise CrossDocumentValidationError(
                f"Draft container reclassification {record_id} has inconsistent lifecycle evidence."
            )
        if status == "reviewed":
            if not reviewed_at:
                raise CrossDocumentValidationError(
                    f"Reviewed container reclassification {record_id} has no review timestamp."
                )
            if posted_at is not None or cancelled_at is not None or transaction_id is not None:
                raise CrossDocumentValidationError(
                    f"Reviewed container reclassification {record_id} has inconsistent lifecycle evidence."
                )
        if status == "posted":
            if not reviewed_at:
                raise CrossDocumentValidationError(
                    f"Posted container reclassification {record_id} has no review timestamp."
                )
            if not posted_at:
                raise CrossDocumentValidationError(
                    f"Posted container reclassification {record_id} has no posting timestamp."
                )
            if cancelled_at is not None:
                raise CrossDocumentValidationError(
                    f"Posted container reclassification {record_id} has inconsistent lifecycle evidence."
                )
            if transaction_id is None:
                raise CrossDocumentValidationError(
                    f"Posted container reclassification {record_id} has no ledger transaction link."
                )
        if status == "cancelled":
            if not cancelled_at:
                raise CrossDocumentValidationError(
                    f"Cancelled container reclassification {record_id} has no cancellation timestamp."
                )
            if posted_at is not None or transaction_id is not None:
                raise CrossDocumentValidationError(
                    f"Cancelled container reclassification {record_id} has inconsistent lifecycle evidence."
                )
        if transaction is None:
            continue
        if transaction.get("company_id") != record.get("company_id"):
            raise CrossDocumentValidationError(
                f"Container reclassification {record_id} and its transaction belong to different companies."
            )
        if transaction.get("transaction_type") != "container_reclassification":
            raise CrossDocumentValidationError(
                f"Container reclassification {record_id} is linked to a non-reclassification transaction."
            )
        if transaction.get("status") == "posted" and status != "posted":
            raise CrossDocumentValidationError(
                f"Unposted container reclassification {record_id} is linked to a posted ledger transaction."
            )
        if status == "posted" and transaction.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Posted container reclassification {record_id} is linked to an unposted transaction."
            )
        if transaction.get("status") != "posted":
            continue

        source_lines = record.get("lines", [])
        movements = transaction.get("lines", [])
        if not source_lines or len(source_lines) != len(movements):
            raise CrossDocumentValidationError(
                f"Posted container reclassification {record_id} does not contain exactly one movement per source line."
            )

        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movements:
            line_id = movement.get("container_reclassification_line_id")
            if movement.get("movement_type") != "container_reclassify" or not line_id:
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} contains a movement without its source-line link."
                )
            target_root = _target_root(
                db, "inventory_container_reclassification", line_id, "lines[].id"
            )
            if target_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].container_reclassification_line_id", movement["id"],
                ):
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} references an unknown source line."
                )
            if target_root != record_id:
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} contains a movement from another document."
                )
            source_line = _line(record, line_id)
            if source_line is None:
                continue
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Container reclassification {record_id} repeats a source line."
                )
            matched.add(line_id)
            if (
                movement.get("item_id") != source_line.get("item_id")
                or movement.get("quantity") != source_line.get("quantity")
                or movement.get("unit") != source_line.get("unit")
                or movement.get("from_location_id") != record.get("location_id")
                or movement.get("to_location_id") != record.get("location_id")
                or movement.get("stock_condition") != "available"
                or movement.get("from_container_state") != source_line.get("from_container_state")
                or movement.get("to_container_state") != source_line.get("to_container_state")
                or movement.get("tool_asset_id") is not None
                or any(movement.get(field) is not None for field in (
                    "goods_receipt_line_id", "stock_request_line_id", "reservation_id",
                    "return_line_id", "transfer_line_id", "transfer_receipt_line_id",
                    "stock_count_line_id", "stock_adjustment_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Container reclassification movement for {record_id} does not match its source line and location."
                )
        if not delivery_incomplete and len(matched) != len(source_lines):
            raise CrossDocumentValidationError(
                f"Container reclassification {record_id} does not match every source line exactly once."
            )



def validate_transfer_discrepancy_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate transfer-loss lines against their owning dispatched transfer lines."""
    relevant = {
        "inventory_item",
        "inventory_stock_transfer_discrepancy",
        "inventory_stock_transfer_receipt",
        "inventory_stock_transfer",
    }
    if changed_entity_type is not None and changed_entity_type not in relevant:
        return

    transfers = {
        value["id"]: value for value in _entities(db, "inventory_stock_transfer")
    }
    items = {
        value["id"]: value for value in _entities(db, "inventory_item")
    }
    seen_codes: dict[tuple[str, str], str] = {}
    for discrepancy in _entities(db, "inventory_stock_transfer_discrepancy"):
        discrepancy_id = discrepancy["id"]
        transfer_id = discrepancy.get("transfer_id")
        transfer = transfers.get(transfer_id)
        if (
            transfer is not None
            and transfer.get("company_id") != discrepancy.get("company_id")
        ):
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} and its transfer belong to different companies."
            )
        status = discrepancy.get("status")
        if status not in {"draft", "reviewed", "posted", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} has an invalid lifecycle status."
            )
        discrepancy_code = discrepancy.get("discrepancy_code")
        if (
            not isinstance(discrepancy_code, str)
            or not discrepancy_code
            or discrepancy_code != discrepancy_code.upper()
        ):
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} has an invalid discrepancy code."
            )
        code_key = (discrepancy.get("company_id"), discrepancy_code)
        if code_key in seen_codes:
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} duplicates discrepancy code "
                f"{discrepancy_code} within its company."
            )
        seen_codes[code_key] = discrepancy_id

        # Only validate evidence present in the approved GM projection. Free-text
        # reasons and user actor IDs are intentionally withheld from replicas.
        if (
            not discrepancy.get("reported_at")
            or not discrepancy.get("reported_by_employee_id")
        ):
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} has incomplete reporting evidence."
            )
        if discrepancy.get("reason_code") not in {
            "missing", "lost_in_transit", "stolen", "destroyed", "other"
        }:
            raise CrossDocumentValidationError(
                f"Transfer discrepancy {discrepancy_id} has an invalid reason code."
            )

        reviewed_at = discrepancy.get("reviewed_at")
        posted_at = discrepancy.get("posted_at")
        cancelled_at = discrepancy.get("cancelled_at")
        if status == "draft" and any(
            value is not None for value in (reviewed_at, posted_at, cancelled_at)
        ):
            raise CrossDocumentValidationError(
                f"Draft transfer discrepancy {discrepancy_id} has inconsistent lifecycle timestamps."
            )
        if status == "reviewed":
            if not reviewed_at:
                raise CrossDocumentValidationError(
                    f"Reviewed transfer discrepancy {discrepancy_id} has no review timestamp."
                )
            if posted_at is not None or cancelled_at is not None:
                raise CrossDocumentValidationError(
                    f"Reviewed transfer discrepancy {discrepancy_id} has inconsistent lifecycle timestamps."
                )
        if status == "posted":
            if not reviewed_at:
                raise CrossDocumentValidationError(
                    f"Reviewed transfer discrepancy {discrepancy_id} has no review timestamp."
                )
            if not posted_at:
                raise CrossDocumentValidationError(
                    f"Posted transfer discrepancy {discrepancy_id} has no posting timestamp."
                )
            if cancelled_at is not None:
                raise CrossDocumentValidationError(
                    f"Posted transfer discrepancy {discrepancy_id} has inconsistent lifecycle timestamps."
                )
        if status == "cancelled":
            if not cancelled_at:
                raise CrossDocumentValidationError(
                    f"Cancelled transfer discrepancy {discrepancy_id} has no cancellation timestamp."
                )
            if posted_at is not None:
                raise CrossDocumentValidationError(
                    f"Cancelled transfer discrepancy {discrepancy_id} has inconsistent lifecycle timestamps."
                )
        if status in {"reviewed", "posted"} and not discrepancy.get("lines"):
            raise CrossDocumentValidationError(
                f"Reviewed or posted transfer discrepancy {discrepancy_id} has no loss lines."
            )
        # Header and line-local constraints remain enforceable even while the
        # referenced transfer has not arrived in the local projection.
        seen_pending_line_numbers: set[int] = set()
        seen_pending_transfer_lines: set[str] = set()
        for line in discrepancy.get("lines", []):
            line_id = line.get("id")
            line_number = line.get("line_number")
            if (
                not line_id or not line.get("item_id")
                or not line.get("transfer_line_id")
            ):
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} has invalid required line details."
                )
            if (
                isinstance(line_number, bool)
                or not isinstance(line_number, int)
                or line_number <= 0
            ):
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} has an invalid line number."
                )
            if line_number in seen_pending_line_numbers:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} repeats a line number."
                )
            seen_pending_line_numbers.add(line_number)
            transfer_line_id = line["transfer_line_id"]
            if transfer_line_id in seen_pending_transfer_lines:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} repeats a transfer line."
                )
            seen_pending_transfer_lines.add(transfer_line_id)
            try:
                quantity_lost = Decimal(str(line.get("quantity_lost")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} contains an invalid quantity."
                ) from exc
            if not quantity_lost.is_finite() or quantity_lost <= 0:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} contains an invalid quantity."
                )
            item = items.get(line["item_id"])
            if item is not None:
                if item.get("company_id") != discrepancy.get("company_id"):
                    raise CrossDocumentValidationError(
                        f"Transfer discrepancy {discrepancy_id} line item belongs to a different company."
                    )
                if (
                    item.get("stock_method") == "full_empty_containers"
                    and quantity_lost != quantity_lost.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer discrepancy {discrepancy_id} uses a fractional quantity for a full/empty container item."
                    )
        if transfer is None:
            continue

        if status == "posted":
            if transfer.get("status") not in {
                "in_transit", "partially_received", "closed_with_discrepancy"
            }:
                raise CrossDocumentValidationError(
                    f"Posted transfer discrepancy {discrepancy_id} belongs to a transfer that was not dispatched."
                )
            if not discrepancy.get("lines"):
                raise CrossDocumentValidationError(
                    f"Posted transfer discrepancy {discrepancy_id} has no loss lines."
                )

        seen_transfer_lines: set[str] = set()
        seen_line_numbers: set[int] = set()
        for line in discrepancy.get("lines", []):
            line_id = line["id"]
            line_number = line.get("line_number")
            if (
                isinstance(line_number, bool)
                or not isinstance(line_number, int)
                or line_number <= 0
            ):
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            transfer_line_id = line.get("transfer_line_id")
            if not transfer_line_id:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} contains a line without a transfer-line link."
                )
            target_root = _target_root(
                db, "inventory_stock_transfer", transfer_line_id, "lines[].id"
            )
            if target_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transfer_discrepancy", discrepancy_id,
                    "lines[].transfer_line_id", line_id,
                ):
                    continue
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} references an unknown transfer line."
                )
            if target_root != transfer_id:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} contains a line from another transfer."
                )
            if transfer_line_id in seen_transfer_lines:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} repeats a transfer line."
                )
            seen_transfer_lines.add(transfer_line_id)
            source = _line(transfer, transfer_line_id)
            if source is None:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} cannot resolve its indexed transfer line."
                )
            try:
                quantity_lost = Decimal(str(line.get("quantity_lost")))
                quantity_dispatched = Decimal(str(source.get("quantity_dispatched")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} contains an invalid quantity."
                ) from exc
            if (
                not quantity_lost.is_finite()
                or not quantity_dispatched.is_finite()
                or quantity_lost <= 0
                or quantity_dispatched <= 0
                or quantity_lost > quantity_dispatched
                or line.get("item_id") != source.get("item_id")
            ):
                raise CrossDocumentValidationError(
                    f"Transfer discrepancy {discrepancy_id} line does not match its dispatched transfer line."
                )
            item = items.get(line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != discrepancy.get("company_id")
                    or source.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer discrepancy {discrepancy_id} line does not match its item company or base unit."
                    )
                if (
                    item.get("stock_method") == "full_empty_containers"
                    and quantity_lost != quantity_lost.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Transfer discrepancy {discrepancy_id} uses a fractional quantity for a full/empty container item."
                    )

    # The backend serializes receipt/loss posting and enforces this per transfer
    # line across every posted receipt and every posted discrepancy. Recompute
    # the same invariant from the complete GM-visible projection.
    received_or_lost: dict[tuple[str, str], Decimal] = {}
    incomplete_transfers: set[str] = set()
    for entity_type, quantity_field in (
        ("inventory_stock_transfer_receipt", "quantity_received"),
        ("inventory_stock_transfer_discrepancy", "quantity_lost"),
    ):
        for document in _entities(db, entity_type):
            if document.get("status") != "posted":
                continue
            document_id = document["id"]
            transfer_id = document.get("transfer_id")
            if transfer_id not in transfers:
                continue
            for line in document.get("lines", []):
                line_id = line["id"]
                transfer_line_id = line.get("transfer_line_id")
                if not transfer_line_id:
                    raise CrossDocumentValidationError(
                        f"Posted {entity_type} {document_id} contains a line without a transfer-line link."
                    )
                target_root = _target_root(
                    db, "inventory_stock_transfer", transfer_line_id, "lines[].id"
                )
                if target_root is None:
                    if _pending_source_target(
                        db, entity_type, document_id,
                        "lines[].transfer_line_id", line_id,
                    ):
                        incomplete_transfers.add(transfer_id)
                        continue
                    raise CrossDocumentValidationError(
                        f"Posted {entity_type} {document_id} references an unknown transfer line."
                    )
                if target_root != transfer_id:
                    raise CrossDocumentValidationError(
                        f"Posted {entity_type} {document_id} contains a line from another transfer."
                    )
                source = _line(transfers[transfer_id], transfer_line_id)
                if source is None:
                    incomplete_transfers.add(transfer_id)
                    continue
                try:
                    quantity = Decimal(str(line.get(quantity_field)))
                except (InvalidOperation, TypeError, ValueError) as exc:
                    raise CrossDocumentValidationError(
                        f"Posted {entity_type} {document_id} contains an invalid quantity."
                    ) from exc
                if (
                    not quantity.is_finite()
                    or quantity <= 0
                    or line.get("item_id") != source.get("item_id")
                ):
                    raise CrossDocumentValidationError(
                        f"Posted {entity_type} {document_id} line does not match its dispatched transfer line."
                    )
                key = (transfer_id, transfer_line_id)
                received_or_lost[key] = received_or_lost.get(key, Decimal("0")) + quantity

    for transfer_id, transfer in transfers.items():
        if transfer_id in incomplete_transfers:
            continue
        for transfer_line in transfer.get("lines", []):
            key = (transfer_id, transfer_line["id"])
            total_closed = received_or_lost.get(key, Decimal("0"))
            try:
                quantity_dispatched = Decimal(str(transfer_line.get("quantity_dispatched")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Transfer {transfer_id} contains an invalid dispatched quantity."
                ) from exc
            if not quantity_dispatched.is_finite() or quantity_dispatched <= 0 or total_closed > quantity_dispatched:
                raise CrossDocumentValidationError(
                    f"Posted receipts and losses exceed the dispatched quantity for transfer {transfer_id} line {transfer_line['id']}."
                )

def validate_stock_request_issue_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate request, reservation and posted-issue movement relationships.

    Quantity totals across issue history are intentionally not recomputed here:
    a GM replica may have independently withheld historical records.
    """
    relevant = {
        "inventory_item", "inventory_stock_request",
        "inventory_stock_reservation", "inventory_stock_issue",
        "inventory_stock_transaction",
    }
    if changed_entity_type is not None and changed_entity_type not in relevant:
        return

    requests = {
        value["id"]: value for value in _entities(db, "inventory_stock_request")
    }
    reservations = {
        value["id"]: value for value in _entities(db, "inventory_stock_reservation")
    }
    items = {
        value["id"]: value for value in _entities(db, "inventory_item")
    }
    transactions = {
        value["id"]: value for value in _entities(db, "inventory_stock_transaction")
    }

    # Validate the delivered request decision and line bounds before
    # evaluating reservations or issues that depend on those approvals.
    valid_request_statuses = {
        "draft", "submitted", "approved", "partially_approved",
        "rejected", "cancelled", "fulfilled",
    }
    for request in requests.values():
        request_id = request["id"]
        status = request.get("status")
        if status not in valid_request_statuses:
            raise CrossDocumentValidationError(
                f"Stock request {request_id} has an invalid lifecycle status."
            )
        if status in {"approved", "partially_approved", "rejected", "fulfilled"} and not request.get("approved_at"):
            raise CrossDocumentValidationError(
                f"Decided stock request {request_id} has no approval timestamp."
            )
        seen_line_numbers: set[int] = set()
        for request_line in request.get("lines", []):
            line_id = request_line["id"]
            line_number = request_line.get("line_number")
            if type(line_number) is not int or line_number <= 0:
                raise CrossDocumentValidationError(
                    f"Stock request line {line_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Stock request {request_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            try:
                requested = Decimal(str(request_line.get("quantity_requested")))
                approved_value = request_line.get("quantity_approved")
                approved = Decimal(str(approved_value)) if approved_value is not None else None
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock request line {line_id} contains an invalid quantity."
                ) from exc
            if (
                not requested.is_finite()
                or (approved is not None and not approved.is_finite())
                or requested <= 0
                or (approved is not None and (approved < 0 or approved > requested))
                or not isinstance(request_line.get("unit"), str)
                or not request_line["unit"].strip()
                or request_line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Stock request line {line_id} has invalid requested or approved details."
                )
            item = items.get(request_line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != request.get("company_id")
                    or request_line.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Stock request line {line_id} does not match its item company or base unit."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    request_line.get("container_state") not in {"full", "empty"}
                    or requested != requested.to_integral_value()
                    or (
                        approved is not None
                        and approved != approved.to_integral_value()
                    )
                ):
                    raise CrossDocumentValidationError(
                        f"Stock request line {line_id} has an invalid full/empty container quantity or state."
                    )

    # Reservations are valid only against the exact approved request line,
    # item, unit, container state and project that created the commitment.
    for reservation in reservations.values():
        reservation_id = reservation["id"]
        reservation_status = reservation.get("status")
        if reservation_status not in {"active", "fulfilled", "released", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} has an invalid lifecycle status."
            )
        if reservation_status in {"released", "cancelled"} and not reservation.get("released_at"):
            raise CrossDocumentValidationError(
                f"Released or cancelled stock reservation {reservation_id} has no release timestamp."
            )
        line_id = reservation.get("request_line_id")
        request_root = _target_root(
            db, "inventory_stock_request", line_id, "lines[].id"
        ) if line_id else None
        if request_root is None:
            if _pending_source_target(
                db, "inventory_stock_reservation", reservation_id,
                "request_line_id", "root",
            ):
                continue
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} references an unknown request line."
            )
        request = requests.get(request_root)
        if request is None:
            continue
        if reservation.get("company_id") != request.get("company_id"):
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} and its request belong to different companies."
            )
        if request.get("status") not in {"approved", "partially_approved", "fulfilled"}:
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} points to a request that was not approved."
            )
        request_line = _line(request, line_id)
        if request_line is None:
            continue
        try:
            quantity = Decimal(str(reservation.get("quantity_reserved")))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} has an invalid quantity."
            ) from exc
        if (
            not quantity.is_finite()
            or quantity <= 0
            or request_line.get("item_id") != reservation.get("item_id")
            or request_line.get("unit", "").casefold() != reservation.get("unit", "").casefold()
            or request_line.get("container_state") != reservation.get("container_state")
            or request.get("project_id") != reservation.get("project_id")
            or reservation.get("stock_condition") != "available"
        ):
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} does not match its approved request line."
            )
        item = items.get(reservation.get("item_id"))
        if item is not None:
            if (
                item.get("company_id") != reservation.get("company_id")
                or reservation.get("unit") != item.get("base_unit")
            ):
                raise CrossDocumentValidationError(
                    f"Stock reservation {reservation_id} does not match its item company or base unit."
                )
            if item.get("stock_method") == "full_empty_containers" and (
                reservation.get("container_state") not in {"full", "empty"}
                or quantity != quantity.to_integral_value()
            ):
                raise CrossDocumentValidationError(
                    f"Stock reservation {reservation_id} has an invalid full/empty container quantity or state."
                )
        if request_line.get("quantity_approved") is None:
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} points to a request line without an approved quantity."
            )
        try:
            approved = Decimal(str(request_line["quantity_approved"]))
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise CrossDocumentValidationError(
                f"Stock request line {line_id} has an invalid approved quantity."
            ) from exc
        if not approved.is_finite() or approved <= 0 or quantity > approved:
            raise CrossDocumentValidationError(
                f"Stock reservation {reservation_id} exceeds its approved request-line quantity."
            )

    issues = _entities(db, "inventory_stock_issue")
    for issue in issues:
        issue_id = issue["id"]
        if not issue.get("request_id") or not issue.get("location_id"):
            raise CrossDocumentValidationError(
                f"Stock issue {issue_id} is missing its request or issue-location link."
            )
        issue_status = issue.get("status")
        if issue_status not in {"posted", "acknowledged"}:
            raise CrossDocumentValidationError(
                f"Stock issue {issue_id} has an invalid delivered lifecycle status."
            )
        if issue_status == "acknowledged" and not issue.get("acknowledged_at"):
            raise CrossDocumentValidationError(
                f"Acknowledged stock issue {issue_id} has no acknowledgement timestamp."
            )
        if issue_status == "posted" and issue.get("acknowledged_at") is not None:
            raise CrossDocumentValidationError(
                f"Posted stock issue {issue_id} has acknowledgement evidence before acknowledgement."
            )

        transaction_id = issue.get("stock_transaction_id")
        if not transaction_id:
            raise CrossDocumentValidationError(
                f"Posted stock issue {issue_id} has no ledger transaction link."
            )

        # Check the request relationship independently of transaction delivery.
        # The issue and request can arrive before the ledger transaction.
        request = requests.get(issue.get("request_id"))
        if request is not None:
            if request.get("company_id") != issue.get("company_id"):
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} points to a request from another company."
                )
            if request.get("status") not in {"approved", "partially_approved", "fulfilled"}:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} points to a request that was not approved."
                )

        transaction = transactions.get(transaction_id)
        if transaction is None:
            continue
        if transaction.get("transaction_type") != "issue":
            raise CrossDocumentValidationError(
                f"Stock issue {issue_id} is linked to a non-issue transaction."
            )
        if transaction.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Stock issue {issue_id} is linked to an unposted transaction."
            )
        if transaction.get("company_id") != issue.get("company_id"):
            raise CrossDocumentValidationError(
                f"Stock issue {issue_id} and its transaction belong to different companies."
            )
        movement_lines = transaction.get("lines", [])
        if not movement_lines:
            raise CrossDocumentValidationError(
                f"Posted stock issue {issue_id} has no ledger movement lines."
            )
        if request is None:
            continue

        issue_quantities_by_request_line: dict[str, Decimal] = {}
        approved_by_request_line: dict[str, Decimal] = {}
        issue_quantities_by_reservation: dict[str, Decimal] = {}
        reserved_by_reservation: dict[str, Decimal] = {}
        seen_tool_assets: set[str] = set()

        for movement in movement_lines:
            line_id = movement.get("stock_request_line_id")
            if movement.get("movement_type") != "issue" or not line_id:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} contains a movement without its request-line link."
                )
            request_root = _target_root(
                db, "inventory_stock_request", line_id, "lines[].id"
            )
            if request_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].stock_request_line_id", movement["id"],
                ):
                    continue
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} references an unknown request line."
                )
            if request_root != request["id"]:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} contains a movement from another stock request."
                )
            request_line = _line(request, line_id)
            if request_line is None:
                continue
            try:
                movement_quantity = Decimal(str(movement.get("quantity")))
                approved_quantity = Decimal(str(request_line.get("quantity_approved")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} or request line {line_id} has an invalid quantity."
                ) from exc
            issue_quantities_by_request_line[line_id] = (
                issue_quantities_by_request_line.get(line_id, Decimal("0"))
                + movement_quantity
            )
            approved_by_request_line[line_id] = approved_quantity
            item = items.get(movement.get("item_id"))
            if item is not None and (
                item.get("company_id") != issue.get("company_id")
                or movement.get("unit") != item.get("base_unit")
            ):
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} movement does not match its item company or base unit."
                )
            if item is not None and item.get("stock_method") == "full_empty_containers" and (
                movement.get("from_container_state") not in {"full", "empty"}
                or movement_quantity != movement_quantity.to_integral_value()
            ):
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} has an invalid full/empty container quantity or state."
                )
            if (
                not movement_quantity.is_finite()
                or not approved_quantity.is_finite()
                or movement_quantity <= 0
                or approved_quantity <= 0
                or movement_quantity > approved_quantity
                or movement.get("item_id") != request_line.get("item_id")
                or movement.get("unit", "").casefold() != request_line.get("unit", "").casefold()
                or movement.get("from_container_state") != request_line.get("container_state")
                or movement.get("to_container_state") is not None
                or movement.get("stock_condition") != "available"
                or movement.get("from_location_id") != issue.get("location_id")
                or movement.get("to_location_id") is not None
                or any(movement.get(field) is not None for field in (
                    "goods_receipt_line_id", "return_line_id", "transfer_line_id",
                    "transfer_receipt_line_id", "stock_count_line_id",
                    "stock_adjustment_line_id", "container_reclassification_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} movement does not match its request line and issue location."
                )

            tool_asset_id = movement.get("tool_asset_id")
            if tool_asset_id is not None:
                if movement_quantity != Decimal("1") or tool_asset_id in seen_tool_assets:
                    raise CrossDocumentValidationError(
                        f"Stock issue {issue_id} repeats a tool asset or does not issue exactly one unit."
                    )
                seen_tool_assets.add(tool_asset_id)

            reservation_id = movement.get("reservation_id")
            if reservation_id is None:
                continue
            reservation = reservations.get(reservation_id)
            if reservation is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].reservation_id", movement["id"],
                ):
                    continue
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} references an unknown reservation."
                )
            if (
                reservation.get("request_line_id") != line_id
                or reservation.get("item_id") != movement.get("item_id")
                or reservation.get("location_id") != issue.get("location_id")
                or reservation.get("unit", "").casefold() != movement.get("unit", "").casefold()
                or reservation.get("container_state") != movement.get("from_container_state")
                or reservation.get("stock_condition") != movement.get("stock_condition")
            ):
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} movement does not match its reservation."
                )
            try:
                reserved_quantity = Decimal(str(reservation.get("quantity_reserved")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock reservation {reservation_id} has an invalid quantity."
                ) from exc
            issue_quantities_by_reservation[reservation_id] = (
                issue_quantities_by_reservation.get(reservation_id, Decimal("0"))
                + movement_quantity
            )
            reserved_by_reservation[reservation_id] = reserved_quantity

        # One request line can expand into several quantity-one movements for
        # individually tracked tools. Validate the complete transaction total,
        # not just each movement independently. Historical issue totals remain
        # out of scope because prior transactions may be withheld by sync scope.
        for line_id, issued_quantity in issue_quantities_by_request_line.items():
            if issued_quantity > approved_by_request_line[line_id]:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} aggregate movements exceed the approved quantity for request line {line_id}."
                )

        # A single reservation can likewise back multiple individual-tool
        # movements in one posted issue transaction.
        for reservation_id, issued_quantity in issue_quantities_by_reservation.items():
            if issued_quantity > reserved_by_reservation[reservation_id]:
                raise CrossDocumentValidationError(
                    f"Stock issue {issue_id} aggregate movements exceed reservation {reservation_id} quantity."
                )

def validate_receipt_count_adjustment_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate posted goods receipts, stock counts and standalone adjustments."""
    relevant = {
        "inventory_item", "inventory_goods_receipt",
        "inventory_stock_count", "inventory_stock_adjustment",
        "inventory_stock_transaction",
    }
    if changed_entity_type is not None and changed_entity_type not in relevant:
        return

    transactions = {
        value["id"]: value for value in _entities(db, "inventory_stock_transaction")
    }
    items = {
        value["id"]: value for value in _entities(db, "inventory_item")
    }

    # Goods receipts post only accepted quantities. Rejected quantities never
    # create stock movements; an entirely rejected receipt has no transaction.
    for receipt in _entities(db, "inventory_goods_receipt"):
        receipt_id = receipt["id"]
        receipt_status = receipt.get("status")
        if receipt_status not in {"draft", "posted", "rejected", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Goods receipt {receipt_id} has an invalid lifecycle status."
            )
        if receipt_status == "posted" and not receipt.get("posted_at"):
            raise CrossDocumentValidationError(
                f"Posted goods receipt {receipt_id} has no posting timestamp."
            )
        if receipt_status in {"draft", "cancelled"} and receipt.get("stock_transaction_id") is not None:
            raise CrossDocumentValidationError(
                f"Unposted goods receipt {receipt_id} has a ledger transaction link."
            )
        lines = receipt.get("lines", [])
        accepted_total = Decimal("0")
        seen_line_numbers: set[int] = set()
        for line in lines:
            line_number = line.get("line_number")
            if (
                isinstance(line_number, bool)
                or not isinstance(line_number, int)
                or line_number <= 0
            ):
                raise CrossDocumentValidationError(
                    f"Goods receipt {receipt_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Goods receipt {receipt_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            try:
                quantity_received = Decimal(str(line.get("quantity_received")))
                quantity_accepted = Decimal(str(line.get("quantity_accepted")))
                quantity_rejected = Decimal(str(line.get("quantity_rejected")))
                quantity_expected = (
                    None if line.get("quantity_expected") is None
                    else Decimal(str(line.get("quantity_expected")))
                )
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Goods receipt {receipt_id} contains an invalid line quantity."
                ) from exc
            if (
                not quantity_received.is_finite()
                or not quantity_accepted.is_finite()
                or not quantity_rejected.is_finite()
                or (
                    quantity_expected is not None
                    and (not quantity_expected.is_finite() or quantity_expected < 0)
                )
                or quantity_received <= 0
                or quantity_accepted < 0
                or quantity_rejected < 0
                or quantity_accepted + quantity_rejected != quantity_received
                or not isinstance(line.get("unit"), str)
                or not line["unit"].strip()
                or not line.get("item_id")
                or line.get("stock_condition") not in {"available", "quarantined"}
                or line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Goods receipt {receipt_id} line does not reconcile received, accepted and rejected quantities."
                )
            item = items.get(line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != receipt.get("company_id")
                    or line.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Goods receipt {receipt_id} line does not match its item company or base unit."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    line.get("container_state") not in {"full", "empty"}
                    or any(
                        quantity is not None and quantity != quantity.to_integral_value()
                        for quantity in (
                            quantity_expected, quantity_received,
                            quantity_accepted, quantity_rejected,
                        )
                    )
                ):
                    raise CrossDocumentValidationError(
                        f"Goods receipt {receipt_id} has an invalid full/empty container quantity or state."
                    )
            accepted_total += quantity_accepted
        transaction_id = receipt.get("stock_transaction_id")
        if receipt.get("status") == "posted" and not transaction_id:
            raise CrossDocumentValidationError(
                f"Posted goods receipt {receipt_id} has no ledger transaction link."
            )
        if receipt.get("status") == "rejected":
            if accepted_total != 0 or transaction_id is not None:
                raise CrossDocumentValidationError(
                    f"Rejected goods receipt {receipt_id} contains accepted stock or a ledger transaction."
                )
            continue
        if not transaction_id:
            continue
        transaction = transactions.get(transaction_id)
        if transaction is None:
            continue
        if transaction.get("transaction_type") != "receipt":
            raise CrossDocumentValidationError(
                f"Goods receipt {receipt_id} is linked to a non-receipt transaction."
            )
        if transaction.get("company_id") != receipt.get("company_id"):
            raise CrossDocumentValidationError(
                f"Goods receipt {receipt_id} and its transaction belong to different companies."
            )
        if receipt.get("status") == "posted" and transaction.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Posted goods receipt {receipt_id} is linked to an unposted transaction."
            )
        if transaction.get("status") != "posted":
            continue
        expected = {
            line["id"]: line for line in lines
            if Decimal(str(line.get("quantity_accepted", "0"))) > 0
        }
        movements = transaction.get("lines", [])
        if len(movements) != len(expected):
            raise CrossDocumentValidationError(
                f"Posted receipt transaction for {receipt_id} does not contain exactly one movement per accepted receipt line."
            )
        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movements:
            line_id = movement.get("goods_receipt_line_id")
            if movement.get("movement_type") != "receipt" or not line_id:
                raise CrossDocumentValidationError(
                    f"Posted receipt transaction for {receipt_id} contains a movement without a goods-receipt line link."
                )
            target_root = _target_root(
                db, "inventory_goods_receipt", line_id, "lines[].id"
            )
            if target_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].goods_receipt_line_id", movement["id"],
                ):
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Posted receipt transaction for {receipt_id} references an unknown receipt line."
                )
            if target_root != receipt_id:
                raise CrossDocumentValidationError(
                    f"Receipt transaction for {receipt_id} contains a movement from another receipt."
                )
            source = expected.get(line_id)
            if source is None:
                raise CrossDocumentValidationError(
                    f"Receipt transaction for {receipt_id} includes a line with no accepted quantity."
                )
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Receipt transaction for {receipt_id} repeats an accepted receipt line."
                )
            matched.add(line_id)
            if (
                movement.get("item_id") != source.get("item_id")
                or movement.get("quantity") != source.get("quantity_accepted")
                or movement.get("unit") != source.get("unit")
                or movement.get("stock_condition") != source.get("stock_condition")
                or movement.get("to_container_state") != source.get("container_state")
                or movement.get("from_container_state") is not None
                or movement.get("from_location_id") is not None
                or movement.get("to_location_id") != receipt.get("location_id")
                or any(movement.get(field) is not None for field in (
                    "tool_asset_id", "stock_request_line_id", "reservation_id",
                    "return_line_id", "transfer_line_id", "transfer_receipt_line_id",
                    "stock_count_line_id", "stock_adjustment_line_id",
                    "container_reclassification_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Receipt movement for {receipt_id} does not match its accepted source line and receiving location."
                )
        if not delivery_incomplete and matched != set(expected):
            raise CrossDocumentValidationError(
                f"Posted receipt transaction for {receipt_id} does not match every accepted line exactly once."
            )

    # A stock count with no variance is legitimately posted without a ledger
    # transaction. Otherwise exactly one adjustment movement represents each
    # non-zero variance; zero-variance lines must never create movements.
    for count in _entities(db, "inventory_stock_count"):
        count_id = count["id"]
        count_status = count.get("status")
        if count_status not in {"draft", "reviewed", "posted", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Stock count {count_id} has an invalid lifecycle status."
            )
        if count_status in {"reviewed", "posted"} and not count.get("reviewed_at"):
            raise CrossDocumentValidationError(
                f"Reviewed stock count {count_id} has no review timestamp."
            )
        if count_status == "posted" and not count.get("posted_at"):
            raise CrossDocumentValidationError(
                f"Posted stock count {count_id} has no posting timestamp."
            )
        if count_status != "posted" and count.get("posted_transaction_id") is not None:
            raise CrossDocumentValidationError(
                f"Unposted stock count {count_id} has a posting transaction link."
            )
        lines = count.get("lines", [])
        variances: dict[str, dict[str, Any]] = {}
        count_buckets: set[tuple[Any, Any, Any]] = set()
        seen_line_numbers: set[int] = set()
        for line in lines:
            line_id = line.get("id")
            line_number = line.get("line_number")
            if (
                isinstance(line_number, bool)
                or not isinstance(line_number, int)
                or line_number <= 0
            ):
                raise CrossDocumentValidationError(
                    f"Stock count {count_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Stock count {count_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            bucket = (
                line.get("item_id"), line.get("stock_condition"),
                line.get("container_state"),
            )
            if bucket in count_buckets:
                raise CrossDocumentValidationError(
                    f"Stock count {count_id} repeats an item condition/container bucket."
                )
            count_buckets.add(bucket)
            try:
                system_quantity = Decimal(str(line.get("system_quantity")))
                counted_quantity = Decimal(str(line.get("counted_quantity")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock count {count_id} contains an invalid quantity."
                ) from exc
            if (
                not system_quantity.is_finite()
                or not counted_quantity.is_finite()
                or system_quantity < 0
                or counted_quantity < 0
                or not isinstance(line.get("unit"), str)
                or not line["unit"].strip()
                or not line.get("item_id")
                or line.get("stock_condition") not in {"available", "quarantined", "damaged"}
                or line.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Stock count {count_id} contains an invalid quantity or line detail."
                )
            item = items.get(line.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != count.get("company_id")
                    or line.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Stock count {count_id} line does not match its item company or base unit."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    line.get("container_state") not in {"full", "empty"}
                    or system_quantity != system_quantity.to_integral_value()
                    or counted_quantity != counted_quantity.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Stock count {count_id} has an invalid full/empty container quantity or state."
                    )
            if count_status == "posted" and counted_quantity != system_quantity:
                variances[line_id] = line
        if count_status != "posted":
            continue
        transaction_id = count.get("posted_transaction_id")
        if not transaction_id:
            if variances:
                raise CrossDocumentValidationError(
                    f"Posted stock count {count_id} has variances but no adjustment transaction."
                )
            continue
        transaction = transactions.get(transaction_id)
        if transaction is None:
            continue
        if transaction.get("transaction_type") != "adjustment":
            raise CrossDocumentValidationError(
                f"Stock count {count_id} is linked to a non-adjustment transaction."
            )
        if transaction.get("company_id") != count.get("company_id"):
            raise CrossDocumentValidationError(
                f"Stock count {count_id} and its transaction belong to different companies."
            )
        if transaction.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Posted stock count {count_id} is linked to an unposted adjustment transaction."
            )
        movements = transaction.get("lines", [])
        if len(movements) != len(variances) or not variances:
            raise CrossDocumentValidationError(
                f"Stock count transaction for {count_id} does not contain exactly one movement per non-zero variance."
            )
        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movements:
            line_id = movement.get("stock_count_line_id")
            if not line_id or movement.get("movement_type") not in {"adjustment_in", "adjustment_out"}:
                raise CrossDocumentValidationError(
                    f"Stock count transaction for {count_id} contains a movement without a count-line adjustment link."
                )
            target_root = _target_root(
                db, "inventory_stock_count", line_id, "lines[].id"
            )
            if target_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].stock_count_line_id", movement["id"],
                ):
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Stock count transaction for {count_id} references an unknown count line."
                )
            if target_root != count_id:
                raise CrossDocumentValidationError(
                    f"Stock count transaction for {count_id} contains a movement from another count."
                )
            source = variances.get(line_id)
            if source is None:
                raise CrossDocumentValidationError(
                    f"Stock count transaction for {count_id} includes a zero-variance or unknown count line."
                )
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Stock count transaction for {count_id} repeats a variance line."
                )
            matched.add(line_id)
            variance = (
                Decimal(str(source["counted_quantity"]))
                - Decimal(str(source["system_quantity"]))
            )
            inbound = variance > 0
            if (
                movement.get("item_id") != source.get("item_id")
                or movement.get("quantity") != format(abs(variance), ".3f")
                or movement.get("unit") != source.get("unit")
                or movement.get("stock_condition") != source.get("stock_condition")
                or movement.get("movement_type") != ("adjustment_in" if inbound else "adjustment_out")
                or movement.get("from_location_id") != (None if inbound else count.get("location_id"))
                or movement.get("to_location_id") != (count.get("location_id") if inbound else None)
                or movement.get("from_container_state") != (None if inbound else source.get("container_state"))
                or movement.get("to_container_state") != (source.get("container_state") if inbound else None)
                or any(movement.get(field) is not None for field in (
                    "tool_asset_id", "goods_receipt_line_id", "stock_request_line_id",
                    "reservation_id", "return_line_id", "transfer_line_id",
                    "transfer_receipt_line_id", "stock_adjustment_line_id",
                    "container_reclassification_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Count adjustment movement for {count_id} does not match its non-zero variance and location."
                )
        if not delivery_incomplete and matched != set(variances):
            raise CrossDocumentValidationError(
                f"Stock count transaction for {count_id} does not reconcile every non-zero variance exactly once."
            )

    # Standalone adjustments have one movement per source line. Their direction
    # determines whether stock enters or leaves the authorised location.
    for adjustment in _entities(db, "inventory_stock_adjustment"):
        adjustment_id = adjustment["id"]
        adjustment_status = adjustment.get("status")
        if adjustment_status not in {"draft", "reviewed", "posted", "cancelled"}:
            raise CrossDocumentValidationError(
                f"Stock adjustment {adjustment_id} has an invalid lifecycle status."
            )
        if adjustment_status in {"reviewed", "posted"} and not adjustment.get("reviewed_at"):
            raise CrossDocumentValidationError(
                f"Reviewed stock adjustment {adjustment_id} has no review timestamp."
            )
        if adjustment_status == "posted" and not adjustment.get("posted_at"):
            raise CrossDocumentValidationError(
                f"Posted stock adjustment {adjustment_id} has no posting timestamp."
            )
        reason_code = adjustment.get("reason_code")
        if reason_code not in {
            "found_stock", "loss", "write_off", "correction", "opening_balance", "other"
        }:
            raise CrossDocumentValidationError(
                f"Stock adjustment {adjustment_id} has an invalid reason code."
            )
        allowed_directions = {
            "found_stock": {"increase"},
            "opening_balance": {"increase"},
            "loss": {"decrease"},
            "write_off": {"decrease"},
            "correction": {"increase", "decrease"},
            "other": {"increase", "decrease"},
        }[reason_code]
        adjustment_buckets: set[tuple[Any, Any, Any, Any, Any]] = set()
        seen_line_numbers: set[int] = set()
        for source in adjustment.get("lines", []):
            line_number = source.get("line_number")
            if (
                isinstance(line_number, bool)
                or not isinstance(line_number, int)
                or line_number <= 0
            ):
                raise CrossDocumentValidationError(
                    f"Stock adjustment {adjustment_id} has an invalid line number."
                )
            if line_number in seen_line_numbers:
                raise CrossDocumentValidationError(
                    f"Stock adjustment {adjustment_id} repeats a line number."
                )
            seen_line_numbers.add(line_number)
            bucket = (
                source.get("item_id"), source.get("direction"),
                source.get("stock_condition"), source.get("container_state"),
                source.get("unit"),
            )
            if bucket in adjustment_buckets:
                raise CrossDocumentValidationError(
                    f"Stock adjustment {adjustment_id} repeats an item adjustment bucket."
                )
            adjustment_buckets.add(bucket)
            try:
                source_quantity = Decimal(str(source.get("quantity")))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise CrossDocumentValidationError(
                    f"Stock adjustment {adjustment_id} contains an invalid line quantity."
                ) from exc
            if (
                not source_quantity.is_finite()
                or source_quantity <= 0
                or source.get("direction") not in allowed_directions
                or not isinstance(source.get("unit"), str)
                or not source["unit"].strip()
                or not source.get("item_id")
                or source.get("stock_condition") not in {"available", "quarantined", "damaged"}
                or source.get("container_state") not in {None, "full", "empty"}
            ):
                raise CrossDocumentValidationError(
                    f"Stock adjustment {adjustment_id} contains an invalid line quantity or detail."
                )
            item = items.get(source.get("item_id"))
            if item is not None:
                if (
                    item.get("company_id") != adjustment.get("company_id")
                    or source.get("unit") != item.get("base_unit")
                ):
                    raise CrossDocumentValidationError(
                        f"Stock adjustment {adjustment_id} line does not match its item company or base unit."
                    )
                if item.get("stock_method") == "full_empty_containers" and (
                    source.get("container_state") not in {"full", "empty"}
                    or source_quantity != source_quantity.to_integral_value()
                ):
                    raise CrossDocumentValidationError(
                        f"Stock adjustment {adjustment_id} has an invalid full/empty container quantity or state."
                    )
        transaction_id = adjustment.get("posted_transaction_id")
        if adjustment.get("status") == "posted" and not transaction_id:
            raise CrossDocumentValidationError(
                f"Posted stock adjustment {adjustment_id} has no ledger transaction link."
            )
        if adjustment.get("status") != "posted" and transaction_id is not None:
            raise CrossDocumentValidationError(
                f"Unposted stock adjustment {adjustment_id} has a posting transaction link."
            )
        if not transaction_id:
            continue
        transaction = transactions.get(transaction_id)
        if transaction is None:
            continue
        if transaction.get("transaction_type") != "adjustment":
            raise CrossDocumentValidationError(
                f"Stock adjustment {adjustment_id} is linked to a non-adjustment transaction."
            )
        if transaction.get("company_id") != adjustment.get("company_id"):
            raise CrossDocumentValidationError(
                f"Stock adjustment {adjustment_id} and its transaction belong to different companies."
            )
        if adjustment.get("status") == "posted" and transaction.get("status") != "posted":
            raise CrossDocumentValidationError(
                f"Posted stock adjustment {adjustment_id} is linked to an unposted transaction."
            )
        if transaction.get("status") != "posted":
            continue
        source_lines = adjustment.get("lines", [])
        movements = transaction.get("lines", [])
        if not source_lines or len(movements) != len(source_lines):
            raise CrossDocumentValidationError(
                f"Posted adjustment transaction for {adjustment_id} does not contain exactly one movement per adjustment line."
            )
        matched: set[str] = set()
        delivery_incomplete = False
        for movement in movements:
            line_id = movement.get("stock_adjustment_line_id")
            if not line_id or movement.get("movement_type") not in {"adjustment_in", "adjustment_out"}:
                raise CrossDocumentValidationError(
                    f"Posted adjustment transaction for {adjustment_id} contains a movement without an adjustment-line link."
                )
            target_root = _target_root(
                db, "inventory_stock_adjustment", line_id, "lines[].id"
            )
            if target_root is None:
                if _pending_source_target(
                    db, "inventory_stock_transaction", transaction_id,
                    "lines[].stock_adjustment_line_id", movement["id"],
                ):
                    delivery_incomplete = True
                    continue
                raise CrossDocumentValidationError(
                    f"Posted adjustment transaction for {adjustment_id} references an unknown adjustment line."
                )
            if target_root != adjustment_id:
                raise CrossDocumentValidationError(
                    f"Adjustment transaction for {adjustment_id} contains a movement from another adjustment."
                )
            source = _line(adjustment, line_id)
            if source is None:
                continue
            if line_id in matched:
                raise CrossDocumentValidationError(
                    f"Adjustment transaction for {adjustment_id} repeats an adjustment line."
                )
            matched.add(line_id)
            inbound = source.get("direction") == "increase"
            if (
                movement.get("item_id") != source.get("item_id")
                or movement.get("quantity") != source.get("quantity")
                or movement.get("unit") != source.get("unit")
                or movement.get("stock_condition") != source.get("stock_condition")
                or movement.get("movement_type") != ("adjustment_in" if inbound else "adjustment_out")
                or movement.get("from_location_id") != (None if inbound else adjustment.get("location_id"))
                or movement.get("to_location_id") != (adjustment.get("location_id") if inbound else None)
                or movement.get("from_container_state") != (None if inbound else source.get("container_state"))
                or movement.get("to_container_state") != (source.get("container_state") if inbound else None)
                or any(movement.get(field) is not None for field in (
                    "tool_asset_id", "goods_receipt_line_id", "stock_request_line_id",
                    "reservation_id", "return_line_id", "transfer_line_id",
                    "transfer_receipt_line_id", "stock_count_line_id",
                    "container_reclassification_line_id",
                ))
            ):
                raise CrossDocumentValidationError(
                    f"Adjustment movement for {adjustment_id} does not match its source line and direction."
                )
        if not delivery_incomplete and matched != {line["id"] for line in source_lines}:
            raise CrossDocumentValidationError(
                f"Posted adjustment transaction for {adjustment_id} does not match every adjustment line exactly once."
            )


def validate_task_relationship_documents(
    db: Any, *, changed_entity_type: str | None = None
) -> None:
    """Validate project ownership across delivered Task child aggregates.

    The reference index verifies that each Task target exists and belongs to
    the same company. These checks enforce the additional composite invariant
    that each child and both endpoints of a dependency belong to the same
    project. A target that is not currently available is left to the durable
    reference index's required/pending rules.
    """
    relevant = {
        "task", "task_status_history", "task_assignment_history",
        "task_contributor", "task_dependency", "task_workforce_requirement",
    }
    if changed_entity_type is not None and changed_entity_type not in relevant:
        return

    child_types = (
        "task_status_history", "task_assignment_history",
        "task_contributor", "task_workforce_requirement",
    )
    for entity_type in child_types:
        for child in _entities(db, entity_type):
            task = _entity(db, "task", child["task_id"])
            if task is None:
                continue
            if child.get("project_id") != task.get("project_id"):
                raise CrossDocumentValidationError(
                    f"{entity_type} {child['id']} and its task belong to different projects."
                )

    for dependency in _entities(db, "task_dependency"):
        project_id = dependency.get("project_id")
        for field in ("dependent_task_id", "prerequisite_task_id"):
            task = _entity(db, "task", dependency[field])
            if task is None:
                continue
            if task.get("project_id") != project_id:
                raise CrossDocumentValidationError(
                    f"Task dependency {dependency['id']} references a task from another project."
                )

    # The backend contributor and assignment APIs prohibit an employee from
    # being both the accountable owner and an active contributor on one Task.
    # Compare only references that the GM projection explicitly marks visible;
    # a redacted UUID is not evidence of either equality or inequality.
    for contributor in _entities(db, "task_contributor"):
        if contributor.get("ended_at") is not None:
            continue
        task = _entity(db, "task", contributor["task_id"])
        if task is None:
            continue
        if (
            task.get("responsible_employee_visibility") == "visible"
            and contributor.get("employee_visibility") == "visible"
            and task.get("responsible_employee_id") is not None
            and contributor.get("employee_id") is not None
            and task["responsible_employee_id"] == contributor["employee_id"]
        ):
            raise CrossDocumentValidationError(
                f"Task contributor {contributor['id']} is also the accountable owner of its task."
            )
