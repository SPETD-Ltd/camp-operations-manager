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
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db_base import Base
from app.models.core import TimestampMixin


class ProjectLocation(TimestampMixin, Base):
    """Reusable physical/geographical location associated with projects.

    site_id references the existing company Site record, which is the
    current camp/operating-site scope used by the backend.
    """

    __tablename__ = "project_locations"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_location_id_company"
        ),
        UniqueConstraint(
            "company_id", "code", name="uq_project_location_company_code"
        ),
        ForeignKeyConstraint(
            ["site_id", "company_id"],
            ["sites.id", "sites.company_id"],
            name="fk_project_location_site_company",
        ),
        ForeignKeyConstraint(
            ["recorded_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_location_recorder_membership",
        ),
        ForeignKeyConstraint(
            ["verified_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_location_verifier_membership",
        ),
        CheckConstraint(
            "(latitude IS NULL AND longitude IS NULL) OR "
            "(latitude IS NOT NULL AND longitude IS NOT NULL)",
            name="ck_project_location_coordinate_pair",
        ),
        CheckConstraint(
            "latitude IS NULL OR latitude BETWEEN -90 AND 90",
            name="ck_project_location_latitude_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR longitude BETWEEN -180 AND 180",
            name="ck_project_location_longitude_range",
        ),
        CheckConstraint(
            "(verified_by_user_id IS NULL AND verified_at IS NULL) OR "
            "(verified_by_user_id IS NOT NULL AND verified_at IS NOT NULL)",
            name="ck_project_location_verification_pair",
        ),
        Index("ix_project_location_company_active", "company_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    site_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    physical_description: Mapped[str | None] = mapped_column(Text)
    access_roads: Mapped[str | None] = mapped_column(Text)
    landmarks: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProjectLocationAssignment(TimestampMixin, Base):
    """Date-ranged relationship between a project and a reusable location."""

    __tablename__ = "project_location_assignments"
    __table_args__ = (
        UniqueConstraint(
            "id", "company_id", name="uq_project_location_assignment_id_company"
        ),
        UniqueConstraint(
            "company_id", "project_id", "location_id",
            "relationship_type", "start_date",
            name="uq_project_location_assignment_start",
        ),
        ForeignKeyConstraint(
            ["project_id", "company_id"],
            ["projects.id", "projects.company_id"],
            name="fk_project_location_assignment_project_company",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["location_id", "company_id"],
            ["project_locations.id", "project_locations.company_id"],
            name="fk_project_location_assignment_location_company",
        ),
        ForeignKeyConstraint(
            ["assigned_by_user_id", "company_id"],
            ["company_memberships.user_id", "company_memberships.company_id"],
            name="fk_project_location_assignment_actor_membership",
        ),
        CheckConstraint(
            "relationship_type IN ('main_work_site', 'material_storage', "
            "'access_route', 'supporting_facility', 'secondary_work_area')",
            name="ck_project_location_assignment_type",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_project_location_assignment_valid_dates",
        ),
        Index(
            "ix_project_location_assignment_project_dates",
            "company_id", "project_id", "start_date", "end_date",
        ),
        Index(
            "ix_project_location_assignment_location_dates",
            "company_id", "location_id", "start_date", "end_date",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("companies.id"), nullable=False
    )
    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
