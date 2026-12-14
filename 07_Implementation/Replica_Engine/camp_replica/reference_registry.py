"""Declarative inventory reference map for GM replica validation.

This module records relationships proven by the backend inventory models.
It deliberately does not enforce target existence yet: a reference may cross
aggregate event boundaries, and enforcement needs snapshot/delta-aware rules.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ReferenceSpec:
    source_entity: str
    source_path: str
    target_entity: str
    target_path: str
    scope_key: str
    nullable: bool | None = None
    notes: str = ""


# Paths use [] to denote a nested aggregate child. scope_key describes the
# strongest identity constraint confirmed by the backend model:
#   company       target belongs to the same company
#   company_item  target belongs to the same company and same inventory item
#
# This is a mapping, not an instruction to reject a missing target during
# individual event application. Target existence timing is a separate policy.
INVENTORY_STOCK_TRANSACTION_REFERENCES: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].item_id",
        "inventory_item", "id", "company", nullable=False,
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].from_location_id",
        "inventory_location", "id", "company",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].to_location_id",
        "inventory_location", "id", "company",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].tool_asset_id",
        "inventory_tool_asset", "id", "company",
        notes=(
            "The backend FK proves company identity. The model does not add "
            "a composite item FK between the asset and movement line; do not "
            "silently strengthen this to same-item without auditing services."
        ),
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].goods_receipt_line_id",
        "inventory_goods_receipt", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_request_line_id",
        "inventory_stock_request", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].reservation_id",
        "inventory_stock_reservation", "id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].return_line_id",
        "inventory_stock_return", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].transfer_line_id",
        "inventory_stock_transfer", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].transfer_receipt_line_id",
        "inventory_stock_transfer_receipt", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_count_line_id",
        "inventory_stock_count", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].stock_adjustment_line_id",
        "inventory_stock_adjustment", "lines[].id", "company_item",
    ),
    ReferenceSpec(
        "inventory_stock_transaction", "lines[].container_reclassification_line_id",
        "inventory_container_reclassification", "lines[].id", "company_item",
    ),
)

# Reverse links from warehouse source-document roots to their posted movement
# aggregate. These are lifecycle-dependent: nullable links are expected before
# posting/dispatch, while the non-nullable delivery fields are emitted only
# once their posting workflow has created the movement transaction.
INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES: tuple[ReferenceSpec, ...] = (
    ReferenceSpec(
        "inventory_goods_receipt", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by goods-receipt posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_count", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by count posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_adjustment", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by adjustment posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_container_reclassification", "posted_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Set by reclassification posting; nullable before posting.",
    ),
    ReferenceSpec(
        "inventory_stock_issue", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered issue aggregate.",
    ),
    ReferenceSpec(
        "inventory_stock_return", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered return aggregate.",
    ),
    ReferenceSpec(
        "inventory_stock_transfer", "dispatch_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=True,
        notes="Required after dispatch; nullable for draft/cancelled transfers.",
    ),
    ReferenceSpec(
        "inventory_stock_transfer_receipt", "stock_transaction_id",
        "inventory_stock_transaction", "id", "company", nullable=False,
        notes="Required in the delivered posted receipt aggregate.",
    ),
)

ALL_INVENTORY_REFERENCE_SPECS: tuple[ReferenceSpec, ...] = (
    INVENTORY_STOCK_TRANSACTION_REFERENCES
    + INVENTORY_STOCK_DOCUMENT_TRANSACTION_REFERENCES
)



def validate_reference_registry(
    specs: tuple[ReferenceSpec, ...] = ALL_INVENTORY_REFERENCE_SPECS,
) -> None:
    """Fail fast on malformed or duplicate declarative reference entries."""
    seen: set[tuple[str, str]] = set()
    for spec in specs:
        if not isinstance(spec, ReferenceSpec):
            raise ValueError("Reference registry entries must be ReferenceSpec values.")
        key = (spec.source_entity, spec.source_path)
        if key in seen:
            raise ValueError(f"Duplicate reference declaration: {key!r}")
        seen.add(key)
        if not spec.source_entity or not spec.target_entity:
            raise ValueError("Reference source and target entities must be non-empty.")
        if not spec.source_path or not spec.target_path:
            raise ValueError("Reference source and target paths must be non-empty.")
        if spec.scope_key not in {"company", "company_item"}:
            raise ValueError(f"Unsupported reference scope key: {spec.scope_key!r}")
        if spec.nullable is not None and not isinstance(spec.nullable, bool):
            raise ValueError("Reference nullability must be boolean or explicitly unclassified.")
