import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, Numeric, String, Text, Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class SafetyEmergencyContact(TimestampMixin, Base):
    """Company-scoped emergency contact with explicit verification and review state."""

    __tablename__ = "safety_emergency_contacts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_contact_verifier_membership",
        ),
        CheckConstraint(
            "contact_type IN ('camp_management', 'medical', 'emergency_service', "
            "'evacuation_operator', 'transport', 'other')",
            name="ck_safety_emergency_contact_type",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'review_required', 'retired')",
            name="ck_safety_emergency_contact_verification_status",
        ),
        CheckConstraint("length(trim(contact_name)) > 0", name="ck_safety_emergency_contact_name"),
        CheckConstraint("phone_primary IS NULL OR length(trim(phone_primary)) > 0", name="ck_safety_emergency_contact_phone"),
        CheckConstraint(
            "(verification_status = 'verified' AND verified_at IS NOT NULL "
            "AND verified_by_user_id IS NOT NULL AND verification_evidence IS NOT NULL "
            "AND length(trim(verification_evidence)) > 0) OR "
            "(verification_status <> 'verified')",
            name="ck_safety_emergency_contact_verified_evidence",
        ),
        Index("ix_safety_emergency_contact_company_type_status", "company_id", "contact_type", "verification_status"),
        Index("ix_safety_emergency_contact_company_review", "company_id", "review_due_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    contact_type: Mapped[str] = mapped_column(String(30), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    organisation_name: Mapped[str | None] = mapped_column(String(200))
    role_or_service: Mapped[str | None] = mapped_column(String(200))
    phone_primary: Mapped[str | None] = mapped_column(String(80))
    phone_alternative: Mapped[str | None] = mapped_column(String(80))
    email: Mapped[str | None] = mapped_column(String(254))
    activation_instructions: Mapped[str | None] = mapped_column(Text)
    coverage_or_limitations: Mapped[str | None] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="unverified", server_default="unverified")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    verification_evidence: Mapped[str | None] = mapped_column(Text)
    review_due_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyLandingZone(TimestampMixin, Base):
    """Company-scoped potential landing location; coordinates never imply operational approval."""

    __tablename__ = "safety_emergency_landing_zones"
    __table_args__ = (
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_landing_zone_verifier_membership",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'review_required', 'retired')",
            name="ck_safety_landing_zone_verification_status",
        ),
        CheckConstraint("length(trim(location_name)) > 0", name="ck_safety_landing_zone_name"),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)",
            name="ck_safety_landing_zone_coordinates_pair_range",
        ),
        CheckConstraint(
            "(verification_status = 'verified' AND verified_at IS NOT NULL "
            "AND verified_by_user_id IS NOT NULL AND verification_evidence IS NOT NULL "
            "AND length(trim(verification_evidence)) > 0 "
            "AND operator_confirmed_by IS NOT NULL AND length(trim(operator_confirmed_by)) > 0 "
            "AND operator_confirmation_reference IS NOT NULL "
            "AND length(trim(operator_confirmation_reference)) > 0) OR "
            "(verification_status <> 'verified')",
            name="ck_safety_landing_zone_verified_operator_evidence",
        ),
        Index("ix_safety_landing_zone_company_status", "company_id", "verification_status"),
        Index("ix_safety_landing_zone_company_name", "company_id", "location_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[float | None] = mapped_column(Numeric(9, 6))
    access_information: Mapped[str | None] = mapped_column(Text)
    physical_description: Mapped[str | None] = mapped_column(Text)
    hazards_or_obstructions: Mapped[str | None] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="unverified", server_default="unverified")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    verification_evidence: Mapped[str | None] = mapped_column(Text)
    operator_confirmed_by: Mapped[str | None] = mapped_column(String(200))
    operator_confirmation_reference: Mapped[str | None] = mapped_column(String(500))
    review_due_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyEvacuationArrangement(TimestampMixin, Base):
    """Company emergency transport/evacuation arrangement with provider-backed verification."""

    __tablename__ = "safety_emergency_evacuation_arrangements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_evacuation_arrangement_verifier_membership",
        ),
        CheckConstraint(
            "arrangement_type IN ('medical', 'helicopter', 'ground_transport', 'marine_transport', 'other')",
            name="ck_safety_evacuation_arrangement_type",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'review_required', 'retired')",
            name="ck_safety_evacuation_arrangement_status",
        ),
        CheckConstraint("length(trim(arrangement_name)) > 0", name="ck_safety_evacuation_arrangement_name"),
        CheckConstraint(
            "(verification_status = 'verified' AND verified_at IS NOT NULL AND verified_by_user_id IS NOT NULL "
            "AND verification_evidence IS NOT NULL AND length(trim(verification_evidence)) > 0 "
            "AND provider_confirmed_by IS NOT NULL AND length(trim(provider_confirmed_by)) > 0 "
            "AND provider_confirmation_reference IS NOT NULL AND length(trim(provider_confirmation_reference)) > 0 "
            "AND provider_name IS NOT NULL AND length(trim(provider_name)) > 0 "
            "AND activation_instructions IS NOT NULL AND length(trim(activation_instructions)) > 0) "
            "OR verification_status <> 'verified'",
            name="ck_safety_evacuation_arrangement_verified_evidence",
        ),
        Index("ix_safety_evacuation_arrangement_company_type_status", "company_id", "arrangement_type", "verification_status"),
        Index("ix_safety_evacuation_arrangement_company_review", "company_id", "review_due_date"),
        Index("ix_safety_evacuation_arrangement_company_validity", "company_id", "valid_until"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    arrangement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    arrangement_name: Mapped[str] = mapped_column(String(200), nullable=False)
    provider_name: Mapped[str | None] = mapped_column(String(200))
    service_or_contract_reference: Mapped[str | None] = mapped_column(String(500))
    primary_emergency_number: Mapped[str | None] = mapped_column(String(80))
    alternative_emergency_number: Mapped[str | None] = mapped_column(String(80))
    operational_contact: Mapped[str | None] = mapped_column(String(200))
    activation_instructions: Mapped[str | None] = mapped_column(Text)
    coverage_or_limitations: Mapped[str | None] = mapped_column(Text)
    company_coverage_details: Mapped[str | None] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="unverified", server_default="unverified")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    verification_evidence: Mapped[str | None] = mapped_column(Text)
    provider_confirmed_by: Mapped[str | None] = mapped_column(String(200))
    provider_confirmation_reference: Mapped[str | None] = mapped_column(String(500))
    valid_until: Mapped[date | None] = mapped_column(Date)
    review_due_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyResponseProcedure(TimestampMixin, Base):
    """Versioned company emergency procedure; approval is explicit and evidence-backed."""

    __tablename__ = "safety_emergency_response_procedures"
    __table_args__ = (
        ForeignKeyConstraint(
            ["approved_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_procedure_approver_membership",
        ),
        CheckConstraint(
            "procedure_type IN ('fire', 'tsunami', 'medical_emergency', 'evacuation', 'communications_failure', 'severe_weather', 'security', 'other')",
            name="ck_safety_emergency_procedure_type",
        ),
        CheckConstraint(
            "approval_status IN ('draft', 'unverified', 'approved', 'review_required', 'retired')",
            name="ck_safety_emergency_procedure_status",
        ),
        CheckConstraint("length(trim(procedure_name)) > 0 AND length(trim(procedure_content)) > 0", name="ck_safety_emergency_procedure_content"),
        CheckConstraint("version_number > 0", name="ck_safety_emergency_procedure_version"),
        CheckConstraint(
            "(approval_status = 'approved' AND approved_at IS NOT NULL AND approved_by_user_id IS NOT NULL "
            "AND approval_evidence IS NOT NULL AND length(trim(approval_evidence)) > 0 "
            "AND approval_reference IS NOT NULL AND length(trim(approval_reference)) > 0) "
            "OR approval_status <> 'approved'",
            name="ck_safety_emergency_procedure_approval_evidence",
        ),
        CheckConstraint("review_due_date IS NULL OR effective_from IS NULL OR review_due_date >= effective_from", name="ck_safety_emergency_procedure_review_date"),
        Index("uq_safety_emergency_procedure_company_version", "company_id", "procedure_type", "procedure_name", "version_number", unique=True),
        Index("ix_safety_emergency_procedure_company_status", "company_id", "approval_status", "procedure_type"),
        Index("ix_safety_emergency_procedure_company_review", "company_id", "review_due_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    procedure_type: Mapped[str] = mapped_column(String(40), nullable=False)
    procedure_name: Mapped[str] = mapped_column(String(200), nullable=False)
    version_number: Mapped[int] = mapped_column(nullable=False, default=1, server_default="1")
    scope_or_location: Mapped[str | None] = mapped_column(String(300))
    procedure_content: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", server_default="draft")
    effective_from: Mapped[date | None] = mapped_column(Date)
    review_due_date: Mapped[date | None] = mapped_column(Date)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    approval_evidence: Mapped[str | None] = mapped_column(Text)
    approval_reference: Mapped[str | None] = mapped_column(String(500))
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
