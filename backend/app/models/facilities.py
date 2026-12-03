"""Hospitals, departments, doctor affiliations, availability, and pharmacies."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    AffiliationStatus,
    ConsultationMode,
    FacilityStatus,
    FacilityType,
)

if TYPE_CHECKING:
    from app.models.appointments import Appointment, AppointmentSlot, QueueEntry
    from app.models.auth import DoctorProfile, HospitalStaffProfile, PharmacyStaffProfile
    from app.models.pharmacy import PharmacyOrder


class Hospital(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Hospital or clinical healthcare facility with geolocation coordinates."""

    __tablename__ = "hospitals"
    __table_args__ = (
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="valid_hospital_latitude",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="valid_hospital_longitude",
        ),
        Index("ix_hospitals_city_status", "city", "status"),
        Index("ix_hospitals_geo", "latitude", "longitude"),
        Index("ix_hospitals_is_demo", "is_demo"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    facility_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    facility_type: Mapped[FacilityType] = mapped_column(
        pg_enum(FacilityType, "facility_type_enum"),
        nullable=False,
        default=FacilityType.HOSPITAL,
        server_default=FacilityType.HOSPITAL.value,
    )
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address_line1: Mapped[str] = mapped_column(String(255), nullable=False)
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    latitude: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    emergency_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    operating_hours_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[FacilityStatus] = mapped_column(
        pg_enum(FacilityStatus, "facility_status_enum"),
        nullable=False,
        default=FacilityStatus.ACTIVE,
        server_default=FacilityStatus.ACTIVE.value,
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    departments: Mapped[list[HospitalDepartment]] = relationship(
        back_populates="hospital", cascade="all, delete-orphan"
    )
    doctor_affiliations: Mapped[list[HospitalDoctor]] = relationship(
        back_populates="hospital", cascade="all, delete-orphan"
    )
    staff_members: Mapped[list[HospitalStaffProfile]] = relationship(back_populates="hospital")
    doctor_availabilities: Mapped[list[DoctorAvailability]] = relationship(
        back_populates="hospital", cascade="all, delete-orphan"
    )
    appointment_slots: Mapped[list[AppointmentSlot]] = relationship(back_populates="hospital")
    appointments: Mapped[list[Appointment]] = relationship(back_populates="hospital")
    queue_entries: Mapped[list[QueueEntry]] = relationship(back_populates="hospital")


class HospitalDepartment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Clinical department inside a hospital."""

    __tablename__ = "hospital_departments"
    __table_args__ = (
        UniqueConstraint("hospital_id", "code", name="uq_hospital_departments_hospital_code"),
        Index("ix_hospital_departments_hospital_id", "hospital_id"),
    )

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    floor_or_wing: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_extension: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    hospital: Mapped[Hospital] = relationship(back_populates="departments")
    doctor_affiliations: Mapped[list[HospitalDoctor]] = relationship(back_populates="department")
    staff_members: Mapped[list[HospitalStaffProfile]] = relationship(back_populates="department")
    appointments: Mapped[list[Appointment]] = relationship(back_populates="department")


class HospitalDoctor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Doctor affiliation to a hospital and optional department."""

    __tablename__ = "hospital_doctors"
    __table_args__ = (
        UniqueConstraint("hospital_id", "doctor_id", name="uq_hospital_doctors_hospital_doctor"),
        Index("ix_hospital_doctors_doctor_id", "doctor_id"),
        Index("ix_hospital_doctors_department_id", "department_id"),
    )

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="CASCADE"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctor_profiles.id", ondelete="CASCADE"), nullable=False
    )
    consultation_room: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_primary_facility: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    status: Mapped[AffiliationStatus] = mapped_column(
        pg_enum(AffiliationStatus, "affiliation_status_enum"),
        nullable=False,
        default=AffiliationStatus.ACTIVE,
        server_default=AffiliationStatus.ACTIVE.value,
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    hospital: Mapped[Hospital] = relationship(back_populates="doctor_affiliations")
    department: Mapped[HospitalDepartment | None] = relationship(
        back_populates="doctor_affiliations"
    )
    doctor: Mapped[DoctorProfile] = relationship(back_populates="hospital_affiliations")


class DoctorAvailability(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Doctor recurring weekly or date-specific availability window."""

    __tablename__ = "doctor_availability"
    __table_args__ = (
        CheckConstraint(
            "(day_of_week IS NOT NULL AND specific_date IS NULL) "
            "OR (day_of_week IS NULL AND specific_date IS NOT NULL)",
            name="schedule_day_or_date",
        ),
        CheckConstraint(
            "day_of_week IS NULL OR (day_of_week >= 0 AND day_of_week <= 6)",
            name="valid_day_of_week",
        ),
        CheckConstraint("end_time > start_time", name="valid_availability_time_range"),
        CheckConstraint("slot_duration_minutes > 0", name="positive_slot_duration"),
        Index("ix_doctor_availability_doctor_hospital", "doctor_id", "hospital_id"),
        Index("ix_doctor_availability_specific_date", "specific_date"),
    )

    doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctor_profiles.id", ondelete="CASCADE"), nullable=False
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="CASCADE"), nullable=False
    )
    day_of_week: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    specific_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    slot_duration_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=15, server_default="15"
    )
    consultation_mode: Mapped[ConsultationMode] = mapped_column(
        pg_enum(ConsultationMode, "consultation_mode_enum"),
        nullable=False,
        default=ConsultationMode.IN_PERSON,
        server_default=ConsultationMode.IN_PERSON.value,
    )
    is_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    doctor: Mapped[DoctorProfile] = relationship(back_populates="availability_schedules")
    hospital: Mapped[Hospital] = relationship(back_populates="doctor_availabilities")
    appointment_slots: Mapped[list[AppointmentSlot]] = relationship(
        back_populates="availability"
    )


class Pharmacy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Registered pharmacy facility supporting pickup and/or delivery."""

    __tablename__ = "pharmacies"
    __table_args__ = (
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="valid_pharmacy_latitude",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="valid_pharmacy_longitude",
        ),
        Index("ix_pharmacies_city_status", "city", "status"),
        Index("ix_pharmacies_geo", "latitude", "longitude"),
        Index("ix_pharmacies_is_demo", "is_demo"),
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    license_number: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address_line1: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    latitude: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[float | None] = mapped_column(Numeric(9, 6), nullable=True)
    delivery_supported: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    pickup_supported: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    operating_hours_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[FacilityStatus] = mapped_column(
        pg_enum(FacilityStatus, "facility_status_enum", create_type=False),
        nullable=False,
        default=FacilityStatus.ACTIVE,
        server_default=FacilityStatus.ACTIVE.value,
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    service_areas: Mapped[list[PharmacyServiceArea]] = relationship(
        back_populates="pharmacy", cascade="all, delete-orphan"
    )
    staff_members: Mapped[list[PharmacyStaffProfile]] = relationship(back_populates="pharmacy")
    orders: Mapped[list[PharmacyOrder]] = relationship(back_populates="pharmacy")


class PharmacyServiceArea(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Postal code and radius delivery coverage for a pharmacy."""

    __tablename__ = "pharmacy_service_areas"
    __table_args__ = (
        UniqueConstraint("pharmacy_id", "postal_code", name="uq_pharmacy_service_areas_zip"),
        CheckConstraint("delivery_fee_minor >= 0", name="non_negative_delivery_fee"),
        Index("ix_pharmacy_service_areas_postal_active", "postal_code", "is_active"),
    )

    pharmacy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False
    )
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    delivery_radius_km: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    delivery_fee_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    estimated_delivery_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    pharmacy: Mapped[Pharmacy] = relationship(back_populates="service_areas")
