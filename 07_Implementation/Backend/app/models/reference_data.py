import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class ReferenceDataCategory(TimestampMixin, Base):
    """Company-owned category defining a reusable reference-data namespace."""

    __tablename__ = "reference_data_categories"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_reference_category_id_company",
        ),
        UniqueConstraint(
            "company_id", "code",
            name="uq_reference_category_company_code",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_reference_category_creator_membership",
        ),
        CheckConstraint(
            "code = upper(code)",
            name="ck_reference_category_code_upper",
        ),
        CheckConstraint(
            "owner_module = lower(owner_module)",
            name="ck_reference_category_owner_module_lower",
        ),
        Index(
            "ix_reference_category_company_active",
            "company_id", "is_active", "code",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    owner_module: Mapped[str] = mapped_column(String(40), nullable=False)
    allow_custom_values: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    is_hierarchical: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class ReferenceDataItem(Base):
    """Stable identity for a company reference value; labels live in versions."""

    __tablename__ = "reference_data_items"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "category_id",
            name="uq_reference_item_id_company_category",
        ),
        UniqueConstraint(
            "company_id", "category_id", "code",
            name="uq_reference_item_company_category_code",
        ),
        ForeignKeyConstraint(
            ["category_id", "company_id"],
            ["reference_data_categories.id", "reference_data_categories.company_id"],
            name="fk_reference_item_category_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_reference_item_creator_membership",
        ),
        CheckConstraint(
            "code = upper(code)",
            name="ck_reference_item_code_upper",
        ),
        Index(
            "ix_reference_item_category",
            "company_id", "category_id", "code",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class ReferenceDataItemVersion(Base):
    """Append-only, effective-dated presentation and status of a reference value."""

    __tablename__ = "reference_data_item_versions"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", "category_id", "item_id",
            name="uq_reference_item_version_id_scope",
        ),
        UniqueConstraint(
            "company_id", "category_id", "item_id", "version_number",
            name="uq_reference_item_version_number",
        ),
        UniqueConstraint(
            "company_id", "category_id", "item_id", "effective_from",
            name="uq_reference_item_version_effective",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id", "category_id"],
            ["reference_data_items.id", "reference_data_items.company_id",
             "reference_data_items.category_id"],
            name="fk_reference_version_item_scope",
        ),
        ForeignKeyConstraint(
            ["parent_item_id", "company_id", "category_id"],
            ["reference_data_items.id", "reference_data_items.company_id",
             "reference_data_items.category_id"],
            name="fk_reference_version_parent_scope",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_reference_version_creator_membership",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="ck_reference_item_version_positive",
        ),
        CheckConstraint(
            "parent_item_id IS NULL OR parent_item_id <> item_id",
            name="ck_reference_item_not_own_parent",
        ),
        Index(
            "ix_reference_item_version_asof",
            "company_id", "category_id", "item_id", "effective_from",
        ),
        Index(
            "ix_reference_item_version_parent",
            "company_id", "category_id", "parent_item_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    version_number: Mapped[int] = mapped_column(nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    parent_item_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    change_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
