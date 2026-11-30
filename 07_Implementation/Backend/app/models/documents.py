import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class Document(TimestampMixin, Base):
    """Stable logical identity for one managed company document."""

    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_document_id_company"),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_creator_membership",
        ),
        ForeignKeyConstraint(
            ["captured_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_capture_actor_membership",
        ),
        ForeignKeyConstraint(
            ["originating_device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_document_originating_device_company",
        ),
        ForeignKeyConstraint(
            ["category_item_id", "company_id", "category_id"],
            ["reference_data_items.id", "reference_data_items.company_id",
             "reference_data_items.category_id"],
            name="fk_document_category_item_company",
        ),
        CheckConstraint(
            "(category_id IS NULL AND category_item_id IS NULL) OR "
            "(category_id IS NOT NULL AND category_item_id IS NOT NULL)",
            name="ck_document_category_pair",
        ),
        CheckConstraint(
            "length(trim(title)) > 0",
            name="ck_document_title_nonempty",
        ),
        CheckConstraint(
            "confidentiality IN ('general', 'internal', 'confidential', 'restricted')",
            name="ck_document_confidentiality",
        ),
        CheckConstraint(
            "status IN ('active', 'archived', 'withdrawn')",
            name="ck_document_status",
        ),
        Index(
            "ix_documents_company_status_created",
            "company_id", "status", "created_at",
        ),
        Index(
            "ix_documents_company_category",
            "company_id", "category_id", "category_item_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    category_item_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    confidentiality: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="internal"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="active"
    )
    retention_classification: Mapped[str | None] = mapped_column(String(60))
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    captured_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    originating_device_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class DocumentVersion(Base):
    """Immutable metadata for one original file version."""

    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_document_version_id_company",
        ),
        UniqueConstraint(
            "id", "company_id", "document_id",
            name="uq_document_version_id_company_document",
        ),
        UniqueConstraint(
            "company_id", "document_id", "version_number",
            name="uq_document_version_number",
        ),
        ForeignKeyConstraint(
            ["document_id", "company_id"],
            ["documents.id", "documents.company_id"],
            name="fk_document_version_document_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_version_creator_membership",
        ),
        ForeignKeyConstraint(
            ["uploaded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_version_uploader_membership",
        ),
        CheckConstraint(
            "length(trim(original_filename)) > 0",
            name="ck_document_version_filename_nonempty",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="ck_document_version_positive",
        ),
        CheckConstraint(
            "upload_status IN ('pending_upload', 'uploading', 'stored', 'verified', 'failed')",
            name="ck_document_version_upload_status",
        ),
        CheckConstraint(
            "file_size_bytes IS NULL OR file_size_bytes >= 0",
            name="ck_document_version_file_size",
        ),
        CheckConstraint(
            "sha256_checksum IS NULL OR "
            "(length(sha256_checksum) = 64 AND sha256_checksum ~ '^[0-9a-f]{64}$')",
            name="ck_document_version_sha256",
        ),
        CheckConstraint(
            "upload_status NOT IN ('stored', 'verified') OR "
            "(file_size_bytes IS NOT NULL AND sha256_checksum IS NOT NULL AND mime_type IS NOT NULL)",
            name="ck_document_version_stored_metadata",
        ),
        Index(
            "ix_document_versions_document",
            "company_id", "document_id", "version_number",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(160))
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64))
    upload_status: Mapped[str] = mapped_column(
        String(24), nullable=False, server_default="pending_upload"
    )
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    change_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    uploaded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DocumentStorageLocation(Base):
    """Logical storage provider/location; physical root paths stay in server config."""

    __tablename__ = "document_storage_locations"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_document_storage_location_id_company",
        ),
        UniqueConstraint(
            "company_id", "code",
            name="uq_document_storage_location_company_code",
        ),
        CheckConstraint("code = upper(code)", name="ck_document_storage_location_code_upper"),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_storage_location_creator_membership",
        ),
        CheckConstraint(
            "storage_type IN ('local', 'nas', 'object', 'remote', 'device')",
            name="ck_document_storage_location_type",
        ),
        CheckConstraint(
            "encryption_status IN ('encrypted', 'unencrypted', 'unknown')",
            name="ck_document_storage_location_encryption",
        ),
        CheckConstraint(
            "health_status IN ('unknown', 'available', 'degraded', 'unavailable')",
            name="ck_document_storage_location_health",
        ),
        Index(
            "ix_document_storage_locations_company_active",
            "company_id", "is_active", "code",
        ),
        Index(
            "uq_document_storage_primary_company",
            "company_id", unique=True,
            postgresql_where=text("is_primary IS TRUE AND is_active IS TRUE"),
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
    storage_type: Mapped[str] = mapped_column(String(20), nullable=False)
    provider_code: Mapped[str] = mapped_column(String(60), nullable=False)
    encryption_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="unknown"
    )
    health_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="unknown"
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    last_health_check_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DocumentStorageCopy(Base):
    """A physical copy of a versioned file in one configured storage location."""

    __tablename__ = "document_storage_copies"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_document_storage_copy_id_company",
        ),
        UniqueConstraint(
            "company_id", "document_version_id", "storage_location_id", "copy_role",
            name="uq_document_storage_copy_role",
        ),
        ForeignKeyConstraint(
            ["document_version_id", "company_id"],
            ["document_versions.id", "document_versions.company_id"],
            name="fk_document_storage_copy_version_company",
        ),
        ForeignKeyConstraint(
            ["storage_location_id", "company_id"],
            ["document_storage_locations.id", "document_storage_locations.company_id"],
            name="fk_document_storage_copy_location_company",
        ),
        CheckConstraint(
            "copy_role IN ('primary', 'replica', 'backup', 'device_cache')",
            name="ck_document_storage_copy_role",
        ),
        CheckConstraint(
            "replication_status IN ('pending', 'available', 'verified', 'failed', 'revoked')",
            name="ck_document_storage_copy_status",
        ),
        CheckConstraint(
            r"storage_key <> '' AND storage_key NOT LIKE '/%' AND storage_key !~ '(^|/)\.\.?(/|$)'",
            name="ck_document_storage_copy_relative_key",
        ),
        Index(
            "ix_document_storage_copy_version_status",
            "company_id", "document_version_id", "replication_status",
        ),
        Index(
            "uq_document_storage_version_primary_copy",
            "company_id", "document_version_id", unique=True,
            postgresql_where=text("copy_role = 'primary' AND replication_status NOT IN ('failed', 'revoked')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    document_version_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    storage_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(700), nullable=False)
    copy_role: Mapped[str] = mapped_column(String(20), nullable=False)
    replication_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending"
    )
    checksum_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class DocumentAttachment(Base):
    """Auditable link from a managed document/version to an operational record."""

    __tablename__ = "document_attachments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id",
            name="uq_document_attachment_id_company",
        ),
        ForeignKeyConstraint(
            ["document_id", "company_id"],
            ["documents.id", "documents.company_id"],
            name="fk_document_attachment_document_company",
        ),
        ForeignKeyConstraint(
            ["document_version_id", "company_id", "document_id"],
            ["document_versions.id", "document_versions.company_id",
             "document_versions.document_id"],
            name="fk_document_attachment_version_document",
        ),
        ForeignKeyConstraint(
            ["attached_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_attachment_actor_membership",
        ),
        ForeignKeyConstraint(
            ["detached_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_document_detachment_actor_membership",
        ),
        CheckConstraint(
            "target_record_type = lower(target_record_type)",
            name="ck_document_attachment_target_type_lower",
        ),
        CheckConstraint(
            "(detached_at IS NULL AND detached_by_user_id IS NULL) OR "
            "(detached_at IS NOT NULL AND detached_by_user_id IS NOT NULL)",
            name="ck_document_attachment_detach_pair",
        ),
        Index(
            "ix_document_attachment_target",
            "company_id", "target_record_type", "target_record_id",
        ),
        Index(
            "uq_document_attachment_active_target",
            "company_id", "document_id", "target_record_type", "target_record_id",
            unique=True,
            postgresql_where=text("detached_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    document_version_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    target_record_type: Mapped[str] = mapped_column(String(60), nullable=False)
    target_record_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    attachment_purpose: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    attached_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    attached_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    detached_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    detached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
