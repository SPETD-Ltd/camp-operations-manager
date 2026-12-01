import uuid

from datetime import datetime

from sqlalchemy import (
    Boolean,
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
    text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.db_base import Base
from app.models.core import TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        Index(
            "uq_users_username_lower",
            text("lower(username)"),
            unique=True,
        ),
        Index(
            "uq_users_email_lower",
            text("lower(email)"),
            unique=True,
            postgresql_where=text("email IS NOT NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(
        String(80), unique=True, nullable=False
    )
    email: Mapped[str | None] = mapped_column(
        String(254), unique=True
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )


class CompanyMembership(TimestampMixin, Base):
    __tablename__ = "company_memberships"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "company_id",
            name="uq_membership_user_company",
        ),
        UniqueConstraint("id", "company_id", name="uq_membership_id_company"),
        Index("ix_membership_company", "company_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )


class Role(TimestampMixin, Base):
    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "code", name="uq_role_company_code"
        ),
        UniqueConstraint("id", "company_id", name="uq_role_id_company"),
        CheckConstraint(
            "(is_system_role = true AND company_id IS NULL) OR "
            "(is_system_role = false AND company_id IS NOT NULL)",
            name="ck_role_company_ownership",
        ),
        Index(
            "uq_role_system_code",
            "code",
            unique=True,
            postgresql_where=text("company_id IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("companies.id")
    )
    code: Mapped[str] = mapped_column(
        String(60), nullable=False
    )
    name: Mapped[str] = mapped_column(
        String(120), nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(500))
    is_system_role: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    # Company-owned roles may explicitly track a system template. The
    # permission snapshot is the template baseline at the last reconciliation.
    # NULL means legacy/unlinked and must never be reconciled automatically.
    template_code: Mapped[str | None] = mapped_column(String(60))
    template_version: Mapped[str | None] = mapped_column(String(64))
    template_baseline_permissions: Mapped[list[str] | None] = mapped_column(JSONB)


class Permission(TimestampMixin, Base):
    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    code: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(500))


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    permission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    )


class MembershipRole(TimestampMixin, Base):
    __tablename__ = "membership_roles"
    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_id", "company_id"],
            ["company_memberships.id", "company_memberships.company_id"],
            name="fk_membership_role_membership_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["role_id", "company_id"],
            ["roles.id", "roles.company_id"],
            name="fk_membership_role_role_company",
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_membership_role_site_company",
        ),
        ForeignKeyConstraint(
            ["department_id", "company_id"],
            ["departments.id", "departments.company_id"],
            name="fk_membership_role_department_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_membership_role_project_company",
        ),
        CheckConstraint(
            "scope_type IN ('company', 'site', 'department', 'project')",
            name="ck_membership_role_scope_type",
        ),
        CheckConstraint(
            "(scope_type = 'company' AND site_id IS NULL "
            "AND department_id IS NULL AND project_id IS NULL) OR "
            "(scope_type = 'site' AND site_id IS NOT NULL "
            "AND department_id IS NULL AND project_id IS NULL) OR "
            "(scope_type = 'department' AND site_id IS NULL "
            "AND department_id IS NOT NULL AND project_id IS NULL) OR "
            "(scope_type = 'project' AND site_id IS NULL "
            "AND department_id IS NULL AND project_id IS NOT NULL)",
            name="ck_membership_role_scope_target",
        ),
        Index(
            "uq_membership_role_company",
            "membership_id", "role_id",
            unique=True,
            postgresql_where=text("scope_type = 'company' AND is_active IS TRUE"),
        ),
        Index(
            "uq_membership_role_site",
            "membership_id", "role_id", "site_id",
            unique=True,
            postgresql_where=text("scope_type = 'site' AND is_active IS TRUE"),
        ),
        Index(
            "uq_membership_role_department",
            "membership_id", "role_id", "department_id",
            unique=True,
            postgresql_where=text("scope_type = 'department' AND is_active IS TRUE"),
        ),
        Index(
            "uq_membership_role_project",
            "membership_id", "role_id", "project_id",
            unique=True,
            postgresql_where=text("scope_type = 'project' AND is_active IS TRUE"),
        ),
        Index("ix_membership_role_membership", "membership_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("company_memberships.id", ondelete="CASCADE"),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("roles.id"), nullable=False
    )
    scope_type: Mapped[str] = mapped_column(
        String(20), default="company", nullable=False
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("sites.id")
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("departments.id")
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("projects.id")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (
        Index("ix_auth_session_user", "user_id"),
        Index("ix_auth_session_expiry", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_jti: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(500))


class LoginRateLimit(Base):
    __tablename__ = "login_rate_limits"
    __table_args__ = (
        CheckConstraint(
            "attempts >= 0",
            name="ck_login_rate_limits_attempts_nonnegative",
        ),
        Index("ix_login_rate_limits_blocked_until", "blocked_until"),
    )

    key_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    attempts: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    blocked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
