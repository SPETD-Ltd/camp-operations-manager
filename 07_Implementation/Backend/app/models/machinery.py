import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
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
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class MachineryCategory(TimestampMixin, Base):
    """Company-controlled high-level machinery/equipment classification."""

    __tablename__ = "machinery_categories"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_category_id_company"),
        UniqueConstraint("company_id", "code", name="uq_machinery_category_company_code"),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_category_creator_membership",
        ),
        CheckConstraint("code = upper(code)", name="ck_machinery_category_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_machinery_category_name_nonempty"),
        Index("ix_machinery_category_company_active", "company_id", "is_active", "code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    requires_operator: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    requires_prestart_inspection: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryType(TimestampMixin, Base):
    """Operational type definition used by assets and competency requirements."""

    __tablename__ = "machinery_types"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_type_id_company"),
        UniqueConstraint("company_id", "code", name="uq_machinery_type_company_code"),
        ForeignKeyConstraint(
            ["category_id", "company_id"],
            ["machinery_categories.id", "machinery_categories.company_id"],
            name="fk_machinery_type_category_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_type_creator_membership",
        ),
        CheckConstraint("code = upper(code)", name="ck_machinery_type_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_machinery_type_name_nonempty"),
        CheckConstraint(
            "meter_type IN ('hour_meter', 'odometer', 'none', 'other')",
            name="ck_machinery_type_meter_type",
        ),
        Index("ix_machinery_type_company_category", "company_id", "category_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    meter_type: Mapped[str] = mapped_column(String(20), nullable=False, server_default="hour_meter")
    requires_operator_authorisation: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    requires_prestart_inspection: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryTypeAuthorisationRequirement(Base):
    """Authorisation definitions required for independent operation of a type."""

    __tablename__ = "machinery_type_authorisation_requirements"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "machinery_type_id", "authorisation_definition_id",
            name="uq_machinery_type_authorisation_requirement",
        ),
        ForeignKeyConstraint(
            ["machinery_type_id", "company_id"],
            ["machinery_types.id", "machinery_types.company_id"],
            name="fk_machinery_type_requirement_type_company",
        ),
        ForeignKeyConstraint(
            ["authorisation_definition_id", "company_id"],
            ["authorisation_definitions.id", "authorisation_definitions.company_id"],
            name="fk_machinery_type_requirement_definition_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_type_requirement_creator_membership",
        ),
        CheckConstraint(
            "length(trim(minimum_authorisation_level)) > 0",
            name="ck_machinery_type_requirement_level",
        ),
        Index(
            "ix_machinery_type_requirement_type",
            "company_id", "machinery_type_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_type_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    authorisation_definition_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    minimum_authorisation_level: Mapped[str] = mapped_column(String(50), nullable=False)
    is_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryAsset(TimestampMixin, Base):
    """Permanent identity of a physical machine, vehicle or equipment asset."""

    __tablename__ = "machinery_assets"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_asset_id_company"),
        UniqueConstraint("company_id", "asset_code", name="uq_machinery_asset_company_code"),
        ForeignKeyConstraint(
            ["machinery_type_id", "company_id"],
            ["machinery_types.id", "machinery_types.company_id"],
            name="fk_machinery_asset_type_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_asset_creator_membership",
        ),
        CheckConstraint("asset_code = upper(asset_code)", name="ck_machinery_asset_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_machinery_asset_name_nonempty"),
        CheckConstraint(
            "lifecycle_status IN ('active', 'retired', 'disposed', 'sold', 'lost')",
            name="ck_machinery_asset_lifecycle_status",
        ),
        CheckConstraint(
            "manufacture_year IS NULL OR manufacture_year BETWEEN 1900 AND 2200",
            name="ck_machinery_asset_manufacture_year",
        ),
        CheckConstraint(
            "commissioning_date IS NULL OR acquisition_date IS NULL OR commissioning_date >= acquisition_date",
            name="ck_machinery_asset_commissioning_date",
        ),
        Index("ix_machinery_asset_company_lifecycle", "company_id", "lifecycle_status", "asset_code"),
        Index(
            "uq_machinery_asset_company_serial",
            "company_id", "serial_number", unique=True,
            postgresql_where=text("serial_number IS NOT NULL AND length(trim(serial_number)) > 0"),
        ),
        Index(
            "uq_machinery_asset_company_registration",
            "company_id", "registration_number", unique=True,
            postgresql_where=text("registration_number IS NOT NULL AND length(trim(registration_number)) > 0"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    asset_code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    machinery_type_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(100))
    model: Mapped[str | None] = mapped_column(String(100))
    serial_number: Mapped[str | None] = mapped_column(String(120))
    registration_number: Mapped[str | None] = mapped_column(String(60))
    manufacture_year: Mapped[int | None] = mapped_column(Integer)
    acquisition_date: Mapped[date | None] = mapped_column(Date)
    commissioning_date: Mapped[date | None] = mapped_column(Date)
    lifecycle_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryLifecycleEvent(Base):
    """Append-only legal lifecycle history for a machinery asset."""

    __tablename__ = "machinery_lifecycle_events"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_lifecycle_event_id_company"),
        UniqueConstraint(
            "company_id", "machinery_asset_id", "effective_at",
            name="uq_machinery_lifecycle_event_effective",
        ),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_lifecycle_event_asset_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_lifecycle_event_recorder_membership",
        ),
        CheckConstraint(
            "status IN ('active', 'retired', 'disposed', 'sold', 'lost')",
            name="ck_machinery_lifecycle_event_status",
        ),
        CheckConstraint(
            "length(trim(reason)) > 0",
            name="ck_machinery_lifecycle_event_reason",
        ),
        Index(
            "ix_machinery_lifecycle_event_asset_time",
            "company_id", "machinery_asset_id", "effective_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryOwnershipPeriod(Base):
    """Date-ranged legal/operational ownership or supply arrangement."""

    __tablename__ = "machinery_ownership_periods"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_ownership_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_ownership_asset_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_ownership_recorder_membership",
        ),
        CheckConstraint(
            "ownership_type IN ('owned', 'leased', 'rented', 'contractor_supplied', 'loaned', 'other')",
            name="ck_machinery_ownership_type",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_machinery_ownership_dates",
        ),
        CheckConstraint(
            "ownership_type = 'owned' OR (provider_name IS NOT NULL AND length(trim(provider_name)) > 0)",
            name="ck_machinery_ownership_provider",
        ),
        Index(
            "uq_machinery_ownership_current",
            "company_id", "machinery_asset_id", unique=True,
            postgresql_where=text("end_date IS NULL"),
        ),
        Index(
            "ix_machinery_ownership_history",
            "company_id", "machinery_asset_id", "start_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ownership_type: Mapped[str] = mapped_column(String(30), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(160))
    provider_name: Mapped[str | None] = mapped_column(String(160))
    agreement_reference: Mapped[str | None] = mapped_column(String(120))
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryLocationEvent(Base):
    """Append-only history of a machine's physical location."""

    __tablename__ = "machinery_location_events"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_location_event_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_location_event_asset_company",
        ),
        ForeignKeyConstraint(
            ["from_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_machinery_location_event_from_location",
        ),
        ForeignKeyConstraint(
            ["to_location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_machinery_location_event_to_location",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_location_event_recorder_membership",
        ),
        CheckConstraint(
            "event_type IN ('arrival', 'transfer', 'departure', 'external_service', 'other')",
            name="ck_machinery_location_event_type",
        ),
        CheckConstraint(
            "to_location_id IS NOT NULL OR (external_location_name IS NOT NULL AND length(trim(external_location_name)) > 0)",
            name="ck_machinery_location_event_destination",
        ),
        CheckConstraint(
            "length(trim(reason)) > 0",
            name="ck_machinery_location_event_reason",
        ),
        CheckConstraint(
            "from_location_id IS NULL OR to_location_id IS NULL OR from_location_id <> to_location_id",
            name="ck_machinery_location_event_distinct_locations",
        ),
        Index(
            "ix_machinery_location_event_asset_time",
            "company_id", "machinery_asset_id", "effective_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    from_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    to_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    external_location_name: Mapped[str | None] = mapped_column(String(200))
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryOperationalStatusEvent(Base):
    """Append-only operational readiness/status history for a machine."""

    __tablename__ = "machinery_operational_status_events"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_status_event_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_status_event_asset_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_status_event_recorder_membership",
        ),
        ForeignKeyConstraint(
            ["safety_restriction_id", "company_id"],
            ["safety_operational_restrictions.id", "safety_operational_restrictions.company_id"],
            name="fk_machinery_status_event_safety_restriction_company",
        ),
        CheckConstraint(
            "status IN ('available', 'assigned', 'maintenance_due', 'under_maintenance', 'breakdown', 'awaiting_parts', 'restricted', 'out_of_service')",
            name="ck_machinery_status_event_status",
        ),
        CheckConstraint("length(trim(reason)) > 0", name="ck_machinery_status_event_reason"),
        CheckConstraint(
            "(status = 'restricted' AND safety_restriction_id IS NOT NULL) OR "
            "(status <> 'restricted' AND safety_restriction_id IS NULL)",
            name="ck_machinery_status_event_restriction_link",
        ),
        Index(
            "ix_machinery_status_event_asset_time",
            "company_id", "machinery_asset_id", "effective_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    safety_restriction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryProjectAssignment(Base):
    """Date-ranged assignment of one asset to a project."""

    __tablename__ = "machinery_project_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_project_assignment_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_project_assignment_asset_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_project_assignment_project_company",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_project_assignment_actor_membership",
        ),
        CheckConstraint(
            "end_at IS NULL OR end_at > start_at",
            name="ck_machinery_project_assignment_dates",
        ),
        Index(
            "uq_machinery_project_assignment_current",
            "company_id", "machinery_asset_id", unique=True,
            postgresql_where=text("end_at IS NULL"),
        ),
        Index(
            "ix_machinery_project_assignment_project_dates",
            "company_id", "project_id", "start_at", "end_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    purpose: Mapped[str | None] = mapped_column(String(160))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryOperatorAssignment(Base):
    """Date/time-ranged operator appointment tied to employee authorisation evidence."""

    __tablename__ = "machinery_operator_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_operator_assignment_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_operator_assignment_asset_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_operator_assignment_employee_company",
        ),
        ForeignKeyConstraint(
            ["supervisor_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_operator_assignment_supervisor_company",
        ),
        ForeignKeyConstraint(
            ["authorisation_id", "company_id", "employee_id"],
            ["employee_operational_authorisations.id",
             "employee_operational_authorisations.company_id",
             "employee_operational_authorisations.employee_id"],
            name="fk_machinery_operator_assignment_authorisation",
        ),
        ForeignKeyConstraint(
            ["supervisor_authorisation_id", "company_id", "supervisor_employee_id"],
            ["employee_operational_authorisations.id",
             "employee_operational_authorisations.company_id",
             "employee_operational_authorisations.employee_id"],
            name="fk_machinery_operator_assignment_supervisor_authorisation",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_operator_assignment_actor_membership",
        ),
        CheckConstraint(
            "assignment_type IN ('independent', 'supervised', 'trainee', 'relief')",
            name="ck_machinery_operator_assignment_type",
        ),
        CheckConstraint(
            "end_at IS NULL OR end_at > start_at",
            name="ck_machinery_operator_assignment_dates",
        ),
        CheckConstraint(
            "(assignment_type IN ('supervised', 'trainee') AND supervisor_employee_id IS NOT NULL "
            "AND supervisor_authorisation_id IS NOT NULL AND supervisor_employee_id <> employee_id) "
            "OR (assignment_type IN ('independent', 'relief') AND supervisor_employee_id IS NULL "
            "AND supervisor_authorisation_id IS NULL)",
            name="ck_machinery_operator_assignment_supervision",
        ),
        Index(
            "uq_machinery_operator_assignment_employee_active",
            "company_id", "employee_id", unique=True,
            postgresql_where=text("end_at IS NULL"),
        ),
        Index(
            "ix_machinery_operator_assignment_asset_dates",
            "company_id", "machinery_asset_id", "start_at", "end_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assignment_type: Mapped[str] = mapped_column(String(20), nullable=False)
    supervisor_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    authorisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    supervisor_authorisation_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryMaintenancePlan(TimestampMixin, Base):
    """Preventive maintenance interval applied to one asset or a machinery type."""

    __tablename__ = "machinery_maintenance_plans"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_plan_id_company"),
        UniqueConstraint("company_id", "plan_code", name="uq_machinery_maintenance_plan_company_code"),
        ForeignKeyConstraint(
            ["machinery_type_id", "company_id"],
            ["machinery_types.id", "machinery_types.company_id"],
            name="fk_machinery_maintenance_plan_type_company",
        ),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_maintenance_plan_asset_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_plan_creator_membership",
        ),
        CheckConstraint("plan_code = upper(plan_code)", name="ck_machinery_maintenance_plan_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_machinery_maintenance_plan_name_nonempty"),
        CheckConstraint(
            "(machinery_type_id IS NOT NULL AND machinery_asset_id IS NULL) OR "
            "(machinery_type_id IS NULL AND machinery_asset_id IS NOT NULL)",
            name="ck_machinery_maintenance_plan_scope",
        ),
        CheckConstraint(
            "maintenance_type IN ('preventive', 'lubrication', 'inspection', 'overhaul', 'service', 'other')",
            name="ck_machinery_maintenance_plan_type",
        ),
        CheckConstraint(
            "interval_type IN ('calendar_days', 'operating_hours', 'distance_km')",
            name="ck_machinery_maintenance_plan_interval_type",
        ),
        CheckConstraint("interval_value > 0", name="ck_machinery_maintenance_plan_interval_positive"),
        CheckConstraint(
            "warning_threshold IS NULL OR warning_threshold >= 0",
            name="ck_machinery_maintenance_plan_warning_threshold",
        ),
        CheckConstraint(
            "effective_end_date IS NULL OR effective_end_date >= effective_start_date",
            name="ck_machinery_maintenance_plan_effective_dates",
        ),
        Index(
            "ix_machinery_maintenance_plan_company_active",
            "company_id", "is_active", "plan_code",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    plan_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    machinery_type_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    machinery_asset_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    maintenance_type: Mapped[str] = mapped_column(String(30), nullable=False)
    interval_type: Mapped[str] = mapped_column(String(30), nullable=False)
    interval_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    warning_threshold: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    effective_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    effective_end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryMaintenanceEvent(TimestampMixin, Base):
    """Scheduled or completed maintenance occurrence for one machinery asset."""

    __tablename__ = "machinery_maintenance_events"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_event_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_maintenance_event_id_company_asset"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_maintenance_event_asset_company",
        ),
        ForeignKeyConstraint(
            ["maintenance_plan_id", "company_id"],
            ["machinery_maintenance_plans.id", "machinery_maintenance_plans.company_id"],
            name="fk_machinery_maintenance_event_plan_company",
        ),
        ForeignKeyConstraint(
            ["performed_by_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_maintenance_event_performer_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_event_creator_membership",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'due', 'overdue', 'in_progress', 'completed', 'deferred', 'cancelled')",
            name="ck_machinery_maintenance_event_status",
        ),
        CheckConstraint(
            "due_at IS NOT NULL OR due_meter_value IS NOT NULL",
            name="ck_machinery_maintenance_event_due_trigger",
        ),
        CheckConstraint(
            "due_meter_value IS NULL OR due_meter_value >= 0",
            name="ck_machinery_maintenance_event_due_meter_nonnegative",
        ),
        CheckConstraint(
            "(due_meter_type IS NULL OR due_meter_type IN ('hour_meter', 'odometer')) AND "
            "(due_meter_value IS NULL OR due_meter_type IN ('hour_meter', 'odometer'))",
            name="ck_machinery_maintenance_event_due_meter_type",
        ),
        CheckConstraint(
            "next_due_meter_value IS NULL OR due_meter_type IS NOT NULL",
            name="ck_machinery_maintenance_event_next_meter_type",
        ),
        CheckConstraint(
            "performed_meter_value IS NULL OR performed_meter_value >= 0",
            name="ck_machinery_maintenance_event_performed_meter_nonnegative",
        ),
        CheckConstraint(
            "next_due_meter_value IS NULL OR next_due_meter_value >= 0",
            name="ck_machinery_maintenance_event_next_meter_nonnegative",
        ),
        CheckConstraint(
            "status <> 'in_progress' OR started_at IS NOT NULL",
            name="ck_machinery_maintenance_event_started_evidence",
        ),
        CheckConstraint(
            "status <> 'completed' OR (performed_at IS NOT NULL AND performed_by_employee_id IS NOT NULL)",
            name="ck_machinery_maintenance_event_completed_evidence",
        ),
        CheckConstraint(
            "status <> 'deferred' OR (deferred_until IS NOT NULL AND defer_reason IS NOT NULL AND length(trim(defer_reason)) > 0)",
            name="ck_machinery_maintenance_event_deferred_reason",
        ),
        CheckConstraint(
            "performed_meter_value IS NULL OR due_meter_type IS NOT NULL",
            name="ck_machinery_maintenance_event_performed_meter_type",
        ),
        CheckConstraint(
            "performed_at IS NULL OR started_at IS NULL OR performed_at >= started_at",
            name="ck_machinery_maintenance_event_performed_after_start",
        ),
        Index(
            "ix_machinery_maintenance_event_asset_status_due",
            "company_id", "machinery_asset_id", "status", "due_at",
        ),
        Index(
            "ix_machinery_maintenance_event_plan_due",
            "company_id", "maintenance_plan_id", "due_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    maintenance_plan_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="scheduled")
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    due_meter_type: Mapped[str | None] = mapped_column(String(20))
    due_meter_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    performed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    performed_meter_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    performed_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    next_due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    next_due_meter_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    deferred_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    defer_reason: Mapped[str | None] = mapped_column(Text)
    maintenance_reference: Mapped[str | None] = mapped_column(String(120))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)



class MachineryMaintenanceLabourEntry(Base):
    """Append-only employee time and work description for a maintenance occurrence."""

    __tablename__ = "machinery_maintenance_labour_entries"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_labour_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_labour_event_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_maintenance_labour_employee_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_labour_actor_membership",
        ),
        CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_maintenance_labour_minutes",
        ),
        CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_maintenance_labour_description",
        ),
        Index(
            "ix_machinery_maintenance_labour_time",
            "company_id", "maintenance_event_id", "worked_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    worked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    work_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )



class MachineryMaintenancePartIssue(Base):
    """Maintenance parts attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_maintenance_part_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_part_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_maintenance_part_issue_stock_line"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id", "machinery_asset_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id", "machinery_maintenance_events.machinery_asset_id"],
            name="fk_machinery_maintenance_part_issue_event_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_maintenance_part_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_maintenance_part_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_maintenance_part_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_maintenance_part_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_maintenance_part_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_part_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_maintenance_part_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_part_issue_creator_membership",
        ),
        CheckConstraint("quantity > 0", name="ck_machinery_maintenance_part_issue_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_maintenance_part_issue_unit_nonempty"),
        Index(
            "ix_machinery_maintenance_part_issue_event_time",
            "company_id", "maintenance_event_id", "issued_at",
        ),
        Index(
            "ix_machinery_maintenance_part_issue_asset_time",
            "company_id", "machinery_asset_id", "issued_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMeterReading(Base):
    """Append-only hour-meter, odometer or other machine meter observation."""

    __tablename__ = "machinery_meter_readings"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_meter_reading_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_meter_reading_asset_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_meter_reading_recorder_membership",
        ),
        CheckConstraint(
            "meter_type IN ('hour_meter', 'odometer', 'other')",
            name="ck_machinery_meter_reading_type",
        ),
        CheckConstraint("reading_value >= 0", name="ck_machinery_meter_reading_nonnegative"),
        CheckConstraint(
            "source IN ('manual', 'telematics', 'service_report', 'import')",
            name="ck_machinery_meter_reading_source",
        ),
        CheckConstraint(
            "(meter_type = 'hour_meter' AND unit = 'hours') OR "
            "(meter_type = 'odometer' AND unit = 'km') OR "
            "(meter_type = 'other' AND length(trim(unit)) > 0)",
            name="ck_machinery_meter_reading_unit",
        ),
        Index(
            "ix_machinery_meter_reading_asset_time",
            "company_id", "machinery_asset_id", "meter_type", "reading_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    meter_type: Mapped[str] = mapped_column(String(20), nullable=False)
    reading_value: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    reading_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False, server_default="manual")
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryMeterReadingCorrection(Base):
    """Append-only correction or voiding decision for an immutable meter reading."""

    __tablename__ = "machinery_meter_reading_corrections"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_meter_correction_id_company"),
        UniqueConstraint("original_reading_id", name="uq_machinery_meter_correction_original"),
        ForeignKeyConstraint(
            ["original_reading_id", "company_id"],
            ["machinery_meter_readings.id", "machinery_meter_readings.company_id"],
            name="fk_machinery_meter_correction_reading_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_meter_correction_recorder_membership",
        ),
        CheckConstraint(
            "action IN ('corrected', 'voided')",
            name="ck_machinery_meter_correction_action",
        ),
        CheckConstraint(
            "(action = 'corrected' AND corrected_value IS NOT NULL AND corrected_value >= 0) OR "
            "(action = 'voided' AND corrected_value IS NULL)",
            name="ck_machinery_meter_correction_value",
        ),
        CheckConstraint("length(trim(reason)) > 0", name="ck_machinery_meter_correction_reason"),
        Index("ix_machinery_meter_correction_company_reading", "company_id", "original_reading_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    original_reading_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    corrected_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class MachineryInspectionChecklistTemplate(TimestampMixin, Base):
    """Immutable company-owned version of a machinery inspection checklist."""

    __tablename__ = "machinery_inspection_checklist_templates"
    __table_args__ = (
        UniqueConstraint("id", "company_id", "version", name="uq_machinery_inspection_template_id_company_version"),
        UniqueConstraint("company_id", "template_code", "version", name="uq_machinery_inspection_template_code_version"),
        ForeignKeyConstraint(["machinery_category_id", "company_id"], ["machinery_categories.id", "machinery_categories.company_id"], name="fk_machinery_inspection_template_category_company"),
        ForeignKeyConstraint(["machinery_type_id", "company_id"], ["machinery_types.id", "machinery_types.company_id"], name="fk_machinery_inspection_template_type_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_inspection_template_creator_membership"),
        CheckConstraint("(machinery_category_id IS NOT NULL) <> (machinery_type_id IS NOT NULL)", name="ck_machinery_inspection_template_single_scope"),
        CheckConstraint("jsonb_typeof(items) = 'array' AND jsonb_array_length(items) BETWEEN 1 AND 100", name="ck_machinery_inspection_template_items"),
        CheckConstraint("version >= 1", name="ck_machinery_inspection_template_version"),
        CheckConstraint("template_code = upper(template_code)", name="ck_machinery_inspection_template_code_upper"),
        CheckConstraint("length(trim(name)) > 0", name="ck_machinery_inspection_template_name_nonempty"),
        CheckConstraint("inspection_type IN ('pre_start', 'transfer', 'post_breakdown', 'post_repair', 'periodic', 'condition', 'other')", name="ck_machinery_inspection_template_type"),
        Index("ix_machinery_inspection_template_scope", "company_id", "machinery_category_id", "machinery_type_id", "inspection_type", "is_active"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    template_code: Mapped[str] = mapped_column(String(60), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    inspection_type: Mapped[str] = mapped_column(String(30), nullable=False)
    machinery_category_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    machinery_type_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    items: Mapped[list] = mapped_column(JSONB, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryInspection(TimestampMixin, Base):
    """A dated condition/operational inspection of one machinery asset."""

    __tablename__ = "machinery_inspections"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_inspection_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_inspection_asset_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_inspection_asset_company"),
        ForeignKeyConstraint(["inspector_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_inspection_inspector_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_machinery_inspection_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_machinery_inspection_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_inspection_creator_membership"),
        ForeignKeyConstraint(["checklist_template_id", "company_id", "checklist_template_version"], ["machinery_inspection_checklist_templates.id", "machinery_inspection_checklist_templates.company_id", "machinery_inspection_checklist_templates.version"], name="fk_machinery_inspection_checklist_template_version"),
        CheckConstraint("(checklist_template_id IS NULL) = (checklist_template_version IS NULL)", name="ck_machinery_inspection_template_reference_pair"),
        CheckConstraint("inspection_type IN ('pre_start', 'transfer', 'post_breakdown', 'post_repair', 'periodic', 'condition', 'other')", name="ck_machinery_inspection_type"),
        CheckConstraint("machine_condition IN ('good', 'minor_defects', 'major_defects', 'unsafe', 'unknown')", name="ck_machinery_inspection_condition"),
        CheckConstraint("outcome IN ('ready', 'ready_with_restrictions', 'defect_found', 'further_attention', 'not_ready')", name="ck_machinery_inspection_outcome"),
        CheckConstraint("outcome <> 'ready_with_restrictions' OR (restrictions IS NOT NULL AND length(trim(restrictions)) > 0)", name="ck_machinery_inspection_restrictions"),
        CheckConstraint("checklist_results IS NULL OR jsonb_typeof(checklist_results) = 'array'", name="ck_machinery_inspection_checklist_array"),
        Index("ix_machinery_inspection_asset_time", "company_id", "machinery_asset_id", "inspected_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspector_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspection_type: Mapped[str] = mapped_column(String(30), nullable=False)
    inspected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    machine_condition: Mapped[str] = mapped_column(String(30), nullable=False)
    outcome: Mapped[str] = mapped_column(String(30), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    summary: Mapped[str | None] = mapped_column(Text)
    recommended_action: Mapped[str | None] = mapped_column(Text)
    restrictions: Mapped[str | None] = mapped_column(Text)
    checklist_template_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    checklist_template_version: Mapped[int | None] = mapped_column(Integer)
    checklist_results: Mapped[list | None] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryBreakdown(TimestampMixin, Base):
    """Original operator/field report that a machine has broken down."""

    __tablename__ = "machinery_breakdowns"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_breakdown_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_breakdown_asset_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_breakdown_asset_company"),
        ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_breakdown_reporter_company"),
        ForeignKeyConstraint(["project_id", "company_id"], ["projects.id", "projects.company_id"], name="fk_machinery_breakdown_project_company"),
        ForeignKeyConstraint(["project_location_id", "company_id"], ["project_locations.id", "project_locations.company_id"], name="fk_machinery_breakdown_location_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_breakdown_creator_membership"),
        CheckConstraint("status IN ('reported', 'assessed', 'repair_created', 'monitoring', 'resolved', 'cancelled')", name="ck_machinery_breakdown_status"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_breakdown_description_nonempty"),
        CheckConstraint("status <> 'resolved' OR (resolved_at IS NOT NULL AND resolution_notes IS NOT NULL AND length(trim(resolution_notes)) > 0)", name="ck_machinery_breakdown_resolution_evidence"),
        Index("ix_machinery_breakdown_asset_status_time", "company_id", "machinery_asset_id", "status", "reported_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_location_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    location_description: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    symptoms: Mapped[str | None] = mapped_column(Text)
    machine_stopped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    safety_concern: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    operational_impact: Mapped[str | None] = mapped_column(Text)
    initial_response: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="reported")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryDefect(TimestampMixin, Base):
    """Persistent defect observation, retained after repair or acceptance."""

    __tablename__ = "machinery_defects"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_defect_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_defect_asset_company"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_defect_asset_company"),
        ForeignKeyConstraint(["inspection_id", "company_id", "machinery_asset_id"], ["machinery_inspections.id", "machinery_inspections.company_id", "machinery_inspections.machinery_asset_id"], name="fk_machinery_defect_inspection_asset_company"),
        ForeignKeyConstraint(["breakdown_id", "company_id", "machinery_asset_id"], ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"], name="fk_machinery_defect_breakdown_asset_company"),
        ForeignKeyConstraint(["reported_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_defect_reporter_company"),
        ForeignKeyConstraint(["assigned_to_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_defect_assignee_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_defect_creator_membership"),
        CheckConstraint("severity IN ('low', 'medium', 'high', 'critical')", name="ck_machinery_defect_severity"),
        CheckConstraint("category IN ('mechanical', 'electrical', 'hydraulic', 'structural', 'tyre_track', 'safety', 'other')", name="ck_machinery_defect_category"),
        CheckConstraint("status IN ('open', 'assessed', 'repair_planned', 'in_repair', 'resolved', 'accepted_risk', 'closed')", name="ck_machinery_defect_status"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_defect_description_nonempty"),
        CheckConstraint("(safety_related = false OR severity <> 'critical' OR operation_restricted = true)", name="ck_machinery_critical_safety_defect_restricted"),
        CheckConstraint("status NOT IN ('resolved', 'closed') OR resolved_at IS NOT NULL", name="ck_machinery_defect_resolution_timestamp"),
        CheckConstraint("checklist_item_code IS NULL OR inspection_id IS NOT NULL", name="ck_machinery_defect_checklist_item_requires_inspection"),
        CheckConstraint("checklist_item_code IS NULL OR (length(checklist_item_code) BETWEEN 1 AND 60 AND checklist_item_code ~ '^[A-Za-z0-9][A-Za-z0-9_.-]*, "company_id", "machinery_asset_id", "status", "severity"),
        Index("ix_machinery_defect_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspection_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    checklist_item_code: Mapped[str | None] = mapped_column(String(60))
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False, server_default="other")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    safety_related: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    operation_restricted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_action: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepair(TimestampMixin, Base):
    """A repair work package, distinct from the original breakdown report."""

    __tablename__ = "machinery_repairs"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_repair_asset_company"),
        UniqueConstraint("company_id", "repair_code", name="uq_machinery_repair_company_code"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_repair_asset_company"),
        ForeignKeyConstraint(["breakdown_id", "company_id", "machinery_asset_id"], ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"], name="fk_machinery_repair_breakdown_asset_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_creator_membership"),
        ForeignKeyConstraint(["returned_to_service_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_return_employee_company"),
        CheckConstraint("repair_code = upper(repair_code)", name="ck_machinery_repair_code_upper"),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'critical')", name="ck_machinery_repair_priority"),
        CheckConstraint("status IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_status"),
        CheckConstraint("length(trim(repair_code)) > 0", name="ck_machinery_repair_code_nonempty"),
        CheckConstraint("time_spent_minutes IS NULL OR time_spent_minutes >= 0", name="ck_machinery_repair_time_nonnegative"),
        CheckConstraint("status NOT IN ('in_progress', 'testing', 'completed', 'returned_to_service') OR started_at IS NOT NULL", name="ck_machinery_repair_started_timestamp"),
        CheckConstraint("status NOT IN ('completed', 'returned_to_service') OR completed_at IS NOT NULL", name="ck_machinery_repair_completed_timestamp"),
        CheckConstraint("status <> 'returned_to_service' OR (returned_to_service_at IS NOT NULL AND returned_to_service_by_employee_id IS NOT NULL AND readiness_outcome IN ('ready', 'ready_with_restrictions'))", name="ck_machinery_repair_return_to_service_evidence"),
        CheckConstraint("readiness_outcome IS NULL OR readiness_outcome IN ('ready', 'ready_with_restrictions', 'further_work', 'testing_required', 'not_ready')", name="ck_machinery_repair_readiness_outcome"),
        CheckConstraint("readiness_outcome <> 'ready_with_restrictions' OR (restrictions IS NOT NULL AND length(trim(restrictions)) > 0)", name="ck_machinery_repair_readiness_restrictions"),
        CheckConstraint("completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at", name="ck_machinery_repair_completion_after_start"),
        Index("ix_machinery_repair_asset_status", "company_id", "machinery_asset_id", "status", "priority"),
        Index("ix_machinery_repair_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    repair_code: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, server_default="reported")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="normal")
    diagnosis: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str | None] = mapped_column(Text)
    external_assistance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    external_provider_name: Mapped[str | None] = mapped_column(String(180))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_spent_minutes: Mapped[int | None] = mapped_column(Integer)
    readiness_outcome: Mapped[str | None] = mapped_column(String(40))
    restrictions: Mapped[str | None] = mapped_column(Text)
    test_results: Mapped[str | None] = mapped_column(Text)
    returned_to_service_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    returned_to_service_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairDefect(TimestampMixin, Base):
    """Many-to-many link: one repair may address several defects and vice versa."""

    __tablename__ = "machinery_repair_defects"
    __table_args__ = (
        UniqueConstraint("company_id", "repair_id", "defect_id", name="uq_machinery_repair_defect_pair"),
        ForeignKeyConstraint(["repair_id", "company_id", "machinery_asset_id"], ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"], name="fk_machinery_repair_defect_repair_asset_company"),
        ForeignKeyConstraint(["defect_id", "company_id", "machinery_asset_id"], ["machinery_defects.id", "machinery_defects.company_id", "machinery_defects.machinery_asset_id"], name="fk_machinery_repair_defect_defect_asset_company"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    defect_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairAssignment(TimestampMixin, Base):
    """Date-ranged mechanic assignment; no workshop-supervisor role is assumed."""

    __tablename__ = "machinery_repair_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_assignment_id_company"),
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_assignment_repair_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_assignment_employee_company"),
        ForeignKeyConstraint(["assigned_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_assignment_actor_membership"),
        CheckConstraint("unassigned_at IS NULL OR unassigned_at >= assigned_at", name="ck_machinery_repair_assignment_dates"),
        Index("uq_machinery_repair_assignment_active", "company_id", "repair_id", "employee_id", unique=True, postgresql_where=text("unassigned_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)


class MachineryRepairLabourEntry(Base):
    """Append-only, attributable mechanic time recorded against a repair work order."""

    __tablename__ = "machinery_repair_labour_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_repair_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_employee_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_actor_membership",
        ),
        CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_repair_labour_minutes",
        ),
        CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_repair_labour_description",
        ),
        Index(
            "ix_machinery_repair_labour_time",
            "company_id", "repair_id", "worked_at",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    worked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    work_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MachineryRepairProgressEvent(Base):
    """Append-only repair progress, diagnosis, testing and readiness evidence."""

    __tablename__ = "machinery_repair_progress_events"
    __table_args__ = (
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_progress_repair_company"),
        ForeignKeyConstraint(["recorded_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_progress_employee_company"),
        CheckConstraint("event_type IN ('status_change', 'diagnosis', 'work_note', 'parts_request', 'external_assistance', 'test_result', 'readiness_decision', 'other')", name="ck_machinery_repair_progress_type"),
        CheckConstraint("status_after IS NULL OR status_after IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_progress_status"),
        Index("ix_machinery_repair_progress_time", "company_id", "repair_id", "recorded_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status_after: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryRepairPartIssue(Base):
    """Repair parts attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_repair_part_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_part_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_repair_part_issue_stock_line"),
        ForeignKeyConstraint(
            ["repair_id", "company_id", "machinery_asset_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"],
            name="fk_machinery_repair_part_issue_repair_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_repair_part_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_repair_part_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_repair_part_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_repair_part_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_part_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_repair_part_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_creator_membership",
        ),
        CheckConstraint("quantity > 0", name="ck_machinery_repair_part_issue_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_repair_part_issue_unit_nonempty"),
        Index(
            "ix_machinery_repair_part_issue_repair_time",
            "company_id", "repair_id", "issued_at",
        ),
        Index(
            "ix_machinery_repair_part_issue_asset_time",
            "company_id", "machinery_asset_id", "issued_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryFuelIssue(Base):
    """Machinery fuel attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_fuel_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_fuel_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_fuel_issue_stock_line"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_fuel_issue_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_fuel_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_fuel_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_fuel_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_fuel_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["operator_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_fuel_issue_operator_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_fuel_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["camp_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_machinery_fuel_issue_camp_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_creator_membership",
        ),
        CheckConstraint("quantity_litres > 0", name="ck_machinery_fuel_issue_quantity_positive"),
        CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_fuel_issue_meter_nonnegative"),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer'))",
            name="ck_machinery_fuel_issue_meter_pair",
        ),
        CheckConstraint(
            "measurement_method IN ('metered', 'manual')",
            name="ck_machinery_fuel_issue_measurement_method",
        ),
        Index("ix_machinery_fuel_issue_asset_time", "company_id", "machinery_asset_id", "issued_at"),
        Index("ix_machinery_fuel_issue_operator_time", "company_id", "operator_employee_id", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    camp_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    operator_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    measurement_method: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryExternalServiceRecord(Base):
    """Append-only evidence of servicing performed by an external provider."""

    __tablename__ = "machinery_external_service_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_external_service_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_external_service_asset_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_external_service_creator_membership",
        ),
        CheckConstraint(
            "service_type IN ('scheduled_service', 'repair', 'inspection', 'warranty', 'recall', 'other')",
            name="ck_machinery_external_service_type",
        ),
        CheckConstraint(
            "provider_type IN ('dealer', 'workshop', 'manufacturer', 'mobile_mechanic', 'other')",
            name="ck_machinery_external_service_provider_type",
        ),
        CheckConstraint("length(trim(provider_name)) > 0", name="ck_machinery_external_service_provider_name"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_machinery_external_service_work"),
        CheckConstraint("service_cost IS NULL OR service_cost >= 0", name="ck_machinery_external_service_cost_nonnegative"),
        CheckConstraint(
            "service_completed_at IS NULL OR service_completed_at >= service_date",
            name="ck_machinery_external_service_completion_order",
        ),
        CheckConstraint(
            "meter_reading_value IS NULL OR meter_reading_value >= 0",
            name="ck_machinery_external_service_meter_nonnegative",
        ),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL AND meter_unit IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer') AND "
            "((meter_type = 'hour_meter' AND meter_unit = 'hours') OR "
            "(meter_type = 'odometer' AND meter_unit = 'km')))",
            name="ck_machinery_external_service_meter_pair",
        ),
        CheckConstraint(
            "currency_code IS NULL OR currency_code ~ '^[A-Z]{3}$'",
            name="ck_machinery_external_service_currency",
        ),
        Index(
            "ix_machinery_external_service_asset_date",
            "company_id", "machinery_asset_id", "service_date", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    service_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    provider_contact_name: Mapped[str | None] = mapped_column(String(160))
    provider_phone: Mapped[str | None] = mapped_column(String(50))
    provider_email: Mapped[str | None] = mapped_column(String(254))
    service_reference: Mapped[str | None] = mapped_column(String(120))
    invoice_reference: Mapped[str | None] = mapped_column(String(120))
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    service_completed_at: Mapped[date | None] = mapped_column(Date)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    meter_unit: Mapped[str | None] = mapped_column(String(20))
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[str | None] = mapped_column(Text)
    recommendations: Mapped[str | None] = mapped_column(Text)
    follow_up_due_date: Mapped[date | None] = mapped_column(Date)
    service_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str | None] = mapped_column(String(3))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceFinding(Base):
    """Append-only observation or follow-up note attached to completed maintenance."""

    __tablename__ = "machinery_maintenance_findings"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_finding_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_finding_event_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_finding_recorder_membership",
        ),
        CheckConstraint("finding_type IN ('observation', 'recommendation', 'follow_up')", name="ck_machinery_maintenance_finding_type"),
        CheckConstraint("length(trim(title)) > 0", name="ck_machinery_maintenance_finding_title"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_maintenance_finding_description"),
        Index("ix_machinery_maintenance_finding_event_time", "company_id", "maintenance_event_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_type: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceVerification(Base):
    """Append-only supervisor decision on a completed maintenance occurrence."""

    __tablename__ = "machinery_maintenance_verifications"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_verification_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_verification_event_company",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_verification_user_membership",
        ),
        CheckConstraint(
            "verification_result IN ('accepted', 'rework_required')",
            name="ck_machinery_maintenance_verification_result",
        ),
        CheckConstraint(
            "verification_result <> 'rework_required' OR length(trim(note)) > 0",
            name="ck_machinery_maintenance_verification_rework_note",
        ),
        Index(
            "ix_machinery_maintenance_verification_event_time",
            "company_id", "maintenance_event_id", "verified_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verification_result: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    verified_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
)", name="ck_machinery_defect_checklist_item_code"),
        Index("ix_machinery_defect_asset_status", "company_id", "machinery_asset_id", "status", "severity"),
        Index("ix_machinery_defect_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspection_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False, server_default="other")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    safety_related: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    operation_restricted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_action: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepair(TimestampMixin, Base):
    """A repair work package, distinct from the original breakdown report."""

    __tablename__ = "machinery_repairs"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_repair_asset_company"),
        UniqueConstraint("company_id", "repair_code", name="uq_machinery_repair_company_code"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_repair_asset_company"),
        ForeignKeyConstraint(["breakdown_id", "company_id", "machinery_asset_id"], ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"], name="fk_machinery_repair_breakdown_asset_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_creator_membership"),
        ForeignKeyConstraint(["returned_to_service_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_return_employee_company"),
        CheckConstraint("repair_code = upper(repair_code)", name="ck_machinery_repair_code_upper"),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'critical')", name="ck_machinery_repair_priority"),
        CheckConstraint("status IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_status"),
        CheckConstraint("length(trim(repair_code)) > 0", name="ck_machinery_repair_code_nonempty"),
        CheckConstraint("time_spent_minutes IS NULL OR time_spent_minutes >= 0", name="ck_machinery_repair_time_nonnegative"),
        CheckConstraint("status NOT IN ('in_progress', 'testing', 'completed', 'returned_to_service') OR started_at IS NOT NULL", name="ck_machinery_repair_started_timestamp"),
        CheckConstraint("status NOT IN ('completed', 'returned_to_service') OR completed_at IS NOT NULL", name="ck_machinery_repair_completed_timestamp"),
        CheckConstraint("status <> 'returned_to_service' OR (returned_to_service_at IS NOT NULL AND returned_to_service_by_employee_id IS NOT NULL AND readiness_outcome IN ('ready', 'ready_with_restrictions'))", name="ck_machinery_repair_return_to_service_evidence"),
        CheckConstraint("readiness_outcome IS NULL OR readiness_outcome IN ('ready', 'ready_with_restrictions', 'further_work', 'testing_required', 'not_ready')", name="ck_machinery_repair_readiness_outcome"),
        CheckConstraint("readiness_outcome <> 'ready_with_restrictions' OR (restrictions IS NOT NULL AND length(trim(restrictions)) > 0)", name="ck_machinery_repair_readiness_restrictions"),
        CheckConstraint("completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at", name="ck_machinery_repair_completion_after_start"),
        Index("ix_machinery_repair_asset_status", "company_id", "machinery_asset_id", "status", "priority"),
        Index("ix_machinery_repair_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    repair_code: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, server_default="reported")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="normal")
    diagnosis: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str | None] = mapped_column(Text)
    external_assistance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    external_provider_name: Mapped[str | None] = mapped_column(String(180))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_spent_minutes: Mapped[int | None] = mapped_column(Integer)
    readiness_outcome: Mapped[str | None] = mapped_column(String(40))
    restrictions: Mapped[str | None] = mapped_column(Text)
    test_results: Mapped[str | None] = mapped_column(Text)
    returned_to_service_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    returned_to_service_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairDefect(TimestampMixin, Base):
    """Many-to-many link: one repair may address several defects and vice versa."""

    __tablename__ = "machinery_repair_defects"
    __table_args__ = (
        UniqueConstraint("company_id", "repair_id", "defect_id", name="uq_machinery_repair_defect_pair"),
        ForeignKeyConstraint(["repair_id", "company_id", "machinery_asset_id"], ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"], name="fk_machinery_repair_defect_repair_asset_company"),
        ForeignKeyConstraint(["defect_id", "company_id", "machinery_asset_id"], ["machinery_defects.id", "machinery_defects.company_id", "machinery_defects.machinery_asset_id"], name="fk_machinery_repair_defect_defect_asset_company"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    defect_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairAssignment(TimestampMixin, Base):
    """Date-ranged mechanic assignment; no workshop-supervisor role is assumed."""

    __tablename__ = "machinery_repair_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_assignment_id_company"),
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_assignment_repair_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_assignment_employee_company"),
        ForeignKeyConstraint(["assigned_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_assignment_actor_membership"),
        CheckConstraint("unassigned_at IS NULL OR unassigned_at >= assigned_at", name="ck_machinery_repair_assignment_dates"),
        Index("uq_machinery_repair_assignment_active", "company_id", "repair_id", "employee_id", unique=True, postgresql_where=text("unassigned_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)


class MachineryRepairLabourEntry(Base):
    """Append-only, attributable mechanic time recorded against a repair work order."""

    __tablename__ = "machinery_repair_labour_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_repair_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_employee_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_actor_membership",
        ),
        CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_repair_labour_minutes",
        ),
        CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_repair_labour_description",
        ),
        Index(
            "ix_machinery_repair_labour_time",
            "company_id", "repair_id", "worked_at",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    worked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    work_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MachineryRepairProgressEvent(Base):
    """Append-only repair progress, diagnosis, testing and readiness evidence."""

    __tablename__ = "machinery_repair_progress_events"
    __table_args__ = (
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_progress_repair_company"),
        ForeignKeyConstraint(["recorded_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_progress_employee_company"),
        CheckConstraint("event_type IN ('status_change', 'diagnosis', 'work_note', 'parts_request', 'external_assistance', 'test_result', 'readiness_decision', 'other')", name="ck_machinery_repair_progress_type"),
        CheckConstraint("status_after IS NULL OR status_after IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_progress_status"),
        Index("ix_machinery_repair_progress_time", "company_id", "repair_id", "recorded_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status_after: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryRepairPartIssue(Base):
    """Repair parts attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_repair_part_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_part_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_repair_part_issue_stock_line"),
        ForeignKeyConstraint(
            ["repair_id", "company_id", "machinery_asset_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"],
            name="fk_machinery_repair_part_issue_repair_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_repair_part_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_repair_part_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_repair_part_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_repair_part_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_part_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_repair_part_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_creator_membership",
        ),
        CheckConstraint("quantity > 0", name="ck_machinery_repair_part_issue_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_repair_part_issue_unit_nonempty"),
        Index(
            "ix_machinery_repair_part_issue_repair_time",
            "company_id", "repair_id", "issued_at",
        ),
        Index(
            "ix_machinery_repair_part_issue_asset_time",
            "company_id", "machinery_asset_id", "issued_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryFuelIssue(Base):
    """Machinery fuel attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_fuel_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_fuel_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_fuel_issue_stock_line"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_fuel_issue_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_fuel_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_fuel_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_fuel_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_fuel_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["operator_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_fuel_issue_operator_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_fuel_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["camp_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_machinery_fuel_issue_camp_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_creator_membership",
        ),
        CheckConstraint("quantity_litres > 0", name="ck_machinery_fuel_issue_quantity_positive"),
        CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_fuel_issue_meter_nonnegative"),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer'))",
            name="ck_machinery_fuel_issue_meter_pair",
        ),
        CheckConstraint(
            "measurement_method IN ('metered', 'manual')",
            name="ck_machinery_fuel_issue_measurement_method",
        ),
        Index("ix_machinery_fuel_issue_asset_time", "company_id", "machinery_asset_id", "issued_at"),
        Index("ix_machinery_fuel_issue_operator_time", "company_id", "operator_employee_id", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    camp_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    operator_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    measurement_method: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryExternalServiceRecord(Base):
    """Append-only evidence of servicing performed by an external provider."""

    __tablename__ = "machinery_external_service_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_external_service_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_external_service_asset_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_external_service_creator_membership",
        ),
        CheckConstraint(
            "service_type IN ('scheduled_service', 'repair', 'inspection', 'warranty', 'recall', 'other')",
            name="ck_machinery_external_service_type",
        ),
        CheckConstraint(
            "provider_type IN ('dealer', 'workshop', 'manufacturer', 'mobile_mechanic', 'other')",
            name="ck_machinery_external_service_provider_type",
        ),
        CheckConstraint("length(trim(provider_name)) > 0", name="ck_machinery_external_service_provider_name"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_machinery_external_service_work"),
        CheckConstraint("service_cost IS NULL OR service_cost >= 0", name="ck_machinery_external_service_cost_nonnegative"),
        CheckConstraint(
            "service_completed_at IS NULL OR service_completed_at >= service_date",
            name="ck_machinery_external_service_completion_order",
        ),
        CheckConstraint(
            "meter_reading_value IS NULL OR meter_reading_value >= 0",
            name="ck_machinery_external_service_meter_nonnegative",
        ),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL AND meter_unit IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer') AND "
            "((meter_type = 'hour_meter' AND meter_unit = 'hours') OR "
            "(meter_type = 'odometer' AND meter_unit = 'km')))",
            name="ck_machinery_external_service_meter_pair",
        ),
        CheckConstraint(
            "currency_code IS NULL OR currency_code ~ '^[A-Z]{3}$'",
            name="ck_machinery_external_service_currency",
        ),
        Index(
            "ix_machinery_external_service_asset_date",
            "company_id", "machinery_asset_id", "service_date", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    service_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    provider_contact_name: Mapped[str | None] = mapped_column(String(160))
    provider_phone: Mapped[str | None] = mapped_column(String(50))
    provider_email: Mapped[str | None] = mapped_column(String(254))
    service_reference: Mapped[str | None] = mapped_column(String(120))
    invoice_reference: Mapped[str | None] = mapped_column(String(120))
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    service_completed_at: Mapped[date | None] = mapped_column(Date)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    meter_unit: Mapped[str | None] = mapped_column(String(20))
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[str | None] = mapped_column(Text)
    recommendations: Mapped[str | None] = mapped_column(Text)
    follow_up_due_date: Mapped[date | None] = mapped_column(Date)
    service_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str | None] = mapped_column(String(3))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceFinding(Base):
    """Append-only observation or follow-up note attached to completed maintenance."""

    __tablename__ = "machinery_maintenance_findings"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_finding_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_finding_event_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_finding_recorder_membership",
        ),
        CheckConstraint("finding_type IN ('observation', 'recommendation', 'follow_up')", name="ck_machinery_maintenance_finding_type"),
        CheckConstraint("length(trim(title)) > 0", name="ck_machinery_maintenance_finding_title"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_maintenance_finding_description"),
        Index("ix_machinery_maintenance_finding_event_time", "company_id", "maintenance_event_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_type: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceVerification(Base):
    """Append-only supervisor decision on a completed maintenance occurrence."""

    __tablename__ = "machinery_maintenance_verifications"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_verification_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_verification_event_company",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_verification_user_membership",
        ),
        CheckConstraint(
            "verification_result IN ('accepted', 'rework_required')",
            name="ck_machinery_maintenance_verification_result",
        ),
        CheckConstraint(
            "verification_result <> 'rework_required' OR length(trim(note)) > 0",
            name="ck_machinery_maintenance_verification_rework_note",
        ),
        Index(
            "ix_machinery_maintenance_verification_event_time",
            "company_id", "maintenance_event_id", "verified_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verification_result: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    verified_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
)", name="ck_machinery_defect_checklist_item_code"),
        Index("ix_machinery_defect_asset_status", "company_id", "machinery_asset_id", "status", "severity"),
        Index("ix_machinery_defect_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspection_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    checklist_item_code: Mapped[str | None] = mapped_column(String(60))
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False, server_default="other")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    safety_related: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    operation_restricted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_action: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepair(TimestampMixin, Base):
    """A repair work package, distinct from the original breakdown report."""

    __tablename__ = "machinery_repairs"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_repair_asset_company"),
        UniqueConstraint("company_id", "repair_code", name="uq_machinery_repair_company_code"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_repair_asset_company"),
        ForeignKeyConstraint(["breakdown_id", "company_id", "machinery_asset_id"], ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"], name="fk_machinery_repair_breakdown_asset_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_creator_membership"),
        ForeignKeyConstraint(["returned_to_service_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_return_employee_company"),
        CheckConstraint("repair_code = upper(repair_code)", name="ck_machinery_repair_code_upper"),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'critical')", name="ck_machinery_repair_priority"),
        CheckConstraint("status IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_status"),
        CheckConstraint("length(trim(repair_code)) > 0", name="ck_machinery_repair_code_nonempty"),
        CheckConstraint("time_spent_minutes IS NULL OR time_spent_minutes >= 0", name="ck_machinery_repair_time_nonnegative"),
        CheckConstraint("status NOT IN ('in_progress', 'testing', 'completed', 'returned_to_service') OR started_at IS NOT NULL", name="ck_machinery_repair_started_timestamp"),
        CheckConstraint("status NOT IN ('completed', 'returned_to_service') OR completed_at IS NOT NULL", name="ck_machinery_repair_completed_timestamp"),
        CheckConstraint("status <> 'returned_to_service' OR (returned_to_service_at IS NOT NULL AND returned_to_service_by_employee_id IS NOT NULL AND readiness_outcome IN ('ready', 'ready_with_restrictions'))", name="ck_machinery_repair_return_to_service_evidence"),
        CheckConstraint("readiness_outcome IS NULL OR readiness_outcome IN ('ready', 'ready_with_restrictions', 'further_work', 'testing_required', 'not_ready')", name="ck_machinery_repair_readiness_outcome"),
        CheckConstraint("readiness_outcome <> 'ready_with_restrictions' OR (restrictions IS NOT NULL AND length(trim(restrictions)) > 0)", name="ck_machinery_repair_readiness_restrictions"),
        CheckConstraint("completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at", name="ck_machinery_repair_completion_after_start"),
        Index("ix_machinery_repair_asset_status", "company_id", "machinery_asset_id", "status", "priority"),
        Index("ix_machinery_repair_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    repair_code: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, server_default="reported")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="normal")
    diagnosis: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str | None] = mapped_column(Text)
    external_assistance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    external_provider_name: Mapped[str | None] = mapped_column(String(180))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_spent_minutes: Mapped[int | None] = mapped_column(Integer)
    readiness_outcome: Mapped[str | None] = mapped_column(String(40))
    restrictions: Mapped[str | None] = mapped_column(Text)
    test_results: Mapped[str | None] = mapped_column(Text)
    returned_to_service_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    returned_to_service_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairDefect(TimestampMixin, Base):
    """Many-to-many link: one repair may address several defects and vice versa."""

    __tablename__ = "machinery_repair_defects"
    __table_args__ = (
        UniqueConstraint("company_id", "repair_id", "defect_id", name="uq_machinery_repair_defect_pair"),
        ForeignKeyConstraint(["repair_id", "company_id", "machinery_asset_id"], ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"], name="fk_machinery_repair_defect_repair_asset_company"),
        ForeignKeyConstraint(["defect_id", "company_id", "machinery_asset_id"], ["machinery_defects.id", "machinery_defects.company_id", "machinery_defects.machinery_asset_id"], name="fk_machinery_repair_defect_defect_asset_company"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    defect_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairAssignment(TimestampMixin, Base):
    """Date-ranged mechanic assignment; no workshop-supervisor role is assumed."""

    __tablename__ = "machinery_repair_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_assignment_id_company"),
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_assignment_repair_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_assignment_employee_company"),
        ForeignKeyConstraint(["assigned_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_assignment_actor_membership"),
        CheckConstraint("unassigned_at IS NULL OR unassigned_at >= assigned_at", name="ck_machinery_repair_assignment_dates"),
        Index("uq_machinery_repair_assignment_active", "company_id", "repair_id", "employee_id", unique=True, postgresql_where=text("unassigned_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)


class MachineryRepairLabourEntry(Base):
    """Append-only, attributable mechanic time recorded against a repair work order."""

    __tablename__ = "machinery_repair_labour_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_repair_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_employee_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_actor_membership",
        ),
        CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_repair_labour_minutes",
        ),
        CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_repair_labour_description",
        ),
        Index(
            "ix_machinery_repair_labour_time",
            "company_id", "repair_id", "worked_at",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    worked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    work_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MachineryRepairProgressEvent(Base):
    """Append-only repair progress, diagnosis, testing and readiness evidence."""

    __tablename__ = "machinery_repair_progress_events"
    __table_args__ = (
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_progress_repair_company"),
        ForeignKeyConstraint(["recorded_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_progress_employee_company"),
        CheckConstraint("event_type IN ('status_change', 'diagnosis', 'work_note', 'parts_request', 'external_assistance', 'test_result', 'readiness_decision', 'other')", name="ck_machinery_repair_progress_type"),
        CheckConstraint("status_after IS NULL OR status_after IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_progress_status"),
        Index("ix_machinery_repair_progress_time", "company_id", "repair_id", "recorded_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status_after: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryRepairPartIssue(Base):
    """Repair parts attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_repair_part_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_part_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_repair_part_issue_stock_line"),
        ForeignKeyConstraint(
            ["repair_id", "company_id", "machinery_asset_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"],
            name="fk_machinery_repair_part_issue_repair_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_repair_part_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_repair_part_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_repair_part_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_repair_part_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_part_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_repair_part_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_creator_membership",
        ),
        CheckConstraint("quantity > 0", name="ck_machinery_repair_part_issue_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_repair_part_issue_unit_nonempty"),
        Index(
            "ix_machinery_repair_part_issue_repair_time",
            "company_id", "repair_id", "issued_at",
        ),
        Index(
            "ix_machinery_repair_part_issue_asset_time",
            "company_id", "machinery_asset_id", "issued_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryFuelIssue(Base):
    """Machinery fuel attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_fuel_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_fuel_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_fuel_issue_stock_line"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_fuel_issue_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_fuel_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_fuel_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_fuel_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_fuel_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["operator_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_fuel_issue_operator_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_fuel_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["camp_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_machinery_fuel_issue_camp_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_creator_membership",
        ),
        CheckConstraint("quantity_litres > 0", name="ck_machinery_fuel_issue_quantity_positive"),
        CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_fuel_issue_meter_nonnegative"),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer'))",
            name="ck_machinery_fuel_issue_meter_pair",
        ),
        CheckConstraint(
            "measurement_method IN ('metered', 'manual')",
            name="ck_machinery_fuel_issue_measurement_method",
        ),
        Index("ix_machinery_fuel_issue_asset_time", "company_id", "machinery_asset_id", "issued_at"),
        Index("ix_machinery_fuel_issue_operator_time", "company_id", "operator_employee_id", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    camp_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    operator_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    measurement_method: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryExternalServiceRecord(Base):
    """Append-only evidence of servicing performed by an external provider."""

    __tablename__ = "machinery_external_service_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_external_service_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_external_service_asset_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_external_service_creator_membership",
        ),
        CheckConstraint(
            "service_type IN ('scheduled_service', 'repair', 'inspection', 'warranty', 'recall', 'other')",
            name="ck_machinery_external_service_type",
        ),
        CheckConstraint(
            "provider_type IN ('dealer', 'workshop', 'manufacturer', 'mobile_mechanic', 'other')",
            name="ck_machinery_external_service_provider_type",
        ),
        CheckConstraint("length(trim(provider_name)) > 0", name="ck_machinery_external_service_provider_name"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_machinery_external_service_work"),
        CheckConstraint("service_cost IS NULL OR service_cost >= 0", name="ck_machinery_external_service_cost_nonnegative"),
        CheckConstraint(
            "service_completed_at IS NULL OR service_completed_at >= service_date",
            name="ck_machinery_external_service_completion_order",
        ),
        CheckConstraint(
            "meter_reading_value IS NULL OR meter_reading_value >= 0",
            name="ck_machinery_external_service_meter_nonnegative",
        ),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL AND meter_unit IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer') AND "
            "((meter_type = 'hour_meter' AND meter_unit = 'hours') OR "
            "(meter_type = 'odometer' AND meter_unit = 'km')))",
            name="ck_machinery_external_service_meter_pair",
        ),
        CheckConstraint(
            "currency_code IS NULL OR currency_code ~ '^[A-Z]{3}$'",
            name="ck_machinery_external_service_currency",
        ),
        Index(
            "ix_machinery_external_service_asset_date",
            "company_id", "machinery_asset_id", "service_date", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    service_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    provider_contact_name: Mapped[str | None] = mapped_column(String(160))
    provider_phone: Mapped[str | None] = mapped_column(String(50))
    provider_email: Mapped[str | None] = mapped_column(String(254))
    service_reference: Mapped[str | None] = mapped_column(String(120))
    invoice_reference: Mapped[str | None] = mapped_column(String(120))
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    service_completed_at: Mapped[date | None] = mapped_column(Date)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    meter_unit: Mapped[str | None] = mapped_column(String(20))
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[str | None] = mapped_column(Text)
    recommendations: Mapped[str | None] = mapped_column(Text)
    follow_up_due_date: Mapped[date | None] = mapped_column(Date)
    service_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str | None] = mapped_column(String(3))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceFinding(Base):
    """Append-only observation or follow-up note attached to completed maintenance."""

    __tablename__ = "machinery_maintenance_findings"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_finding_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_finding_event_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_finding_recorder_membership",
        ),
        CheckConstraint("finding_type IN ('observation', 'recommendation', 'follow_up')", name="ck_machinery_maintenance_finding_type"),
        CheckConstraint("length(trim(title)) > 0", name="ck_machinery_maintenance_finding_title"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_maintenance_finding_description"),
        Index("ix_machinery_maintenance_finding_event_time", "company_id", "maintenance_event_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_type: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceVerification(Base):
    """Append-only supervisor decision on a completed maintenance occurrence."""

    __tablename__ = "machinery_maintenance_verifications"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_verification_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_verification_event_company",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_verification_user_membership",
        ),
        CheckConstraint(
            "verification_result IN ('accepted', 'rework_required')",
            name="ck_machinery_maintenance_verification_result",
        ),
        CheckConstraint(
            "verification_result <> 'rework_required' OR length(trim(note)) > 0",
            name="ck_machinery_maintenance_verification_rework_note",
        ),
        Index(
            "ix_machinery_maintenance_verification_event_time",
            "company_id", "maintenance_event_id", "verified_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verification_result: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    verified_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
)", name="ck_machinery_defect_checklist_item_code"),
        Index("ix_machinery_defect_asset_status", "company_id", "machinery_asset_id", "status", "severity"),
        Index("ix_machinery_defect_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    inspection_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_to_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False, server_default="other")
    severity: Mapped[str] = mapped_column(String(20), nullable=False, server_default="medium")
    safety_related: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    operation_restricted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    immediate_action: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="open")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution_notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepair(TimestampMixin, Base):
    """A repair work package, distinct from the original breakdown report."""

    __tablename__ = "machinery_repairs"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_id_company"),
        UniqueConstraint("id", "company_id", "machinery_asset_id", name="uq_machinery_repair_asset_company"),
        UniqueConstraint("company_id", "repair_code", name="uq_machinery_repair_company_code"),
        ForeignKeyConstraint(["machinery_asset_id", "company_id"], ["machinery_assets.id", "machinery_assets.company_id"], name="fk_machinery_repair_asset_company"),
        ForeignKeyConstraint(["breakdown_id", "company_id", "machinery_asset_id"], ["machinery_breakdowns.id", "machinery_breakdowns.company_id", "machinery_breakdowns.machinery_asset_id"], name="fk_machinery_repair_breakdown_asset_company"),
        ForeignKeyConstraint(["created_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_creator_membership"),
        ForeignKeyConstraint(["returned_to_service_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_return_employee_company"),
        CheckConstraint("repair_code = upper(repair_code)", name="ck_machinery_repair_code_upper"),
        CheckConstraint("priority IN ('low', 'normal', 'high', 'critical')", name="ck_machinery_repair_priority"),
        CheckConstraint("status IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_status"),
        CheckConstraint("length(trim(repair_code)) > 0", name="ck_machinery_repair_code_nonempty"),
        CheckConstraint("time_spent_minutes IS NULL OR time_spent_minutes >= 0", name="ck_machinery_repair_time_nonnegative"),
        CheckConstraint("status NOT IN ('in_progress', 'testing', 'completed', 'returned_to_service') OR started_at IS NOT NULL", name="ck_machinery_repair_started_timestamp"),
        CheckConstraint("status NOT IN ('completed', 'returned_to_service') OR completed_at IS NOT NULL", name="ck_machinery_repair_completed_timestamp"),
        CheckConstraint("status <> 'returned_to_service' OR (returned_to_service_at IS NOT NULL AND returned_to_service_by_employee_id IS NOT NULL AND readiness_outcome IN ('ready', 'ready_with_restrictions'))", name="ck_machinery_repair_return_to_service_evidence"),
        CheckConstraint("readiness_outcome IS NULL OR readiness_outcome IN ('ready', 'ready_with_restrictions', 'further_work', 'testing_required', 'not_ready')", name="ck_machinery_repair_readiness_outcome"),
        CheckConstraint("readiness_outcome <> 'ready_with_restrictions' OR (restrictions IS NOT NULL AND length(trim(restrictions)) > 0)", name="ck_machinery_repair_readiness_restrictions"),
        CheckConstraint("completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at", name="ck_machinery_repair_completion_after_start"),
        Index("ix_machinery_repair_asset_status", "company_id", "machinery_asset_id", "status", "priority"),
        Index("ix_machinery_repair_breakdown", "company_id", "breakdown_id"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    breakdown_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    repair_code: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, server_default="reported")
    priority: Mapped[str] = mapped_column(String(20), nullable=False, server_default="normal")
    diagnosis: Mapped[str | None] = mapped_column(Text)
    work_performed: Mapped[str | None] = mapped_column(Text)
    external_assistance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    external_provider_name: Mapped[str | None] = mapped_column(String(180))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    time_spent_minutes: Mapped[int | None] = mapped_column(Integer)
    readiness_outcome: Mapped[str | None] = mapped_column(String(40))
    restrictions: Mapped[str | None] = mapped_column(Text)
    test_results: Mapped[str | None] = mapped_column(Text)
    returned_to_service_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    returned_to_service_by_employee_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairDefect(TimestampMixin, Base):
    """Many-to-many link: one repair may address several defects and vice versa."""

    __tablename__ = "machinery_repair_defects"
    __table_args__ = (
        UniqueConstraint("company_id", "repair_id", "defect_id", name="uq_machinery_repair_defect_pair"),
        ForeignKeyConstraint(["repair_id", "company_id", "machinery_asset_id"], ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"], name="fk_machinery_repair_defect_repair_asset_company"),
        ForeignKeyConstraint(["defect_id", "company_id", "machinery_asset_id"], ["machinery_defects.id", "machinery_defects.company_id", "machinery_defects.machinery_asset_id"], name="fk_machinery_repair_defect_defect_asset_company"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    defect_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class MachineryRepairAssignment(TimestampMixin, Base):
    """Date-ranged mechanic assignment; no workshop-supervisor role is assumed."""

    __tablename__ = "machinery_repair_assignments"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_assignment_id_company"),
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_assignment_repair_company"),
        ForeignKeyConstraint(["employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_assignment_employee_company"),
        ForeignKeyConstraint(["assigned_by_user_id", "company_id"], ["company_memberships.user_id", "company_memberships.company_id"], name="fk_machinery_repair_assignment_actor_membership"),
        CheckConstraint("unassigned_at IS NULL OR unassigned_at >= assigned_at", name="ck_machinery_repair_assignment_dates"),
        Index("uq_machinery_repair_assignment_active", "company_id", "repair_id", "employee_id", unique=True, postgresql_where=text("unassigned_at IS NULL")),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)


class MachineryRepairLabourEntry(Base):
    """Append-only, attributable mechanic time recorded against a repair work order."""

    __tablename__ = "machinery_repair_labour_entries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["repair_id", "company_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id"],
            name="fk_machinery_repair_labour_repair_company",
        ),
        ForeignKeyConstraint(
            ["employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_labour_employee_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_labour_actor_membership",
        ),
        CheckConstraint(
            "minutes_spent BETWEEN 1 AND 1440",
            name="ck_machinery_repair_labour_minutes",
        ),
        CheckConstraint(
            "length(trim(work_description)) > 0",
            name="ck_machinery_repair_labour_description",
        ),
        Index(
            "ix_machinery_repair_labour_time",
            "company_id", "repair_id", "worked_at",
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    worked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    minutes_spent: Mapped[int] = mapped_column(Integer, nullable=False)
    work_description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class MachineryRepairProgressEvent(Base):
    """Append-only repair progress, diagnosis, testing and readiness evidence."""

    __tablename__ = "machinery_repair_progress_events"
    __table_args__ = (
        ForeignKeyConstraint(["repair_id", "company_id"], ["machinery_repairs.id", "machinery_repairs.company_id"], name="fk_machinery_repair_progress_repair_company"),
        ForeignKeyConstraint(["recorded_by_employee_id", "company_id"], ["employees.id", "employees.company_id"], name="fk_machinery_repair_progress_employee_company"),
        CheckConstraint("event_type IN ('status_change', 'diagnosis', 'work_note', 'parts_request', 'external_assistance', 'test_result', 'readiness_decision', 'other')", name="ck_machinery_repair_progress_type"),
        CheckConstraint("status_after IS NULL OR status_after IN ('reported', 'assessed', 'awaiting_parts', 'awaiting_external_assistance', 'in_progress', 'testing', 'completed', 'returned_to_service', 'cancelled', 'superseded')", name="ck_machinery_repair_progress_status"),
        Index("ix_machinery_repair_progress_time", "company_id", "repair_id", "recorded_at"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recorded_by_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(30), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status_after: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryRepairPartIssue(Base):
    """Repair parts attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_repair_part_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_repair_part_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_repair_part_issue_stock_line"),
        ForeignKeyConstraint(
            ["repair_id", "company_id", "machinery_asset_id"],
            ["machinery_repairs.id", "machinery_repairs.company_id", "machinery_repairs.machinery_asset_id"],
            name="fk_machinery_repair_part_issue_repair_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_repair_part_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_repair_part_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_repair_part_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_repair_part_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_to_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_repair_part_issue_recipient_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_repair_part_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_repair_part_issue_creator_membership",
        ),
        CheckConstraint("quantity > 0", name="ck_machinery_repair_part_issue_quantity_positive"),
        CheckConstraint("length(trim(unit)) > 0", name="ck_machinery_repair_part_issue_unit_nonempty"),
        Index(
            "ix_machinery_repair_part_issue_repair_time",
            "company_id", "repair_id", "issued_at",
        ),
        Index(
            "ix_machinery_repair_part_issue_asset_time",
            "company_id", "machinery_asset_id", "issued_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    repair_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    issued_to_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryFuelIssue(Base):
    """Machinery fuel attribution linked to an immutable posted inventory issue line."""

    __tablename__ = "machinery_fuel_issues"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_fuel_issue_id_company"),
        UniqueConstraint("stock_transaction_line_id", name="uq_machinery_fuel_issue_stock_line"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_fuel_issue_asset_company",
        ),
        ForeignKeyConstraint(
            ["stock_issue_id", "company_id"],
            ["inventory_stock_issues.id", "inventory_stock_issues.company_id"],
            name="fk_machinery_fuel_issue_stock_issue_company",
        ),
        ForeignKeyConstraint(
            ["stock_transaction_line_id", "company_id"],
            ["inventory_stock_transaction_lines.id", "inventory_stock_transaction_lines.company_id"],
            name="fk_machinery_fuel_issue_stock_line_company",
        ),
        ForeignKeyConstraint(
            ["item_id", "company_id"],
            ["inventory_items.id", "inventory_items.company_id"],
            name="fk_machinery_fuel_issue_item_company",
        ),
        ForeignKeyConstraint(
            ["source_location_id", "company_id"],
            ["inventory_locations.id", "inventory_locations.company_id"],
            name="fk_machinery_fuel_issue_location_company",
        ),
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_issuer_membership",
        ),
        ForeignKeyConstraint(
            ["operator_employee_id", "company_id"],
            ["employees.id", "employees.company_id"],
            name="fk_machinery_fuel_issue_operator_company",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_machinery_fuel_issue_project_company",
        ),
        ForeignKeyConstraint(
            ["camp_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_machinery_fuel_issue_camp_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_fuel_issue_creator_membership",
        ),
        CheckConstraint("quantity_litres > 0", name="ck_machinery_fuel_issue_quantity_positive"),
        CheckConstraint("meter_reading_value IS NULL OR meter_reading_value >= 0", name="ck_machinery_fuel_issue_meter_nonnegative"),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer'))",
            name="ck_machinery_fuel_issue_meter_pair",
        ),
        CheckConstraint(
            "measurement_method IN ('metered', 'manual')",
            name="ck_machinery_fuel_issue_measurement_method",
        ),
        Index("ix_machinery_fuel_issue_asset_time", "company_id", "machinery_asset_id", "issued_at"),
        Index("ix_machinery_fuel_issue_operator_time", "company_id", "operator_employee_id", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_issue_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    stock_transaction_line_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    source_location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    camp_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    project_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    operator_employee_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(16, 3), nullable=False)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    measurement_method: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryExternalServiceRecord(Base):
    """Append-only evidence of servicing performed by an external provider."""

    __tablename__ = "machinery_external_service_records"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_external_service_id_company"),
        ForeignKeyConstraint(
            ["machinery_asset_id", "company_id"],
            ["machinery_assets.id", "machinery_assets.company_id"],
            name="fk_machinery_external_service_asset_company",
        ),
        ForeignKeyConstraint(
            ["created_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_external_service_creator_membership",
        ),
        CheckConstraint(
            "service_type IN ('scheduled_service', 'repair', 'inspection', 'warranty', 'recall', 'other')",
            name="ck_machinery_external_service_type",
        ),
        CheckConstraint(
            "provider_type IN ('dealer', 'workshop', 'manufacturer', 'mobile_mechanic', 'other')",
            name="ck_machinery_external_service_provider_type",
        ),
        CheckConstraint("length(trim(provider_name)) > 0", name="ck_machinery_external_service_provider_name"),
        CheckConstraint("length(trim(work_performed)) > 0", name="ck_machinery_external_service_work"),
        CheckConstraint("service_cost IS NULL OR service_cost >= 0", name="ck_machinery_external_service_cost_nonnegative"),
        CheckConstraint(
            "service_completed_at IS NULL OR service_completed_at >= service_date",
            name="ck_machinery_external_service_completion_order",
        ),
        CheckConstraint(
            "meter_reading_value IS NULL OR meter_reading_value >= 0",
            name="ck_machinery_external_service_meter_nonnegative",
        ),
        CheckConstraint(
            "(meter_reading_value IS NULL AND meter_type IS NULL AND meter_unit IS NULL) OR "
            "(meter_reading_value IS NOT NULL AND meter_type IN ('hour_meter', 'odometer') AND "
            "((meter_type = 'hour_meter' AND meter_unit = 'hours') OR "
            "(meter_type = 'odometer' AND meter_unit = 'km')))",
            name="ck_machinery_external_service_meter_pair",
        ),
        CheckConstraint(
            "currency_code IS NULL OR currency_code ~ '^[A-Z]{3}$'",
            name="ck_machinery_external_service_currency",
        ),
        Index(
            "ix_machinery_external_service_asset_date",
            "company_id", "machinery_asset_id", "service_date", "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    machinery_asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    service_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(180), nullable=False)
    provider_contact_name: Mapped[str | None] = mapped_column(String(160))
    provider_phone: Mapped[str | None] = mapped_column(String(50))
    provider_email: Mapped[str | None] = mapped_column(String(254))
    service_reference: Mapped[str | None] = mapped_column(String(120))
    invoice_reference: Mapped[str | None] = mapped_column(String(120))
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    service_completed_at: Mapped[date | None] = mapped_column(Date)
    meter_type: Mapped[str | None] = mapped_column(String(20))
    meter_reading_value: Mapped[Decimal | None] = mapped_column(Numeric(16, 2))
    meter_unit: Mapped[str | None] = mapped_column(String(20))
    work_performed: Mapped[str] = mapped_column(Text, nullable=False)
    findings: Mapped[str | None] = mapped_column(Text)
    recommendations: Mapped[str | None] = mapped_column(Text)
    follow_up_due_date: Mapped[date | None] = mapped_column(Date)
    service_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency_code: Mapped[str | None] = mapped_column(String(3))
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceFinding(Base):
    """Append-only observation or follow-up note attached to completed maintenance."""

    __tablename__ = "machinery_maintenance_findings"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_finding_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_finding_event_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_finding_recorder_membership",
        ),
        CheckConstraint("finding_type IN ('observation', 'recommendation', 'follow_up')", name="ck_machinery_maintenance_finding_type"),
        CheckConstraint("length(trim(title)) > 0", name="ck_machinery_maintenance_finding_title"),
        CheckConstraint("length(trim(description)) > 0", name="ck_machinery_maintenance_finding_description"),
        Index("ix_machinery_maintenance_finding_event_time", "company_id", "maintenance_event_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    finding_type: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class MachineryMaintenanceVerification(Base):
    """Append-only supervisor decision on a completed maintenance occurrence."""

    __tablename__ = "machinery_maintenance_verifications"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_machinery_maintenance_verification_id_company"),
        ForeignKeyConstraint(
            ["maintenance_event_id", "company_id"],
            ["machinery_maintenance_events.id", "machinery_maintenance_events.company_id"],
            name="fk_machinery_maintenance_verification_event_company",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_machinery_maintenance_verification_user_membership",
        ),
        CheckConstraint(
            "verification_result IN ('accepted', 'rework_required')",
            name="ck_machinery_maintenance_verification_result",
        ),
        CheckConstraint(
            "verification_result <> 'rework_required' OR length(trim(note)) > 0",
            name="ck_machinery_maintenance_verification_rework_note",
        ),
        Index(
            "ix_machinery_maintenance_verification_event_time",
            "company_id", "maintenance_event_id", "verified_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    maintenance_event_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verification_result: Mapped[str] = mapped_column(String(24), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    verified_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
