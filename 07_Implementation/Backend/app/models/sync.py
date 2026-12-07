import uuid

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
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
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base


class SyncDevice(Base):
    __tablename__ = "sync_devices"
    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_id", "company_id"],
            ["company_memberships.id", "company_memberships.company_id"],
            name="fk_sync_device_membership_company",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "company_id", "membership_id", "installation_id",
            name="uq_sync_device_installation",
        ),
        UniqueConstraint(
            "id", "company_id",
            name="uq_sync_device_id_company",
        ),
        CheckConstraint(
            "device_type IN ('gm_desktop', 'android')",
            name="ck_sync_device_type",
        ),
        CheckConstraint(
            "last_delivered_revision >= 0 AND last_acknowledged_revision >= 0 AND "
            "last_acknowledged_revision <= last_delivered_revision",
            name="ck_sync_device_revision_cursor",
        ),
        Index("ix_sync_devices_company", "company_id"),
        Index("ix_sync_devices_membership", "membership_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", name="fk_sync_devices_company", ondelete="CASCADE"),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, nullable=False
    )
    installation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, nullable=False
    )
    device_name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(String(30), nullable=False)
    platform: Mapped[str | None] = mapped_column(String(80))
    app_version: Mapped[str | None] = mapped_column(String(40))
    device_token_hash: Mapped[str | None] = mapped_column(String(64))
    credential_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    last_delivered_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    last_acknowledged_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class SyncChange(Base):
    __tablename__ = "sync_changes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_change_device_company",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "device_id", "change_id",
            name="uq_sync_change_device_change",
        ),
        UniqueConstraint(
            "id", "company_id",
            name="uq_sync_change_id_company",
        ),
        CheckConstraint(
            "status IN ('received', 'accepted', 'conflict', 'rejected')",
            name="ck_sync_change_status",
        ),
        CheckConstraint(
            "operation_type IN ('create', 'update', 'delete')",
            name="ck_sync_change_operation",
        ),
        CheckConstraint(
            "base_revision IS NULL OR base_revision >= 0",
            name="ck_sync_change_base_revision",
        ),
        Index(
            "ix_sync_changes_company_received",
            "company_id", "received_at",
        ),
        Index(
            "ix_sync_changes_company_entity",
            "company_id", "entity_type", "entity_id",
        ),
        Index(
            "ix_sync_changes_device_status",
            "device_id", "status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", name="fk_sync_changes_company", ondelete="CASCADE"),
        nullable=False,
    )
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    change_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", name="fk_sync_changes_actor", ondelete="RESTRICT"),
        nullable=False,
    )
    origin_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", name="fk_sync_changes_origin", ondelete="RESTRICT"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    base_revision: Mapped[int | None] = mapped_column(BigInteger)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="received"
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )



