import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint, Date, DateTime, ForeignKey, ForeignKeyConstraint,
    Index, Numeric, String, Text, UniqueConstraint, Uuid,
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
        UniqueConstraint("id", "company_id", name="uq_safety_landing_zone_id_company"),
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



class SafetyEmergencyLandingZoneVerificationEvent(TimestampMixin, Base):
    """Immutable snapshot of each evidence-backed landing-zone verification."""

    __tablename__ = "safety_emergency_landing_zone_verification_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["landing_zone_id", "company_id"],
            ["safety_emergency_landing_zones.id", "safety_emergency_landing_zones.company_id"],
            name="fk_safety_landing_zone_verification_event_zone",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_landing_zone_verification_event_actor",
        ),
        Index("ix_safety_landing_zone_verification_event_company_zone_time",
              "company_id", "landing_zone_id", "verified_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    landing_zone_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verification_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    operator_confirmed_by: Mapped[str] = mapped_column(String(200), nullable=False)
    operator_confirmation_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    review_due_date: Mapped[date | None] = mapped_column(Date)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyEvacuationArrangementVerificationEvent(TimestampMixin, Base):
    """Immutable snapshot of each provider-backed evacuation verification."""

    __tablename__ = "safety_emergency_evacuation_arrangement_verification_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evacuation_verification_event_arrangement",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_evacuation_verification_event_actor",
        ),
        Index(
            "ix_safety_evac_verif_evt_company_arrangement_time",
            "company_id", "arrangement_id", "verified_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    arrangement_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verification_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(200), nullable=False)
    service_or_contract_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    provider_confirmed_by: Mapped[str] = mapped_column(String(200), nullable=False)
    provider_confirmation_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    activation_instructions: Mapped[str] = mapped_column(Text, nullable=False)
    valid_until: Mapped[date | None] = mapped_column(Date)
    review_due_date: Mapped[date | None] = mapped_column(Date)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyEvacuationArrangement(TimestampMixin, Base):
    """Company emergency transport/evacuation arrangement with provider-backed verification."""

    __tablename__ = "safety_emergency_evacuation_arrangements"
    __table_args__ = (
        UniqueConstraint("id", "company_id", name="uq_safety_evacuation_arrangement_id_company"),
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


class SafetyEmergencyEvacuationArrangementSupersession(TimestampMixin, Base):
    """Immutable, evidence-backed replacement link between evacuation arrangements."""

    __tablename__ = "safety_emergency_evacuation_arrangement_supersessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["superseded_arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evac_arrangement_supersession_old",
        ),
        ForeignKeyConstraint(
            ["replacement_arrangement_id", "company_id"],
            ["safety_emergency_evacuation_arrangements.id", "safety_emergency_evacuation_arrangements.company_id"],
            name="fk_safety_evac_arrangement_supersession_new",
        ),
        ForeignKeyConstraint(
            ["superseded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_evac_arrangement_supersession_actor",
        ),
        CheckConstraint(
            "superseded_arrangement_id <> replacement_arrangement_id",
            name="ck_safety_evac_arrangement_supersession_distinct",
        ),
        CheckConstraint(
            "length(trim(reason)) > 0 AND length(trim(evidence)) > 0 AND length(trim(reference)) > 0",
            name="ck_safety_evac_arrangement_supersession_evidence",
        ),
        UniqueConstraint("superseded_arrangement_id", name="uq_safety_evac_arrangement_superseded_once"),
        Index("ix_safety_evac_arrangement_supersession_company_time", "company_id", "superseded_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    superseded_arrangement_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    replacement_arrangement_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    reference: Mapped[str] = mapped_column(String(500), nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    superseded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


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
        UniqueConstraint("id", "company_id", name="uq_safety_emergency_procedure_id_company"),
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



class SafetyEmergencyResponseProcedureSupersession(TimestampMixin, Base):
    """Immutable, evidence-backed replacement link between approved procedure versions."""

    __tablename__ = "safety_emergency_response_procedure_supersessions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["superseded_procedure_id", "company_id"],
            ["safety_emergency_response_procedures.id", "safety_emergency_response_procedures.company_id"],
            name="fk_safety_emergency_procedure_supersession_old_version",
        ),
        ForeignKeyConstraint(
            ["replacement_procedure_id", "company_id"],
            ["safety_emergency_response_procedures.id", "safety_emergency_response_procedures.company_id"],
            name="fk_safety_emergency_procedure_supersession_new_version",
        ),
        ForeignKeyConstraint(
            ["superseded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_procedure_supersession_actor",
        ),
        CheckConstraint(
            "superseded_procedure_id <> replacement_procedure_id",
            name="ck_safety_emergency_procedure_supersession_distinct_versions",
        ),
        UniqueConstraint("superseded_procedure_id", name="uq_safety_emergency_procedure_superseded_once"),
        UniqueConstraint("replacement_procedure_id", name="uq_safety_emergency_procedure_replacement_once"),
        Index("ix_safety_emergency_procedure_supersession_company_time", "company_id", "superseded_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    superseded_procedure_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    replacement_procedure_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    reference: Mapped[str] = mapped_column(String(500), nullable=False)
    superseded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    superseded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)


class SafetyEmergencyInstruction(TimestampMixin, Base):
    """Company-scoped emergency instruction issue; updates and delivery evidence are separate events."""

    __tablename__ = "safety_emergency_instructions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["issued_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_instruction_issuer_membership",
        ),
        CheckConstraint(
            "emergency_type IN ('fire', 'tsunami', 'medical_emergency', 'evacuation', 'communications_failure', 'severe_weather', 'security', 'other')",
            name="ck_safety_emergency_instruction_type",
        ),
        CheckConstraint(
            "affected_scope_type IN ('company', 'camp', 'project', 'location')",
            name="ck_safety_emergency_instruction_scope",
        ),
        CheckConstraint(
            "status IN ('active', 'cancelled') AND "
            "((status = 'active' AND cancelled_at IS NULL) OR (status = 'cancelled' AND cancelled_at IS NOT NULL))",
            name="ck_safety_emergency_instruction_status",
        ),
        CheckConstraint(
            "length(trim(issuing_authority)) > 0 AND length(trim(affected_scope_description)) > 0 "
            "AND length(trim(immediate_instructions)) > 0 AND length(trim(intended_recipients)) > 0",
            name="ck_safety_emergency_instruction_required_text",
        ),
        UniqueConstraint("id", "company_id", name="uq_safety_emergency_instruction_id_company"),
        Index("ix_safety_emergency_instruction_company_status_issued", "company_id", "status", "issued_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("companies.id"), nullable=False)
    emergency_type: Mapped[str] = mapped_column(String(40), nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(200), nullable=False)
    affected_scope_type: Mapped[str] = mapped_column(String(20), nullable=False)
    affected_scope_description: Mapped[str] = mapped_column(String(500), nullable=False)
    immediate_instructions: Mapped[str] = mapped_column(Text, nullable=False)
    intended_recipients: Mapped[str] = mapped_column(Text, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    issued_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", server_default="active")
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SafetyEmergencyInstructionEvent(Base):
    """Append-only evidence of instruction updates, delivery, acknowledgement and action."""

    __tablename__ = "safety_emergency_instruction_events"
    __table_args__ = (
        ForeignKeyConstraint(
            ["instruction_id", "company_id"],
            ["safety_emergency_instructions.id", "safety_emergency_instructions.company_id"],
            name="fk_safety_emergency_instruction_event_instruction_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_safety_emergency_instruction_event_recorder_membership",
        ),
        CheckConstraint(
            "event_type IN ('instruction_updated', 'delivery_recorded', 'acknowledgement_recorded', 'action_recorded', 'cancelled')",
            name="ck_safety_emergency_instruction_event_type",
        ),
        CheckConstraint("length(trim(event_details)) > 0", name="ck_safety_emergency_instruction_event_details"),
        CheckConstraint(
            "(event_type = 'delivery_recorded' AND recipient_reference IS NOT NULL "
            "AND length(trim(recipient_reference)) > 0 AND delivery_status IS NOT NULL AND delivery_status IN ('delivered', 'not_delivered', 'unable_to_confirm')) "
            "OR (event_type <> 'delivery_recorded' AND delivery_status IS NULL)",
            name="ck_safety_emergency_instruction_event_delivery",
        ),
        CheckConstraint(
            "(event_type = 'acknowledgement_recorded' AND recipient_reference IS NOT NULL "
            "AND length(trim(recipient_reference)) > 0 AND acknowledgement_status IS NOT NULL AND acknowledgement_status IN ('acknowledged', 'declined', 'unable_to_acknowledge')) "
            "OR (event_type <> 'acknowledgement_recorded' AND acknowledgement_status IS NULL)",
            name="ck_safety_emergency_instruction_event_acknowledgement",
        ),
        CheckConstraint(
            "(event_type = 'instruction_updated' AND revised_instructions IS NOT NULL "
            "AND length(trim(revised_instructions)) > 0) OR "
            "(event_type <> 'instruction_updated' AND revised_instructions IS NULL)",
            name="ck_safety_emergency_instruction_event_revision",
        ),
        Index("ix_safety_emergency_instruction_event_company_instruction_time", "company_id", "instruction_id", "event_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    company_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    instruction_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    event_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    recipient_reference: Mapped[str | None] = mapped_column(String(300))
    delivery_status: Mapped[str | None] = mapped_column(String(24))
    acknowledgement_status: Mapped[str | None] = mapped_column(String(32))
    revised_instructions: Mapped[str | None] = mapped_column(Text)
    event_details: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(500))
