import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db_base import Base
from app.models.core import TimestampMixin


class InventoryItem(TimestampMixin, Base):
    """One central stock identity, independent of camp or storage location."""

    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_item_id_company"),
        UniqueConstraint("company_id", "item_code", name="uq_inventory_item_company_code"),
        CheckConstraint("item_code = upper(item_code)", name="ck_inventory_item_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_inventory_item_name_nonempty"),
        CheckConstraint("length(trim(category)) > 0", name="ck_inventory_item_category_nonempty"),
        CheckConstraint("length(trim(base_unit)) > 0", name="ck_inventory_item_unit_nonempty"),
        CheckConstraint("stock_method IN ('quantity', 'volume', 'full_empty_containers', 'individual_asset', 'periodic_count')", name="ck_inventory_item_stock_method"),
        CheckConstraint("minimum_stock_threshold IS NULL OR minimum_stock_threshold >= 0", name="ck_inventory_item_minimum_nonnegative"),
        CheckConstraint("container_capacity_litres IS NULL OR container_capacity_litres > 0", name="ck_inventory_item_container_capacity_positive"),
        CheckConstraint("stock_method <> 'full_empty_containers' OR (base_unit = 'drum' AND container_capacity_litres IS NOT NULL)", name="ck_inventory_item_full_empty_container_setup"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_item_creator_membership"),
        Index("ix_inventory_item_company_category_active", "company_id", "category", "is_active"),
        Index("uq_inventory_item_manufacturer_part", "company_id", "manufacturer", "manufacturer_part_number", unique=True, postgresql_where=text("manufacturer_part_number IS NOT NULL")),
        Index("uq_inventory_item_barcode", "company_id", "barcode", unique=True, postgresql_where=text("barcode IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    item_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(160))
    manufacturer_part_number: Mapped[str | None] = mapped_column(String(120))
    barcode: Mapped[str | None] = mapped_column(String(120))
    stock_method: Mapped[str] = mapped_column(String(30), nullable=False)
    base_unit: Mapped[str] = mapped_column(String(30), nullable=False)
    package_description: Mapped[str | None] = mapped_column(String(180))
    container_capacity_litres: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    minimum_stock_threshold: Mapped[Decimal | None] = mapped_column(Numeric(16, 3))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class InventoryLocation(TimestampMixin, Base):
    """Physical stock location; may be a warehouse, workshop or project delivery point."""

    __tablename__ = "inventory_locations"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_location_id_company"),
        UniqueConstraint("company_id", "location_code", name="uq_inventory_location_company_code"),
        ForeignKeyConstraint(["parent_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_location_parent_company"),
        ForeignKeyConstraint(["site_id", "company_id"], ["sites.id", "sites.company_id"], name="fk_inventory_location_site_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_location_project_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_location_creator_membership"),
        CheckConstraint("location_code = upper(location_code)", name="ck_inventory_location_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_inventory_location_name_nonempty"),
        CheckConstraint("location_type IN ('warehouse', 'storage_area', 'shelf', 'workshop', 'project_site', 'vehicle', 'other')", name="ck_inventory_location_type"),
        CheckConstraint("parent_location_id IS NULL OR parent_location_id <> id", name="ck_inventory_location_not_own_parent"),
        CheckConstraint("location_type <> 'project_site' OR project_id IS NOT NULL", name="ck_inventory_project_site_requires_project"),
        Index("ix_inventory_location_company_type_active", "company_id", "location_type", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    location_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    location_type: Mapped[str] = mapped_column(String(30), nullable=False)
    parent_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    site_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class InventoryStockTransaction(TimestampMixin, Base):
    """Immutable posted stock movement document; corrections use new movements."""

    __tablename__ = "inventory_stock_transactions"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_transaction_id_company"),
        UniqueConstraint("company_id", "transaction_code", name="uq_inventory_stock_transaction_company_code"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transaction_creator_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transaction_poster_membership"),
        ForeignKeyConstraint(["voided_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transaction_voider_membership"),
        CheckConstraint("transaction_code = upper(transaction_code)", name="ck_inventory_stock_transaction_code_upper"),
        CheckConstraint("transaction_type IN ('receipt', 'issue', 'transfer', 'adjustment', 'return', 'consumption', 'container_reclassification')", name="ck_inventory_stock_transaction_type"),
        CheckConstraint("status IN ('draft', 'posted', 'voided')", name="ck_inventory_stock_transaction_status"),
        CheckConstraint("(status = 'posted' AND posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL) OR status <> 'posted'", name="ck_inventory_stock_transaction_posted_evidence"),
        CheckConstraint("(status = 'voided' AND voided_at IS NOT NULL AND voided_by_user_id IS NOT NULL AND void_reason IS NOT NULL AND length(trim(void_reason)) > 0) OR status <> 'voided'", name="ck_inventory_stock_transaction_void_evidence"),
        Index("ix_inventory_stock_transaction_company_status_date", "company_id", "status", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transaction_code: Mapped[str] = mapped_column(String(60), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(160))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    voided_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    void_reason: Mapped[str | None] = mapped_column(Text)

    # Read-only aggregate navigation for the immutable posted movement feed.
    lines: Mapped[list["InventoryStockTransactionLine"]] = relationship(
        "InventoryStockTransactionLine",
        order_by="InventoryStockTransactionLine.line_number",
        viewonly=True,
    )


class InventoryStockTransactionLine(Base):
    """One physical stock movement, with from/to locations and container states."""

    __tablename__ = "inventory_stock_transaction_lines"
    __table_args__ = (
        UniqueConstraint("company_id", "transaction_id", "line_number", name="uq_inventory_stock_transaction_line_number"),
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_transaction_line_id_company"),
        ForeignKeyConstraint(["tool_asset_id", "company_id"], ["inventory_tool_assets.id", "inventory_tool_assets.company_id"], name="fk_inventory_stock_line_tool_asset_company"),
        ForeignKeyConstraint(["transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_line_transaction_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_line_item_company"),
        ForeignKeyConstraint(["from_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_line_from_location_company"),
        ForeignKeyConstraint(["to_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_line_to_location_company"),
        ForeignKeyConstraint(["goods_receipt_line_id", "company_id", "item_id"], ["inventory_goods_receipt_lines.id", "inventory_goods_receipt_lines.company_id", "inventory_goods_receipt_lines.item_id"], name="fk_inventory_stock_line_goods_receipt_line"),
        ForeignKeyConstraint(["stock_request_line_id", "company_id", "item_id"], ["inventory_stock_request_lines.id", "inventory_stock_request_lines.company_id", "inventory_stock_request_lines.item_id"], name="fk_inventory_stock_line_request_line"),
        ForeignKeyConstraint(["reservation_id", "company_id", "item_id"], ["inventory_stock_reservations.id", "inventory_stock_reservations.company_id", "inventory_stock_reservations.item_id"], name="fk_inventory_stock_line_reservation"),
        ForeignKeyConstraint(["return_line_id", "company_id", "item_id"], ["inventory_stock_return_lines.id", "inventory_stock_return_lines.company_id", "inventory_stock_return_lines.item_id"], name="fk_inventory_stock_line_return_line"),
        ForeignKeyConstraint(["transfer_line_id", "company_id", "item_id"], ["inventory_stock_transfer_lines.id", "inventory_stock_transfer_lines.company_id", "inventory_stock_transfer_lines.item_id"], name="fk_inventory_stock_line_transfer_line"),
        ForeignKeyConstraint(["transfer_receipt_line_id", "company_id", "item_id"], ["inventory_stock_transfer_receipt_lines.id", "inventory_stock_transfer_receipt_lines.company_id", "inventory_stock_transfer_receipt_lines.item_id"], name="fk_inventory_stock_line_transfer_receipt_line"),
        ForeignKeyConstraint(["stock_count_line_id", "company_id", "item_id"], ["inventory_stock_count_lines.id", "inventory_stock_count_lines.company_id", "inventory_stock_count_lines.item_id"], name="fk_inventory_stock_line_count_line"),
        ForeignKeyConstraint(["stock_adjustment_line_id", "company_id", "item_id"], ["inventory_stock_adjustment_lines.id", "inventory_stock_adjustment_lines.company_id", "inventory_stock_adjustment_lines.item_id"], name="fk_inventory_stock_line_adjustment_line"),
        ForeignKeyConstraint(["container_reclassification_line_id", "company_id", "item_id"], ["inventory_container_reclassification_lines.id", "inventory_container_reclassification_lines.company_id", "inventory_container_reclassification_lines.item_id"], name="fk_inventory_stock_line_container_reclassification_line"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_line_number_positive"),
        CheckConstraint("quantity > 0", name="ck_inventory_stock_line_quantity_positive"),
        CheckConstraint("tool_asset_id IS NULL OR quantity = 1", name="ck_inventory_stock_line_tool_asset_quantity_one"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_line_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_line_condition"),
        CheckConstraint("movement_type IN ('receipt', 'issue', 'transfer', 'adjustment_in', 'adjustment_out', 'return', 'consumption', 'container_reclassify')", name="ck_inventory_stock_line_movement_type"),
        CheckConstraint("(movement_type IN ('receipt', 'return', 'adjustment_in') AND from_location_id IS NULL AND to_location_id IS NOT NULL) OR (movement_type IN ('issue', 'consumption', 'adjustment_out') AND from_location_id IS NOT NULL AND to_location_id IS NULL) OR (movement_type = 'transfer' AND from_location_id IS NOT NULL AND to_location_id IS NOT NULL AND from_location_id <> to_location_id) OR (movement_type = 'container_reclassify' AND from_location_id IS NOT NULL AND from_location_id = to_location_id)", name="ck_inventory_stock_line_location_shape"),
        CheckConstraint("from_location_id IS NULL OR to_location_id IS NULL OR from_location_id <> to_location_id OR movement_type = 'container_reclassify'", name="ck_inventory_stock_line_location_difference"),
        CheckConstraint("(from_container_state IS NULL OR from_container_state IN ('full', 'empty')) AND (to_container_state IS NULL OR to_container_state IN ('full', 'empty'))", name="ck_inventory_stock_line_container_state"),
        CheckConstraint("movement_type <> 'container_reclassify' OR (from_container_state IS NOT NULL AND to_container_state IS NOT NULL AND from_container_state <> to_container_state)", name="ck_inventory_stock_line_container_reclassify_states"),
        CheckConstraint("(movement_type = 'return' AND return_line_id IS NOT NULL) OR (movement_type <> 'return' AND return_line_id IS NULL)", name="ck_inventory_stock_line_return_link"),
        CheckConstraint("(transfer_line_id IS NULL OR (movement_type = 'issue' AND transfer_receipt_line_id IS NULL)) AND (transfer_receipt_line_id IS NULL OR (movement_type = 'receipt' AND transfer_line_id IS NULL))", name="ck_inventory_stock_line_transfer_link"),
        CheckConstraint("stock_count_line_id IS NULL OR movement_type IN ('adjustment_in', 'adjustment_out')", name="ck_inventory_stock_line_count_link"),
        CheckConstraint("stock_adjustment_line_id IS NULL OR movement_type IN ('adjustment_in', 'adjustment_out')", name="ck_inventory_stock_line_adjustment_link"),
        CheckConstraint("container_reclassification_line_id IS NULL OR movement_type = 'container_reclassify'", name="ck_inventory_stock_line_container_reclassification_link"),
        Index("uq_inventory_stock_line_container_reclassification_line", "container_reclassification_line_id", unique=True, postgresql_where=text("container_reclassification_line_id IS NOT NULL")),
        CheckConstraint("stock_count_line_id IS NULL OR stock_adjustment_line_id IS NULL", name="ck_inventory_stock_line_single_adjustment_source"),
        Index("uq_inventory_stock_line_adjustment_line", "stock_adjustment_line_id", unique=True, postgresql_where=text("stock_adjustment_line_id IS NOT NULL")),
        Index("uq_inventory_stock_line_count_line", "stock_count_line_id", unique=True, postgresql_where=text("stock_count_line_id IS NOT NULL")),
        Index("ix_inventory_stock_line_item_locations", "company_id", "item_id", "from_location_id", "to_location_id"),
        Index("uq_inventory_stock_line_transaction_tool_asset", "company_id", "transaction_id", "tool_asset_id", unique=True, postgresql_where=text("tool_asset_id IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    movement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    from_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    to_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    from_container_state: Mapped[str | None] = mapped_column(String(10))
    to_container_state: Mapped[str | None] = mapped_column(String(10))
    goods_receipt_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stock_request_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    return_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    transfer_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    transfer_receipt_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stock_count_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stock_adjustment_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    container_reclassification_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    tool_asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class InventoryStockCount(TimestampMixin, Base):
    """Physical count session; posting adjustments remains a separate transaction."""

    __tablename__ = "inventory_stock_counts"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_count_id_company"),
        UniqueConstraint("company_id", "count_code", name="uq_inventory_stock_count_company_code"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_count_location_company"),
        ForeignKeyConstraint(["counted_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_count_employee_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_count_creator_membership"),
        ForeignKeyConstraint(["reviewed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_count_reviewer_membership"),
        ForeignKeyConstraint(["posted_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_count_post_transaction_company"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_count_poster_membership"),
        CheckConstraint("count_code = upper(count_code)", name="ck_inventory_stock_count_code_upper"),
        CheckConstraint("status IN ('draft', 'reviewed', 'posted', 'cancelled')", name="ck_inventory_stock_count_status"),
        CheckConstraint("(status NOT IN ('reviewed', 'posted') OR (reviewed_at IS NOT NULL AND reviewed_by_user_id IS NOT NULL))", name="ck_inventory_stock_count_review_evidence"),
        CheckConstraint("status <> 'posted' OR (posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL)", name="ck_inventory_stock_count_post_transaction"),
        Index("ix_inventory_stock_count_location_status", "company_id", "location_id", "status", "counted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    count_code: Mapped[str] = mapped_column(String(60), nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    counted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    counted_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)

    lines: Mapped[list["InventoryStockCountLine"]] = relationship(
        "InventoryStockCountLine", order_by="InventoryStockCountLine.line_number", viewonly=True
    )


class InventoryStockCountLine(Base):
    """Physical count snapshot, preserving system and observed quantities."""

    __tablename__ = "inventory_stock_count_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_count_line_identity"),
        UniqueConstraint("company_id", "count_id", "line_number", name="uq_inventory_stock_count_line_number"),
        Index("uq_inventory_stock_count_line_item_no_container", "company_id", "count_id", "item_id", "stock_condition", unique=True, postgresql_where=text("container_state IS NULL")),
        Index("uq_inventory_stock_count_line_item_container", "company_id", "count_id", "item_id", "stock_condition", "container_state", unique=True, postgresql_where=text("container_state IS NOT NULL")),
        ForeignKeyConstraint(["count_id", "company_id"], ["inventory_stock_counts.id", "inventory_stock_counts.company_id"], name="fk_inventory_stock_count_line_count_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_count_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_count_line_number_positive"),
        CheckConstraint("system_quantity >= 0 AND counted_quantity >= 0", name="ck_inventory_stock_count_line_quantities_nonnegative"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_count_line_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_count_line_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_count_line_container_state"),
        Index("ix_inventory_stock_count_line_item", "company_id", "item_id", "count_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    count_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    system_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    counted_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))


class InventoryGoodsReceipt(TimestampMixin, Base):
    """Physical delivery record; only accepted quantities enter the stock ledger."""

    __tablename__ = "inventory_goods_receipts"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_goods_receipt_id_company"),
        UniqueConstraint("company_id", "receipt_code", name="uq_inventory_goods_receipt_company_code"),
        UniqueConstraint("company_id", "stock_transaction_id", name="uq_inventory_goods_receipt_transaction"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_goods_receipt_location_company"),
        ForeignKeyConstraint(["received_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_goods_receipt_receiver_company"),
        ForeignKeyConstraint(["stock_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_goods_receipt_transaction_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_goods_receipt_creator_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_goods_receipt_poster_membership"),
        CheckConstraint("receipt_code = upper(receipt_code)", name="ck_inventory_goods_receipt_code_upper"),
        CheckConstraint("status IN ('draft', 'posted', 'rejected', 'cancelled')", name="ck_inventory_goods_receipt_status"),
        CheckConstraint("status <> 'posted' OR (stock_transaction_id IS NOT NULL AND posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL)", name="ck_inventory_goods_receipt_post_evidence"),
        CheckConstraint("status <> 'rejected' OR (rejection_reason IS NOT NULL AND length(trim(rejection_reason)) > 0)", name="ck_inventory_goods_receipt_rejection_reason"),
        Index("ix_inventory_goods_receipt_location_status", "company_id", "location_id", "status", "received_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    receipt_code: Mapped[str] = mapped_column(String(60), nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    supplier_name: Mapped[str | None] = mapped_column(String(180))
    supplier_delivery_reference: Mapped[str | None] = mapped_column(String(160))
    purchase_order_reference: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    stock_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    notes: Mapped[str | None] = mapped_column(Text)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)

    lines: Mapped[list["InventoryGoodsReceiptLine"]] = relationship(
        "InventoryGoodsReceiptLine", order_by="InventoryGoodsReceiptLine.line_number", viewonly=True
    )


class InventoryGoodsReceiptLine(Base):
    """Expected, physically received, accepted and rejected delivery quantities."""

    __tablename__ = "inventory_goods_receipt_lines"
    __table_args__ = (
        UniqueConstraint("company_id", "goods_receipt_id", "line_number", name="uq_inventory_goods_receipt_line_number"),
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_goods_receipt_line_item_identity"),
        ForeignKeyConstraint(["goods_receipt_id", "company_id"], ["inventory_goods_receipts.id", "inventory_goods_receipts.company_id"], name="fk_inventory_goods_receipt_line_receipt_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_goods_receipt_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_goods_receipt_line_number_positive"),
        CheckConstraint("quantity_received > 0", name="ck_inventory_goods_receipt_line_received_positive"),
        CheckConstraint("quantity_expected IS NULL OR quantity_expected >= 0", name="ck_inventory_goods_receipt_line_expected_nonnegative"),
        CheckConstraint("quantity_accepted >= 0 AND quantity_rejected >= 0 AND quantity_accepted + quantity_rejected = quantity_received", name="ck_inventory_goods_receipt_line_disposition_totals"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_goods_receipt_line_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined')", name="ck_inventory_goods_receipt_line_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_goods_receipt_line_container_state"),
        Index("ix_inventory_goods_receipt_line_item", "company_id", "item_id", "goods_receipt_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    goods_receipt_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_expected: Mapped[Decimal | None] = mapped_column(Numeric(16, 3))
    quantity_received: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    quantity_accepted: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    quantity_rejected: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))
    discrepancy_notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockRequest(TimestampMixin, Base):
    """Internal request for stock already held by the company, not a purchase order."""

    __tablename__ = "inventory_stock_requests"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_request_id_company"),
        UniqueConstraint("company_id", "request_code", name="uq_inventory_stock_request_company_code"),
        ForeignKeyConstraint(["requested_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_request_requester_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_stock_request_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_inventory_stock_request_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_request_creator_membership"),
        ForeignKeyConstraint(["approved_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_request_approver_membership"),
        CheckConstraint("request_code = upper(request_code)", name="ck_inventory_stock_request_code_upper"),
        CheckConstraint("length(trim(purpose)) > 0", name="ck_inventory_stock_request_purpose_nonempty"),
        CheckConstraint("status IN ('draft', 'submitted', 'approved', 'partially_approved', 'rejected', 'cancelled', 'fulfilled')", name="ck_inventory_stock_request_status"),
        CheckConstraint("needed_by IS NULL OR needed_by >= requested_at", name="ck_inventory_stock_request_needed_by"),
        CheckConstraint("status NOT IN ('approved', 'partially_approved', 'rejected', 'fulfilled') OR (approved_by_user_id IS NOT NULL AND approved_at IS NOT NULL)", name="ck_inventory_stock_request_decision_evidence"),
        CheckConstraint("status <> 'rejected' OR (approval_notes IS NOT NULL AND length(trim(approval_notes)) > 0)", name="ck_inventory_stock_request_rejection_reason"),
        Index("ix_inventory_stock_request_company_status_date", "company_id", "status", "requested_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    request_code: Mapped[str] = mapped_column(String(60), nullable=False)
    requested_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    needed_by: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="draft")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approval_notes: Mapped[str | None] = mapped_column(Text)

    # Read-only ordered aggregate navigation for GM replica snapshots.
    lines: Mapped[list["InventoryStockRequestLine"]] = relationship(
        "InventoryStockRequestLine",
        order_by="InventoryStockRequestLine.line_number",
        viewonly=True,
    )


class InventoryStockRequestLine(Base):
    """Requested and approved quantities for one inventory item."""

    __tablename__ = "inventory_stock_request_lines"
    __table_args__ = (
        UniqueConstraint("company_id", "request_id", "line_number", name="uq_inventory_stock_request_line_number"),
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_request_line_item_identity"),
        ForeignKeyConstraint(["request_id", "company_id"], ["inventory_stock_requests.id", "inventory_stock_requests.company_id"], name="fk_inventory_stock_request_line_request_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_request_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_request_line_number_positive"),
        CheckConstraint("quantity_requested > 0", name="ck_inventory_stock_request_line_requested_positive"),
        CheckConstraint("quantity_approved IS NULL OR (quantity_approved >= 0 AND quantity_approved <= quantity_requested)", name="ck_inventory_stock_request_line_approved_range"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_request_line_unit_nonempty"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_request_line_container_state"),
        Index("ix_inventory_stock_request_line_item", "company_id", "item_id", "request_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    request_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_requested: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    quantity_approved: Mapped[Decimal | None] = mapped_column(Numeric(16, 3))
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    container_state: Mapped[str | None] = mapped_column(String(10))
    technical_specification: Mapped[str | None] = mapped_column(Text)


class InventoryReorderThreshold(TimestampMixin, Base):
    """Minimum quantity by item and physical location, including diesel full drums."""

    __tablename__ = "inventory_reorder_thresholds"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_reorder_threshold_id_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_reorder_threshold_item_company"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_reorder_threshold_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_reorder_threshold_creator_membership"),
        CheckConstraint("minimum_quantity >= 0", name="ck_inventory_reorder_threshold_minimum_nonnegative"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_reorder_threshold_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_reorder_threshold_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_reorder_threshold_container_state"),
        Index("uq_inventory_reorder_threshold_no_container", "company_id", "item_id", "location_id", "stock_condition", unique=True, postgresql_where=text("container_state IS NULL")),
        Index("uq_inventory_reorder_threshold_container", "company_id", "item_id", "location_id", "stock_condition", "container_state", unique=True, postgresql_where=text("container_state IS NOT NULL")),
        Index("ix_inventory_reorder_threshold_active", "company_id", "is_active", "location_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    minimum_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class InventoryStockReservation(TimestampMixin, Base):
    """Approved stock committed to a specific request and physical store location."""

    __tablename__ = "inventory_stock_reservations"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_reservation_id_company_item"),
        UniqueConstraint("company_id", "reservation_code", name="uq_inventory_stock_reservation_company_code"),
        ForeignKeyConstraint(["request_line_id", "company_id", "item_id"], ["inventory_stock_request_lines.id", "inventory_stock_request_lines.company_id", "inventory_stock_request_lines.item_id"], name="fk_inventory_stock_reservation_request_line"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_reservation_item_company"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_reservation_location_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_stock_reservation_project_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_reservation_creator_membership"),
        ForeignKeyConstraint(["released_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_reservation_releaser_membership"),
        CheckConstraint("reservation_code = upper(reservation_code)", name="ck_inventory_stock_reservation_code_upper"),
        CheckConstraint("quantity_reserved > 0", name="ck_inventory_stock_reservation_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_reservation_unit_nonempty"),
        CheckConstraint("stock_condition = 'available'", name="ck_inventory_stock_reservation_available_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_reservation_container_state"),
        CheckConstraint("status IN ('active', 'fulfilled', 'released', 'cancelled')", name="ck_inventory_stock_reservation_status"),
        CheckConstraint("status NOT IN ('released', 'cancelled') OR (released_at IS NOT NULL AND released_by_user_id IS NOT NULL AND release_reason IS NOT NULL AND length(trim(release_reason)) > 0)", name="ck_inventory_stock_reservation_release_evidence"),
        Index("uq_inventory_stock_reservation_active_no_container", "company_id", "request_line_id", "location_id", unique=True, postgresql_where=text("status='active' AND container_state IS NULL")),
        Index("uq_inventory_stock_reservation_active_container", "company_id", "request_line_id", "location_id", "container_state", unique=True, postgresql_where=text("status='active' AND container_state IS NOT NULL")),
        Index("ix_inventory_stock_reservation_status_location", "company_id", "status", "location_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    reservation_code: Mapped[str] = mapped_column(String(60), nullable=False)
    request_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    quantity_reserved: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")
    reserved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    released_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    release_reason: Mapped[str | None] = mapped_column(Text)


class InventoryReorderAlert(TimestampMixin, Base):
    """Persistent low-availability alert for one item/location threshold cycle."""

    __tablename__ = "inventory_reorder_alerts"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_reorder_alert_id_company"),
        ForeignKeyConstraint(["threshold_id", "company_id"], ["inventory_reorder_thresholds.id", "inventory_reorder_thresholds.company_id"], name="fk_inventory_reorder_alert_threshold_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_reorder_alert_item_company"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_reorder_alert_location_company"),
        ForeignKeyConstraint(["acknowledged_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_reorder_alert_acknowledger_membership"),
        CheckConstraint("status IN ('open', 'acknowledged', 'resolved')", name="ck_inventory_reorder_alert_status"),
        CheckConstraint("minimum_quantity >= 0 AND quantity_available_at_last_detection >= 0", name="ck_inventory_reorder_alert_quantities_nonnegative"),
        CheckConstraint("status <> 'acknowledged' OR (acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL)", name="ck_inventory_reorder_alert_ack_evidence"),
        CheckConstraint("status <> 'resolved' OR (resolved_at IS NOT NULL AND resolution_reason IS NOT NULL AND length(trim(resolution_reason)) > 0)", name="ck_inventory_reorder_alert_resolution_evidence"),
        Index("uq_inventory_reorder_alert_active_threshold", "company_id", "threshold_id", unique=True, postgresql_where=text("status IN ('open','acknowledged')")),
        Index("ix_inventory_reorder_alert_company_status", "company_id", "status", "last_detected_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    threshold_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False)
    container_state: Mapped[str | None] = mapped_column(String(10))
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    minimum_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    quantity_available_at_last_detection: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="open")
    first_detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_reason: Mapped[str | None] = mapped_column(Text)


class InventoryReorderAlertEvent(Base):
    """Append-only audit history for automatic detection and human acknowledgement."""

    __tablename__ = "inventory_reorder_alert_events"
    __table_args__ = (
        ForeignKeyConstraint(["alert_id", "company_id"], ["inventory_reorder_alerts.id", "inventory_reorder_alerts.company_id"], name="fk_inventory_reorder_alert_event_alert_company"),
        ForeignKeyConstraint(["actor_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_reorder_alert_event_actor_membership"),
        CheckConstraint("event_type IN ('opened', 'acknowledged', 'reconfirmed', 'resolved')", name="ck_inventory_reorder_alert_event_type"),
        CheckConstraint("quantity_available >= 0 AND minimum_quantity >= 0", name="ck_inventory_reorder_alert_event_quantities_nonnegative"),
        Index("ix_inventory_reorder_alert_event_alert_time", "company_id", "alert_id", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    alert_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity_available: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    minimum_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    notes: Mapped[str | None] = mapped_column(Text)
    alert: Mapped["InventoryReorderAlert"] = relationship(
        "InventoryReorderAlert", viewonly=True
    )


class InventoryStockIssue(TimestampMixin, Base):
    """Immutable record of a physical issue and its receiving-party acknowledgement."""

    __tablename__ = "inventory_stock_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_issue_id_company"),
        UniqueConstraint("company_id", "issue_code", name="uq_inventory_stock_issue_company_code"),
        UniqueConstraint("stock_transaction_id", name="uq_inventory_stock_issue_transaction"),
        ForeignKeyConstraint(
            ["request_id", "company_id"],
            ["inventory_stock_requests.id", "inventory_stock_requests.company_id"],
            name="fk_inventory_stock_issue_request_company",
        ),
        ForeignKeyConstraint(
            ["location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_inventory_stock_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_inventory_stock_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_id", "company_id"],
            ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"],
            name="fk_inventory_stock_issue_transaction_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_inventory_stock_issue_creator_membership",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_inventory_stock_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["acknowledged_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_inventory_stock_issue_acknowledger_membership",
        ),
        CheckConstraint("issue_code = upper(issue_code)", name="ck_inventory_stock_issue_code_upper"),
        CheckConstraint("status IN ('posted', 'acknowledged')", name="ck_inventory_stock_issue_status"),
        CheckConstraint(
            "(status = 'acknowledged' AND acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL) "
            "OR (status = 'posted' AND acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL)",
            name="ck_inventory_stock_issue_ack_evidence",
        ),
        Index("ix_inventory_stock_issue_company_request", "company_id", "request_id", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    issue_code: Mapped[str] = mapped_column(String(60), nullable=False)
    request_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="posted")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    acknowledgement_notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockReturn(TimestampMixin, Base):
    """A controlled return of previously issued stock into a recorded location."""

    __tablename__ = "inventory_stock_returns"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_return_id_company"),
        UniqueConstraint("company_id", "return_code", name="uq_inventory_stock_return_company_code"),
        ForeignKeyConstraint(["original_issue_id", "company_id"], ["inventory_stock_issues.id", "inventory_stock_issues.company_id"], name="fk_inventory_stock_return_issue_company"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_return_location_company"),
        ForeignKeyConstraint(["returned_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_return_returner_company"),
        ForeignKeyConstraint(["received_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_return_receiver_company"),
        ForeignKeyConstraint(["stock_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_return_transaction_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_return_creator_membership"),
        ForeignKeyConstraint(["received_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_return_receiver_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_return_poster_membership"),
        ForeignKeyConstraint(["acknowledged_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_return_acknowledger_membership"),
        CheckConstraint("return_code = upper(return_code)", name="ck_inventory_stock_return_code_upper"),
        CheckConstraint("status IN ('draft', 'posted', 'acknowledged')", name="ck_inventory_stock_return_status"),
        CheckConstraint("(status = 'draft' AND posted_at IS NULL AND posted_by_user_id IS NULL AND acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL) OR (status = 'posted' AND posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL AND acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL) OR (status = 'acknowledged' AND posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL AND acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL)", name="ck_inventory_stock_return_lifecycle_evidence"),
        Index("ix_inventory_stock_return_company_issue_date", "company_id", "original_issue_id", "returned_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    return_code: Mapped[str] = mapped_column(String(60), nullable=False)
    original_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    returned_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    received_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    returned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    stock_transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    received_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    acknowledgement_notes: Mapped[str | None] = mapped_column(Text)

    # Return lines are immutable after creation and delivered as one source-document aggregate.
    lines: Mapped[list["InventoryStockReturnLine"]] = relationship(
        "InventoryStockReturnLine",
        order_by="InventoryStockReturnLine.original_issue_transaction_line_id",
        viewonly=True,
    )


class InventoryStockReturnLine(Base):
    """Returned quantity and condition, linked to the exact original issue movement."""

    __tablename__ = "inventory_stock_return_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_return_line_identity"),
        UniqueConstraint("company_id", "return_id", "original_issue_transaction_line_id", name="uq_inventory_stock_return_line_issue_line"),
        ForeignKeyConstraint(["return_id", "company_id"], ["inventory_stock_returns.id", "inventory_stock_returns.company_id"], name="fk_inventory_stock_return_line_return_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_return_line_item_company"),
        CheckConstraint("quantity_returned > 0", name="ck_inventory_stock_return_line_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_return_line_unit_nonempty"),
        CheckConstraint("return_condition IN ('usable', 'damaged', 'incomplete', 'requires_inspection', 'unusable')", name="ck_inventory_stock_return_line_condition"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_return_line_stock_condition"),
        CheckConstraint("(return_condition = 'usable' AND stock_condition = 'available') OR (return_condition IN ('incomplete', 'requires_inspection') AND stock_condition = 'quarantined') OR (return_condition IN ('damaged', 'unusable') AND stock_condition = 'damaged')", name="ck_inventory_stock_return_line_disposition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_return_line_container_state"),
        Index("ix_inventory_stock_return_line_original_issue", "company_id", "original_issue_transaction_line_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    return_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    original_issue_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_returned: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    return_condition: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False)
    container_state: Mapped[str | None] = mapped_column(String(10))
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockTransfer(TimestampMixin, Base):
    """A controlled movement between two company locations, with a derived in-transit balance."""

    __tablename__ = "inventory_stock_transfers"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_transfer_id_company"),
        UniqueConstraint("company_id", "transfer_code", name="uq_inventory_stock_transfer_company_code"),
        UniqueConstraint("dispatch_transaction_id", name="uq_inventory_stock_transfer_dispatch_transaction"),
        ForeignKeyConstraint(["source_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_transfer_source_company"),
        ForeignKeyConstraint(["destination_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_transfer_destination_company"),
        ForeignKeyConstraint(["dispatched_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_dispatcher_membership"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_creator_membership"),
        ForeignKeyConstraint(["dispatched_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_transfer_dispatch_employee_company"),
        CheckConstraint("transfer_code = upper(transfer_code)", name="ck_inventory_stock_transfer_code_upper"),
        CheckConstraint("source_location_id <> destination_location_id", name="ck_inventory_stock_transfer_different_locations"),
        CheckConstraint("status IN ('draft', 'in_transit', 'partially_received', 'received', 'closed_with_discrepancy', 'cancelled')", name="ck_inventory_stock_transfer_status"),
        CheckConstraint("(status IN ('draft', 'cancelled') AND dispatched_at IS NULL AND dispatched_by_employee_id IS NULL AND dispatched_by_user_id IS NULL AND dispatch_transaction_id IS NULL) OR (status IN ('in_transit', 'partially_received', 'received', 'closed_with_discrepancy') AND dispatched_at IS NOT NULL AND dispatched_by_employee_id IS NOT NULL AND dispatched_by_user_id IS NOT NULL AND dispatch_transaction_id IS NOT NULL)", name="ck_inventory_stock_transfer_dispatch_evidence"),
        ForeignKeyConstraint(["dispatch_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_transfer_dispatch_transaction_company"),
        Index("ix_inventory_stock_transfer_company_status_date", "company_id", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transfer_code: Mapped[str] = mapped_column(String(60), nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    destination_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="draft")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dispatched_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    dispatched_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    dispatch_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    lines: Mapped[list["InventoryStockTransferLine"]] = relationship(
        "InventoryStockTransferLine",
        order_by="InventoryStockTransferLine.line_number",
        viewonly=True,
    )


class InventoryStockTransferLine(Base):
    """Quantity dispatched for one item/bucket; outstanding quantity is in transit."""

    __tablename__ = "inventory_stock_transfer_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_transfer_line_identity"),
        UniqueConstraint("company_id", "transfer_id", "line_number", name="uq_inventory_stock_transfer_line_number"),
        ForeignKeyConstraint(["transfer_id", "company_id"], ["inventory_stock_transfers.id", "inventory_stock_transfers.company_id"], name="fk_inventory_stock_transfer_line_transfer_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_transfer_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_transfer_line_number_positive"),
        CheckConstraint("quantity_dispatched > 0", name="ck_inventory_stock_transfer_line_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_transfer_line_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_transfer_line_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_transfer_line_container_state"),
        Index("ix_inventory_stock_transfer_line_transfer", "company_id", "transfer_id", "line_number"),
        Index("uq_inventory_stock_transfer_line_bucket", "company_id", "transfer_id", "item_id", "stock_condition", text("coalesce(container_state, '')"), "unit", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transfer_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_dispatched: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockTransferReceipt(TimestampMixin, Base):
    """One physical arrival event; multiple receipts permit partial deliveries."""

    __tablename__ = "inventory_stock_transfer_receipts"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_transfer_receipt_id_company"),
        UniqueConstraint("company_id", "receipt_code", name="uq_inventory_stock_transfer_receipt_company_code"),
        UniqueConstraint("stock_transaction_id", name="uq_inventory_stock_transfer_receipt_transaction"),
        ForeignKeyConstraint(["transfer_id", "company_id"], ["inventory_stock_transfers.id", "inventory_stock_transfers.company_id"], name="fk_inventory_stock_transfer_receipt_transfer_company"),
        ForeignKeyConstraint(["stock_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_transfer_receipt_transaction_company"),
        ForeignKeyConstraint(["received_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_transfer_receipt_employee_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_receipt_creator_membership"),
        ForeignKeyConstraint(["received_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_receipt_receiver_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_receipt_poster_membership"),
        CheckConstraint("receipt_code = upper(receipt_code)", name="ck_inventory_stock_transfer_receipt_code_upper"),
        CheckConstraint("status IN ('draft', 'posted')", name="ck_inventory_stock_transfer_receipt_status"),
        CheckConstraint("(status = 'posted' AND posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL) OR (status = 'draft' AND posted_at IS NULL AND posted_by_user_id IS NULL)", name="ck_inventory_stock_transfer_receipt_posted_evidence"),
        Index("ix_inventory_stock_transfer_receipt_transfer_date", "company_id", "transfer_id", "received_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transfer_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    receipt_code: Mapped[str] = mapped_column(String(60), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    received_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    notes: Mapped[str | None] = mapped_column(Text)
    lines: Mapped[list["InventoryStockTransferReceiptLine"]] = relationship(
        "InventoryStockTransferReceiptLine",
        order_by="InventoryStockTransferReceiptLine.transfer_line_id",
        viewonly=True,
    )


class InventoryStockTransferReceiptLine(Base):
    """Quantity actually received, with its inspected condition and container state."""

    __tablename__ = "inventory_stock_transfer_receipt_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_transfer_receipt_line_identity"),
        ForeignKeyConstraint(["receipt_id", "company_id"], ["inventory_stock_transfer_receipts.id", "inventory_stock_transfer_receipts.company_id"], name="fk_inventory_stock_transfer_receipt_line_receipt_company"),
        ForeignKeyConstraint(["transfer_line_id", "company_id", "item_id"], ["inventory_stock_transfer_lines.id", "inventory_stock_transfer_lines.company_id", "inventory_stock_transfer_lines.item_id"], name="fk_inventory_stock_transfer_receipt_line_transfer_line"),
        UniqueConstraint("company_id", "receipt_id", "transfer_line_id", name="uq_inventory_stock_transfer_receipt_line_transfer_line"),
        CheckConstraint("quantity_received > 0", name="ck_inventory_stock_transfer_receipt_line_quantity_positive"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_transfer_receipt_line_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_transfer_receipt_line_container_state"),
        Index("ix_inventory_stock_transfer_receipt_line_transfer_line", "company_id", "transfer_line_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    receipt_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    transfer_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_received: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False)
    container_state: Mapped[str | None] = mapped_column(String(10))
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockAdjustment(TimestampMixin, Base):
    """A separately reviewed correction to a physical stock balance."""

    __tablename__ = "inventory_stock_adjustments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_adjustment_id_company"),
        UniqueConstraint("company_id", "adjustment_code", name="uq_inventory_stock_adjustment_company_code"),
        UniqueConstraint("company_id", "posted_transaction_id", name="uq_inventory_stock_adjustment_transaction"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_stock_adjustment_location_company"),
        ForeignKeyConstraint(["requested_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_adjustment_employee_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_adjustment_creator_membership"),
        ForeignKeyConstraint(["reviewed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_adjustment_reviewer_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_adjustment_poster_membership"),
        ForeignKeyConstraint(["posted_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_stock_adjustment_transaction_company"),
        CheckConstraint("adjustment_code = upper(adjustment_code)", name="ck_inventory_stock_adjustment_code_upper"),
        CheckConstraint("length(trim(reason_details)) >= 10", name="ck_inventory_stock_adjustment_reason_details"),
        CheckConstraint("reason_code IN ('found_stock', 'loss', 'write_off', 'correction', 'opening_balance', 'other')", name="ck_inventory_stock_adjustment_reason"),
        CheckConstraint("status IN ('draft', 'reviewed', 'posted', 'cancelled')", name="ck_inventory_stock_adjustment_status"),
        CheckConstraint("(status NOT IN ('reviewed', 'posted') OR (reviewed_at IS NOT NULL AND reviewed_by_user_id IS NOT NULL))", name="ck_inventory_stock_adjustment_review_evidence"),
        CheckConstraint("(status <> 'posted' OR (posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL AND posted_transaction_id IS NOT NULL))", name="ck_inventory_stock_adjustment_post_evidence"),
        Index("ix_inventory_stock_adjustment_location_status", "company_id", "location_id", "status", "adjusted_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    adjustment_code: Mapped[str] = mapped_column(String(60), nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    adjusted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    requested_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason_code: Mapped[str] = mapped_column(String(30), nullable=False)
    reason_details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)

    lines: Mapped[list["InventoryStockAdjustmentLine"]] = relationship(
        "InventoryStockAdjustmentLine", order_by="InventoryStockAdjustmentLine.line_number", viewonly=True
    )


class InventoryStockAdjustmentLine(Base):
    """One directional quantity correction for a single stock bucket."""

    __tablename__ = "inventory_stock_adjustment_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_stock_adjustment_line_identity"),
        UniqueConstraint("company_id", "adjustment_id", "line_number", name="uq_inventory_stock_adjustment_line_number"),
        ForeignKeyConstraint(["adjustment_id", "company_id"], ["inventory_stock_adjustments.id", "inventory_stock_adjustments.company_id"], name="fk_inventory_stock_adjustment_line_header_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_stock_adjustment_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_adjustment_line_number_positive"),
        CheckConstraint("quantity > 0", name="ck_inventory_stock_adjustment_line_quantity_positive"),
        CheckConstraint("direction IN ('increase', 'decrease')", name="ck_inventory_stock_adjustment_line_direction"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_inventory_stock_adjustment_line_unit_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_stock_adjustment_line_condition"),
        CheckConstraint("container_state IS NULL OR container_state IN ('full', 'empty')", name="ck_inventory_stock_adjustment_line_container_state"),
        Index("uq_inventory_stock_adjustment_line_bucket", "company_id", "adjustment_id", "item_id", "direction", "stock_condition", text("coalesce(container_state, '')"), "unit", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    adjustment_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    direction: Mapped[str] = mapped_column(String(12), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    container_state: Mapped[str | None] = mapped_column(String(10))
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryContainerReclassification(TimestampMixin, Base):
    """Independently reviewed classification of opened/part-used full drums."""

    __tablename__ = "inventory_container_reclassifications"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_container_reclassification_id_company"),
        UniqueConstraint("company_id", "reclassification_code", name="uq_inventory_container_reclassification_company_code"),
        UniqueConstraint("company_id", "posted_transaction_id", name="uq_inventory_container_reclassification_transaction"),
        ForeignKeyConstraint(["location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_container_reclassification_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_container_reclassification_creator_membership"),
        ForeignKeyConstraint(["reviewed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_container_reclassification_reviewer_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_container_reclassification_poster_membership"),
        ForeignKeyConstraint(["cancelled_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_container_reclassification_canceller_membership"),
        ForeignKeyConstraint(["posted_transaction_id", "company_id"], ["inventory_stock_transactions.id", "inventory_stock_transactions.company_id"], name="fk_inventory_container_reclassification_transaction_company"),
        CheckConstraint("reclassification_code = upper(reclassification_code)", name="ck_inventory_container_reclassification_code_upper"),
        CheckConstraint("status IN ('draft', 'reviewed', 'posted', 'cancelled')", name="ck_inventory_container_reclassification_status"),
        CheckConstraint("(status NOT IN ('reviewed', 'posted') OR (reviewed_at IS NOT NULL AND reviewed_by_user_id IS NOT NULL))", name="ck_inventory_container_reclassification_review_evidence"),
        CheckConstraint("(status <> 'posted' OR (posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL AND posted_transaction_id IS NOT NULL))", name="ck_inventory_container_reclassification_post_evidence"),
        CheckConstraint("(status <> 'cancelled' OR (cancelled_at IS NOT NULL AND cancelled_by_user_id IS NOT NULL AND cancellation_reason IS NOT NULL))", name="ck_inventory_container_reclassification_cancel_evidence"),
        Index("ix_inventory_container_reclassification_location_status", "company_id", "location_id", "status", "reclassified_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    reclassification_code: Mapped[str] = mapped_column(String(60), nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reclassified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason_details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancellation_reason: Mapped[str | None] = mapped_column(Text)

    lines: Mapped[list["InventoryContainerReclassificationLine"]] = relationship(
        "InventoryContainerReclassificationLine",
        order_by="InventoryContainerReclassificationLine.line_number",
        viewonly=True,
    )


class InventoryContainerReclassificationLine(Base):
    """Whole drums changing from full to opened/part-used (operational empty)."""

    __tablename__ = "inventory_container_reclassification_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "item_id", name="uq_inventory_container_reclassification_line_identity"),
        UniqueConstraint("company_id", "reclassification_id", "item_id", name="uq_inventory_container_reclassification_line_item"),
        UniqueConstraint("company_id", "reclassification_id", "line_number", name="uq_inventory_container_reclassification_line_number"),
        ForeignKeyConstraint(["reclassification_id", "company_id"], ["inventory_container_reclassifications.id", "inventory_container_reclassifications.company_id"], name="fk_inventory_container_reclassification_line_header_company"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_container_reclassification_line_item_company"),
        CheckConstraint("line_number > 0", name="ck_inventory_container_reclassification_line_number_positive"),
        CheckConstraint("quantity > 0 AND quantity = trunc(quantity)", name="ck_inventory_container_reclassification_line_whole_quantity"),
        CheckConstraint("unit = 'drum'", name="ck_inventory_container_reclassification_line_unit"),
        CheckConstraint("from_container_state = 'full' AND to_container_state = 'empty'", name="ck_inventory_container_reclassification_line_direction"),
        Index("ix_inventory_container_reclassification_line_item", "company_id", "item_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    reclassification_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False, server_default="drum")
    from_container_state: Mapped[str] = mapped_column(String(10), nullable=False, server_default="full")
    to_container_state: Mapped[str] = mapped_column(String(10), nullable=False, server_default="empty")
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryStockTransferDiscrepancy(TimestampMixin, Base):
    """Independently reviewed closure of quantities confirmed missing in transit."""

    __tablename__ = "inventory_stock_transfer_discrepancies"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_stock_transfer_discrepancy_id_company"),
        UniqueConstraint("company_id", "discrepancy_code", name="uq_inventory_stock_transfer_discrepancy_company_code"),
        ForeignKeyConstraint(["transfer_id", "company_id"], ["inventory_stock_transfers.id", "inventory_stock_transfers.company_id"], name="fk_inventory_stock_transfer_discrepancy_transfer_company"),
        ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_stock_transfer_discrepancy_reporter_employee"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_discrepancy_creator_membership"),
        ForeignKeyConstraint(["reviewed_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_discrepancy_reviewer_membership"),
        ForeignKeyConstraint(["posted_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_discrepancy_poster_membership"),
        ForeignKeyConstraint(["cancelled_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_stock_transfer_discrepancy_canceller_membership"),
        CheckConstraint("discrepancy_code = upper(discrepancy_code)", name="ck_inventory_stock_transfer_discrepancy_code_upper"),
        CheckConstraint("length(trim(reason_details)) >= 10", name="ck_inventory_stock_transfer_discrepancy_reason_details"),
        CheckConstraint("reason_code IN ('missing', 'lost_in_transit', 'stolen', 'destroyed', 'other')", name="ck_inventory_stock_transfer_discrepancy_reason"),
        CheckConstraint("status IN ('draft', 'reviewed', 'posted', 'cancelled')", name="ck_inventory_stock_transfer_discrepancy_status"),
        CheckConstraint("(status NOT IN ('reviewed', 'posted') OR (reviewed_at IS NOT NULL AND reviewed_by_user_id IS NOT NULL))", name="ck_inventory_stock_transfer_discrepancy_review_evidence"),
        CheckConstraint("(status <> 'posted' OR (posted_at IS NOT NULL AND posted_by_user_id IS NOT NULL))", name="ck_inventory_stock_transfer_discrepancy_post_evidence"),
        CheckConstraint("(status <> 'cancelled' OR (cancelled_at IS NOT NULL AND cancelled_by_user_id IS NOT NULL AND cancellation_reason IS NOT NULL))", name="ck_inventory_stock_transfer_discrepancy_cancel_evidence"),
        Index("ix_inventory_stock_transfer_discrepancy_transfer_status", "company_id", "transfer_id", "status", "reported_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    transfer_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    discrepancy_code: Mapped[str] = mapped_column(String(60), nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason_code: Mapped[str] = mapped_column(String(30), nullable=False)
    reason_details: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    posted_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancellation_reason: Mapped[str | None] = mapped_column(Text)
    lines: Mapped[list["InventoryStockTransferDiscrepancyLine"]] = relationship(
        "InventoryStockTransferDiscrepancyLine",
        order_by="InventoryStockTransferDiscrepancyLine.line_number",
        viewonly=True,
    )


class InventoryStockTransferDiscrepancyLine(Base):
    """Quantity formally closed as missing/lost from one dispatched transfer line."""

    __tablename__ = "inventory_stock_transfer_discrepancy_lines"
    __table_args__ = (
        UniqueConstraint("company_id", "discrepancy_id", "transfer_line_id", name="uq_inventory_stock_transfer_discrepancy_line_transfer_line"),
        UniqueConstraint("company_id", "discrepancy_id", "line_number", name="uq_inventory_stock_transfer_discrepancy_line_number"),
        ForeignKeyConstraint(["discrepancy_id", "company_id"], ["inventory_stock_transfer_discrepancies.id", "inventory_stock_transfer_discrepancies.company_id"], name="fk_inventory_stock_transfer_discrepancy_line_header_company"),
        ForeignKeyConstraint(["transfer_line_id", "company_id", "item_id"], ["inventory_stock_transfer_lines.id", "inventory_stock_transfer_lines.company_id", "inventory_stock_transfer_lines.item_id"], name="fk_inventory_stock_transfer_discrepancy_line_transfer_line"),
        CheckConstraint("line_number > 0", name="ck_inventory_stock_transfer_discrepancy_line_number_positive"),
        CheckConstraint("quantity_lost > 0", name="ck_inventory_stock_transfer_discrepancy_line_quantity_positive"),
        Index("ix_inventory_stock_transfer_discrepancy_line_transfer", "company_id", "transfer_line_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    discrepancy_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    transfer_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    quantity_lost: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryToolAsset(TimestampMixin, Base):
    """Individual identity and current custody state for a reusable company tool."""

    __tablename__ = "inventory_tool_assets"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_tool_asset_id_company"),
        UniqueConstraint("company_id", "asset_tag", name="uq_inventory_tool_asset_company_tag"),
        ForeignKeyConstraint(["item_id", "company_id"], ["inventory_items.id", "inventory_items.company_id"], name="fk_inventory_tool_asset_item_company"),
        ForeignKeyConstraint(["current_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_tool_asset_location_company"),
        ForeignKeyConstraint(["current_custodian_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_asset_custodian_company"),
        ForeignKeyConstraint(["current_project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_tool_asset_project_company"),
        ForeignKeyConstraint(["registered_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_asset_registrar_membership"),
        CheckConstraint("asset_tag = upper(asset_tag)", name="ck_inventory_tool_asset_tag_upper"),
        CheckConstraint("length(trim(asset_tag)) > 0", name="ck_inventory_tool_asset_tag_nonempty"),
        CheckConstraint("stock_condition IN ('available', 'quarantined', 'damaged')", name="ck_inventory_tool_asset_condition"),
        CheckConstraint("status IN ('in_stock', 'issued', 'missing', 'under_repair', 'retired')", name="ck_inventory_tool_asset_status"),
        CheckConstraint(
            "(status = 'in_stock' AND stock_condition = 'available' AND current_location_id IS NOT NULL AND current_custodian_employee_id IS NULL AND current_project_id IS NULL) OR "
            "(status = 'issued' AND stock_condition = 'available' AND current_location_id IS NULL AND current_custodian_employee_id IS NOT NULL) OR "
            "(status = 'missing' AND ((current_location_id IS NOT NULL AND current_custodian_employee_id IS NULL) OR (current_location_id IS NULL AND current_custodian_employee_id IS NOT NULL))) OR "
            "(status = 'under_repair' AND stock_condition IN ('quarantined', 'damaged') AND current_location_id IS NOT NULL AND current_custodian_employee_id IS NULL AND current_project_id IS NULL) OR "
            "(status = 'retired' AND current_location_id IS NULL AND current_custodian_employee_id IS NULL AND current_project_id IS NULL)",
            name="ck_inventory_tool_asset_custody_shape",
        ),
        Index("uq_inventory_tool_asset_company_serial", "company_id", "serial_number", unique=True, postgresql_where=text("serial_number IS NOT NULL")),
        Index("ix_inventory_tool_asset_company_item_location", "company_id", "item_id", "current_location_id", "status"),
        Index("ix_inventory_tool_asset_company_custodian", "company_id", "current_custodian_employee_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    asset_tag: Mapped[str] = mapped_column(String(60), nullable=False)
    serial_number: Mapped[str | None] = mapped_column(String(120))
    current_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stock_condition: Mapped[str] = mapped_column(String(20), nullable=False, server_default="available")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="in_stock")
    current_custodian_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    current_project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    registered_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class InventoryToolEvent(Base):
    """Append-only custody and condition history for an individually tracked tool."""

    __tablename__ = "inventory_tool_events"
    __table_args__ = (
        ForeignKeyConstraint(["tool_asset_id", "company_id"], ["inventory_tool_assets.id", "inventory_tool_assets.company_id"], name="fk_inventory_tool_event_asset_company"),
        ForeignKeyConstraint(["actor_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_event_actor_membership"),
        ForeignKeyConstraint(["from_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_tool_event_from_location_company"),
        ForeignKeyConstraint(["to_location_id", "company_id"], ["inventory_locations.id", "inventory_locations.company_id"], name="fk_inventory_tool_event_to_location_company"),
        ForeignKeyConstraint(["from_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_event_from_employee_company"),
        ForeignKeyConstraint(["to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_event_to_employee_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_tool_event_project_company"),
        ForeignKeyConstraint(["stock_transaction_line_id", "company_id"], ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"], name="fk_inventory_tool_event_stock_line_company"),
        ForeignKeyConstraint(["custody_handover_line_id", "company_id"], ["inventory_tool_custody_handover_lines.id", "inventory_tool_custody_handover_lines.company_id"], name="fk_inventory_tool_event_handover_line_company"),
        ForeignKeyConstraint(["missing_investigation_id", "company_id"], ["inventory_tool_missing_investigations.id", "inventory_tool_missing_investigations.company_id"], name="fk_inventory_tool_event_missing_investigation_company"),
        CheckConstraint("event_type IN ('registered', 'issued', 'returned', 'handed_over', 'missing_reported', 'recovered', 'missing_confirmed_lost', 'repair_started', 'repair_completed', 'retired')", name="ck_inventory_tool_event_type"),
        CheckConstraint(
            "(event_type IN ('issued','returned') AND stock_transaction_line_id IS NOT NULL AND custody_handover_line_id IS NULL) OR "
            "(event_type='handed_over' AND stock_transaction_line_id IS NULL AND custody_handover_line_id IS NOT NULL AND missing_investigation_id IS NULL) OR "
            "(event_type IN ('missing_reported','recovered','missing_confirmed_lost') AND stock_transaction_line_id IS NULL AND custody_handover_line_id IS NULL AND missing_investigation_id IS NOT NULL) OR "
            "(event_type NOT IN ('issued','returned','handed_over','missing_reported','recovered','missing_confirmed_lost') AND stock_transaction_line_id IS NULL AND custody_handover_line_id IS NULL AND missing_investigation_id IS NULL)",
            name="ck_inventory_tool_event_source_shape",
        ),
        Index("ix_inventory_tool_event_asset_date", "company_id", "tool_asset_id", "occurred_at"),
        Index("uq_inventory_tool_event_registered", "company_id", "tool_asset_id", unique=True, postgresql_where=text("event_type = 'registered'")),
        Index("uq_inventory_tool_event_stock_line_type", "company_id", "stock_transaction_line_id", "event_type", unique=True, postgresql_where=text("stock_transaction_line_id IS NOT NULL")),
        Index("uq_inventory_tool_event_handover_line", "company_id", "custody_handover_line_id", unique=True, postgresql_where=text("custody_handover_line_id IS NOT NULL")),
        Index("uq_inventory_tool_event_missing_investigation_type", "company_id", "missing_investigation_id", "event_type", unique=True, postgresql_where=text("missing_investigation_id IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    tool_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    from_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    to_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    from_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    stock_transaction_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    custody_handover_line_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    missing_investigation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class InventoryToolCustodyHandover(TimestampMixin, Base):
    """Project-level transfer of outstanding reusable-tool custody between Team Clerks."""

    __tablename__ = "inventory_tool_custody_handovers"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_tool_handover_id_company"),
        UniqueConstraint("company_id", "handover_code", name="uq_inventory_tool_handover_company_code"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_tool_handover_project_company"),
        ForeignKeyConstraint(["outgoing_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_handover_outgoing_company"),
        ForeignKeyConstraint(["incoming_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_handover_incoming_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_handover_creator_membership"),
        ForeignKeyConstraint(["acknowledged_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_handover_ack_membership"),
        ForeignKeyConstraint(["cancelled_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_handover_canceller_membership"),
        CheckConstraint("handover_code = upper(handover_code) AND length(trim(handover_code)) > 0", name="ck_inventory_tool_handover_code"),
        CheckConstraint("outgoing_employee_id <> incoming_employee_id", name="ck_inventory_tool_handover_distinct_employees"),
        CheckConstraint("status IN ('pending','acknowledged','cancelled')", name="ck_inventory_tool_handover_status"),
        CheckConstraint(
            "(status='pending' AND acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL AND cancelled_at IS NULL AND cancelled_by_user_id IS NULL AND cancellation_reason IS NULL) OR "
            "(status='acknowledged' AND acknowledged_at IS NOT NULL AND acknowledged_by_user_id IS NOT NULL AND cancelled_at IS NULL AND cancelled_by_user_id IS NULL AND cancellation_reason IS NULL) OR "
            "(status='cancelled' AND acknowledged_at IS NULL AND acknowledged_by_user_id IS NULL AND cancelled_at IS NOT NULL AND cancelled_by_user_id IS NOT NULL AND cancellation_reason IS NOT NULL AND length(trim(cancellation_reason)) >= 3)",
            name="ck_inventory_tool_handover_lifecycle_evidence",
        ),
        Index("ix_inventory_tool_handover_project_status_date", "company_id", "project_id", "status", "created_at"),
        Index("uq_inventory_tool_handover_pending_project", "company_id", "project_id", unique=True, postgresql_where=text("status='pending'")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    handover_code: Mapped[str] = mapped_column(String(60), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    outgoing_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    incoming_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    acknowledgement_notes: Mapped[str | None] = mapped_column(Text)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    cancellation_reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    lines: Mapped[list["InventoryToolCustodyHandoverLine"]] = relationship(
        "InventoryToolCustodyHandoverLine",
        order_by="InventoryToolCustodyHandoverLine.asset_tag",
        viewonly=True,
    )


class InventoryToolCustodyHandoverLine(Base):
    """Immutable snapshot of one outstanding tool included in a custody handover."""

    __tablename__ = "inventory_tool_custody_handover_lines"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_tool_handover_line_id_company"),
        UniqueConstraint("company_id", "handover_id", "tool_asset_id", name="uq_inventory_tool_handover_line_asset"),
        ForeignKeyConstraint(["handover_id", "company_id"], ["inventory_tool_custody_handovers.id", "inventory_tool_custody_handovers.company_id"], name="fk_inventory_tool_handover_line_header_company"),
        ForeignKeyConstraint(["tool_asset_id", "company_id"], ["inventory_tool_assets.id", "inventory_tool_assets.company_id"], name="fk_inventory_tool_handover_line_asset_company"),
        ForeignKeyConstraint(["from_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_handover_line_from_employee"),
        ForeignKeyConstraint(["to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_handover_line_to_employee"),
        CheckConstraint("from_employee_id <> to_employee_id", name="ck_inventory_tool_handover_line_distinct_employees"),
        Index("ix_inventory_tool_handover_line_header", "company_id", "handover_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    handover_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    tool_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    asset_tag: Mapped[str] = mapped_column(String(60), nullable=False)
    from_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class InventoryToolMissingInvestigation(TimestampMixin, Base):
    """Independent investigation of a reusable tool reported missing while issued to a project."""

    __tablename__ = "inventory_tool_missing_investigations"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_tool_missing_investigation_id_company"),
        UniqueConstraint("company_id", "investigation_code", name="uq_inventory_tool_missing_investigation_company_code"),
        ForeignKeyConstraint(["tool_asset_id", "company_id"], ["inventory_tool_assets.id", "inventory_tool_assets.company_id"], name="fk_inventory_tool_missing_asset_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_inventory_tool_missing_project_company"),
        ForeignKeyConstraint(["last_issue_transaction_line_id", "company_id"], ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"], name="fk_inventory_tool_missing_last_issue_line_company"),
        ForeignKeyConstraint(["last_known_custodian_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_missing_custodian_company"),
        ForeignKeyConstraint(["reported_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_missing_reporter_membership"),
        ForeignKeyConstraint(["resolved_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_missing_resolver_membership"),
        ForeignKeyConstraint(["found_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_inventory_tool_missing_finder_company"),
        CheckConstraint("investigation_code = upper(investigation_code) AND length(trim(investigation_code)) > 0", name="ck_inventory_tool_missing_code"),
        CheckConstraint("length(trim(report_reason)) >= 3", name="ck_inventory_tool_missing_report_reason"),
        CheckConstraint("status IN ('open','recovered','confirmed_lost')", name="ck_inventory_tool_missing_status"),
        CheckConstraint(
            "(status='open' AND resolved_at IS NULL AND resolved_by_user_id IS NULL AND resolution_notes IS NULL AND found_by_employee_id IS NULL) OR "
            "(status='recovered' AND resolved_at IS NOT NULL AND resolved_by_user_id IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) >= 3 AND found_by_employee_id IS NOT NULL) OR "
            "(status='confirmed_lost' AND resolved_at IS NOT NULL AND resolved_by_user_id IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) >= 3 AND found_by_employee_id IS NULL)",
            name="ck_inventory_tool_missing_lifecycle_evidence",
        ),
        CheckConstraint("resolved_by_user_id IS NULL OR resolved_by_user_id <> reported_by_user_id", name="ck_inventory_tool_missing_independent_resolution"),
        Index("ix_inventory_tool_missing_project_status_date", "company_id", "project_id", "status", "reported_at"),
        Index("uq_inventory_tool_missing_open_asset", "company_id", "tool_asset_id", unique=True, postgresql_where=text("status='open'")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    investigation_code: Mapped[str] = mapped_column(String(60), nullable=False)
    tool_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    last_issue_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    last_known_custodian_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reported_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    report_reason: Mapped[str] = mapped_column(Text, nullable=False)
    report_notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    found_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)


class InventoryToolMissingInvestigationNote(Base):
    """Append-only progress note on an open missing-tool investigation."""

    __tablename__ = "inventory_tool_missing_investigation_notes"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_inventory_tool_missing_note_id_company"),
        ForeignKeyConstraint(["investigation_id", "company_id"], ["inventory_tool_missing_investigations.id", "inventory_tool_missing_investigations.company_id"], name="fk_inventory_tool_missing_note_header_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_inventory_tool_missing_note_creator_membership"),
        CheckConstraint("length(trim(note_text)) >= 3", name="ck_inventory_tool_missing_note_nonempty"),
        Index("ix_inventory_tool_missing_note_history", "company_id", "investigation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    investigation_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