class SyncCompanySequence(Base):
    """Monotonic company-wide sequence for centrally committed sync events."""

    __tablename__ = "sync_company_sequences"
    __table_args__ = (
        CheckConstraint("last_revision >= 0", name="ck_sync_company_sequence_nonnegative"),
    )

    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True
    )
    last_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class SyncEntityRevision(Base):
    """Current server revision for one company-owned entity identity."""

    __tablename__ = "sync_entity_revisions"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "entity_type", "entity_id",
            name="uq_sync_entity_revision_identity",
        ),
        CheckConstraint("entity_type = lower(entity_type)", name="ck_sync_entity_revision_type_lower"),
        CheckConstraint("current_revision >= 0", name="ck_sync_entity_revision_nonnegative"),
        Index(
            "ix_sync_entity_revisions_company_entity",
            "company_id", "entity_type", "entity_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    current_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class SyncOutboxEvent(Base):
    """Durable ordered record of a centrally committed company change."""

    __tablename__ = "sync_outbox_events"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_sync_outbox_event_id_company"),
        UniqueConstraint(
            "company_id", "company_revision",
            name="uq_sync_outbox_company_revision",
        ),
        UniqueConstraint(
            "company_id", "entity_type", "entity_id", "entity_revision",
            name="uq_sync_outbox_entity_revision",
        ),
        UniqueConstraint(
            "company_id", "source_change_id",
            name="uq_sync_outbox_source_change",
        ),
        ForeignKeyConstraint(
            ["actor_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_sync_outbox_actor_membership",
        ),
        ForeignKeyConstraint(
            ["origin_device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_outbox_origin_device_company",
        ),
        ForeignKeyConstraint(
            ["source_change_id", "company_id"],
            ["sync_changes.id", "sync_changes.company_id"],
            name="fk_sync_outbox_source_change_company",
        ),
        CheckConstraint("company_revision >= 1", name="ck_sync_outbox_company_revision_positive"),
        CheckConstraint("entity_revision >= 1", name="ck_sync_outbox_entity_revision_positive"),
        CheckConstraint("schema_version >= 1", name="ck_sync_outbox_schema_version_positive"),
        CheckConstraint(
            "operation_type IN ('create', 'update', 'delete')",
            name="ck_sync_outbox_operation_type",
        ),
        CheckConstraint(
            "is_tombstone = (operation_type = 'delete')",
            name="ck_sync_outbox_tombstone_operation",
        ),
        CheckConstraint("entity_type = lower(entity_type)", name="ck_sync_outbox_entity_type_lower"),
        CheckConstraint(
            "source_change_id IS NULL OR origin_device_id IS NOT NULL",
            name="ck_sync_outbox_source_requires_device",
        ),
        Index(
            "ix_sync_outbox_company_revision",
            "company_id", "company_revision",
        ),
        Index(
            "ix_sync_outbox_entity_history",
            "company_id", "entity_type", "entity_id", "entity_revision",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    company_revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_tombstone: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    schema_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    entity_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    actor_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    origin_device_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_change_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SyncConflict(Base):
    """Preserved conflict requiring an explicit resolution decision."""

    __tablename__ = "sync_conflicts"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_sync_conflict_id_company"),
        UniqueConstraint(
            "company_id", "sync_change_id",
            name="uq_sync_conflict_change",
        ),
        ForeignKeyConstraint(
            ["sync_change_id", "company_id"],
            ["sync_changes.id", "sync_changes.company_id"],
            name="fk_sync_conflict_change_company",
        ),
        ForeignKeyConstraint(
            ["resolved_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_sync_conflict_resolver_membership",
        ),
        CheckConstraint(
            "conflict_type IN ('concurrent_update', 'authority_changed', 'stale_reference', "
            "'safety_restriction', 'business_rule_violation', 'unknown')",
            name="ck_sync_conflict_type",
        ),
        CheckConstraint(
            "status IN ('open', 'resolved', 'accepted', 'rejected', 'superseded')",
            name="ck_sync_conflict_status",
        ),
        CheckConstraint(
            "entity_type = lower(entity_type)",
            name="ck_sync_conflict_entity_type_lower",
        ),
        CheckConstraint(
            "resolution_type IS NULL OR resolution_type IN ('keep_server', 'accept_incoming', 'merge', 'custom', 'reject', 'supersede')",
            name="ck_sync_conflict_resolution_type",
        ),
        CheckConstraint(
            "status = 'open' OR (resolution_type IS NOT NULL AND resolution_reason IS NOT NULL)",
            name="ck_sync_conflict_resolution_details",
        ),
        CheckConstraint(
            "base_revision IS NULL OR base_revision >= 0",
            name="ck_sync_conflict_base_revision",
        ),
        CheckConstraint(
            "server_revision IS NULL OR server_revision >= 0",
            name="ck_sync_conflict_server_revision",
        ),
        CheckConstraint(
            "(status = 'open' AND resolved_by_user_id IS NULL AND resolved_at IS NULL) OR "
            "(status <> 'open' AND resolved_by_user_id IS NOT NULL AND resolved_at IS NOT NULL)",
            name="ck_sync_conflict_resolution_actor_time",
        ),
        Index(
            "ix_sync_conflicts_company_status_created",
            "company_id", "status", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    sync_change_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    base_revision: Mapped[int | None] = mapped_column(BigInteger)
    server_revision: Mapped[int | None] = mapped_column(BigInteger)
    conflict_type: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="open")
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    resolution_type: Mapped[str | None] = mapped_column(String(40))
    resolution_payload: Mapped[dict | None] = mapped_column(JSONB)
    resolution_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    resolved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SyncAuthAuditThrottle(Base):
    """Limits permanent failed-authentication audit events per device."""

    __tablename__ = "sync_auth_audit_throttles"

    device_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey(
            "sync_devices.id",
            name="fk_sync_auth_audit_throttle_device",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )
    last_audit_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )


class SyncDeviceDeliveryState(Base):
    """Independent filtered-feed cursor and entitlement epoch for one device."""

    __tablename__ = "sync_device_delivery_states"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_delivery_state_device_company",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "scanned_through_revision >= 0 AND next_delivery_sequence >= 1 "
            "AND last_acknowledged_sequence >= 0 "
            "AND last_acknowledged_sequence < next_delivery_sequence",
            name="ck_sync_delivery_state_cursors",
        ),
        CheckConstraint("policy_epoch >= 1", name="ck_sync_delivery_state_epoch"),
    )

    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    scanned_through_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    next_delivery_sequence: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=1, server_default="1"
    )
    last_acknowledged_sequence: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    policy_epoch: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    policy_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    last_scope_validation_date: Mapped[date | None] = mapped_column(Date)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class SyncDeviceDeliveryEntry(Base):
    """One authorised outbox event issued in a device-local sequence."""

    __tablename__ = "sync_device_delivery_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_delivery_entry_device_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["outbox_event_id", "company_id"],
            ["sync_outbox_events.id", "sync_outbox_events.company_id"],
            name="fk_sync_delivery_entry_outbox_company",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "device_id", "delivery_sequence",
            name="uq_sync_delivery_entry_device_sequence",
        ),
        UniqueConstraint(
            "device_id", "outbox_event_id",
            name="uq_sync_delivery_entry_device_event",
        ),
        CheckConstraint("delivery_sequence >= 1", name="ck_sync_delivery_entry_sequence"),
        CheckConstraint("company_revision >= 1 AND entity_revision >= 1", name="ck_sync_delivery_entry_revisions"),
        CheckConstraint("schema_version >= 1", name="ck_sync_delivery_entry_schema_version"),
        CheckConstraint("operation_type IN ('create', 'update', 'delete')", name="ck_sync_delivery_entry_operation"),
        CheckConstraint("is_tombstone = (operation_type = 'delete')", name="ck_sync_delivery_entry_tombstone"),
        Index(
            "ix_sync_delivery_entry_pending",
            "device_id", "delivery_sequence",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    delivery_sequence: Mapped[int] = mapped_column(BigInteger, nullable=False)
    outbox_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    operation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_tombstone: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    policy_epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SyncDeviceDeliveredEntity(Base):
    """Tracks entity identities present in a device cache, including snapshots."""

    __tablename__ = "sync_device_delivered_entities"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_delivered_entity_device_company",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "device_id", "entity_type", "entity_id",
            name="uq_sync_delivered_entity_device_identity",
        ),
        CheckConstraint("policy_epoch >= 1", name="ck_sync_delivered_entity_epoch"),
        CheckConstraint(
            "last_delivered_company_revision >= 0",
            name="ck_sync_delivered_entity_revision",
        ),
        CheckConstraint(
            "entity_type = lower(entity_type)",
            name="ck_sync_delivered_entity_type_lower",
        ),
        Index(
            "ix_sync_delivered_entity_device_epoch",
            "device_id", "policy_epoch",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    policy_epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    last_delivered_company_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False
    )
    last_delivered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SyncDeviceSnapshot(Base):
    """Immutable staged snapshot awaiting explicit device installation acknowledgement."""

    __tablename__ = "sync_device_snapshots"
    __table_args__ = (
        ForeignKeyConstraint(
            ["device_id", "company_id"],
            ["sync_devices.id", "sync_devices.company_id"],
            name="fk_sync_device_snapshot_device_company",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "id", "device_id", "company_id",
            name="uq_sync_device_snapshot_identity_device_company",
        ),
        CheckConstraint("policy_epoch >= 1", name="ck_sync_device_snapshot_epoch"),
        CheckConstraint("snapshot_revision >= 0", name="ck_sync_device_snapshot_revision"),
        CheckConstraint("item_count >= 0", name="ck_sync_device_snapshot_item_count"),
        CheckConstraint(
            "status IN ('building', 'ready', 'acknowledged', 'invalidated', 'expired')",
            name="ck_sync_device_snapshot_status",
        ),
        CheckConstraint("length(manifest_sha256) = 64", name="ck_sync_device_snapshot_digest"),
        CheckConstraint("expires_at > created_at", name="ck_sync_device_snapshot_expiry"),
        CheckConstraint(
            "(status = 'acknowledged') = (acknowledged_at IS NOT NULL)",
            name="ck_sync_device_snapshot_acknowledged_at",
        ),
        Index("ix_sync_device_snapshot_device_status", "device_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    policy_epoch: Mapped[int] = mapped_column(Integer, nullable=False)
    policy_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot_revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="building", server_default="building"
    )
    item_count: Mapped[int] = mapped_column(Integer, nullable=False)
    manifest_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SyncDeviceSnapshotItem(Base):
    """One immutable, ordered JSON projection in a staged device snapshot."""

    __tablename__ = "sync_device_snapshot_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["snapshot_id", "device_id", "company_id"],
            ["sync_device_snapshots.id", "sync_device_snapshots.device_id", "sync_device_snapshots.company_id"],
            name="fk_sync_device_snapshot_item_snapshot_device_company",
            ondelete="CASCADE",
        ),
        CheckConstraint("ordinal >= 0", name="ck_sync_device_snapshot_item_ordinal"),
        CheckConstraint("schema_version >= 1", name="ck_sync_device_snapshot_item_schema_version"),
        CheckConstraint("entity_revision >= 0", name="ck_sync_device_snapshot_item_entity_revision"),
        CheckConstraint("entity_type = lower(entity_type)", name="ck_sync_device_snapshot_item_entity_type"),
        CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_sync_device_snapshot_item_payload_object"),
        UniqueConstraint("snapshot_id", "entity_type", "entity_id", name="uq_sync_device_snapshot_item_entity"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    ordinal: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    schema_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    entity_revision: Mapped[int] = mapped_column(
        BigInteger, nullable=False, default=0, server_default="0"
    )
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)


class SyncDeviceSnapshotPageRead(Base):
    """Records that a fixed snapshot page was requested for delivery."""

    __tablename__ = "sync_device_snapshot_page_reads"
    __table_args__ = (
        ForeignKeyConstraint(
            ["snapshot_id", "device_id", "company_id"],
            ["sync_device_snapshots.id", "sync_device_snapshots.device_id", "sync_device_snapshots.company_id"],
            name="fk_sync_device_snapshot_page_read_snapshot_device_company",
            ondelete="CASCADE",
        ),
        CheckConstraint("page_number >= 0", name="ck_sync_device_snapshot_page_read_number"),
    )

    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    page_number: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    first_served_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
