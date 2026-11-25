import uuid

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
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
    base_revision: Mapped[int | None] = mapped_column(Integer)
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
