"""Authentication, roles, and user profile SQLAlchemy models."""

from __future__ import annotations

from datetime import date, datetime, timezone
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
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    AccountStatus,
    DoctorVerificationStatus,
    HospitalStaffRole,
    PharmacyStaffRole,
)

if TYPE_CHECKING:
    from app.models.appointments import Appointment
    from app.models.assistant import ChatSession
    from app.models.facilities import Hospital, HospitalDepartment, HospitalDoctor, DoctorAvailability, Pharmacy
    from app.models.medical import (
        ClinicalNote,
        Consultation,
        EmergencyHealthCard,
        HealthTimeline,
        MedicalReport,
        Prescription,
        SymptomAssessment,
        TriageResult,
    )
    from app.models.notifications import Feedback, Notification, NotificationPreference, Reminder
    from app.models.payments import PaymentMethod, PaymentTransaction
    from app.models.pharmacy import PharmacyOrder, PrescriptionReviewRecord
    from app.models.privacy import AccessAuditLog, ConsentGrant


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Core platform user account shared across all roles."""

    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_account_status", "account_status"),
        Index("ix_users_created_at", "created_at"),
    )

    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    account_status: Mapped[AccountStatus] = mapped_column(
        pg_enum(AccountStatus, "account_status_enum"),
        nullable=False,
        default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE.value,
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    role_assignments: Mapped[list[UserRole]] = relationship(
        back_populates="user",
        foreign_keys="UserRole.user_id",
        cascade="all, delete-orphan",
    )
    patient_profile: Mapped[PatientProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    doctor_profile: Mapped[DoctorProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    hospital_staff_profile: Mapped[HospitalStaffProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    pharmacy_staff_profile: Mapped[PharmacyStaffProfile | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    payment_methods: Mapped[list[PaymentMethod]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    payment_transactions: Mapped[list[PaymentTransaction]] = relationship(
        back_populates="user"
    )
    notifications: Mapped[list[Notification]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notification_preference: Mapped[NotificationPreference | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    reminders: Mapped[list[Reminder]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    chat_sessions: Mapped[list[ChatSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    feedback_entries: Mapped[list[Feedback]] = relationship(back_populates="user")


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Role catalog for RBAC authorization."""

    __tablename__ = "roles"

    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    user_assignments: Mapped[list[UserRole]] = relationship(back_populates="role")


class UserRole(UUIDPrimaryKeyMixin, Base):
    """Many-to-many role assignment for users with audit metadata."""

    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_role"),
        Index("ix_user_roles_user_id", "user_id"),
        Index("ix_user_roles_role_id", "role_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(
        back_populates="role_assignments", foreign_keys=[user_id]
    )
    role: Mapped[Role] = relationship(back_populates="user_assignments")
    assigned_by_user: Mapped[User | None] = relationship(foreign_keys=[assigned_by])


class PatientProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Patient demographic and clinical baseline profile."""

    __tablename__ = "patient_profiles"
    __table_args__ = (
        CheckConstraint(
            "height_cm IS NULL OR (height_cm > 0 AND height_cm < 300)",
            name="valid_height_cm",
        ),
        CheckConstraint(
            "weight_kg IS NULL OR (weight_kg > 0 AND weight_kg < 500)",
            name="valid_weight_kg",
        ),
        Index("ix_patient_profiles_city", "city"),
        Index("ix_patient_profiles_is_demo", "is_demo"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    sex_at_birth: Mapped[str | None] = mapped_column(String(32), nullable=True)
    blood_group: Mapped[str | None] = mapped_column(String(8), nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Numeric(5, 2), nullable=True)
    preferred_language: Mapped[str] = mapped_column(
        String(16), nullable=False, default="en", server_default="en"
    )
    address_line: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    country: Mapped[str | None] = mapped_column(String(80), nullable=True)
    emergency_contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    allergies_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    chronic_conditions_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    user: Mapped[User] = relationship(back_populates="patient_profile")
    medical_reports: Mapped[list[MedicalReport]] = relationship(back_populates="patient")
    symptom_assessments: Mapped[list[SymptomAssessment]] = relationship(back_populates="patient")
    triage_results: Mapped[list[TriageResult]] = relationship(back_populates="patient")
    consultations: Mapped[list[Consultation]] = relationship(back_populates="patient")
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(back_populates="patient")
    prescriptions: Mapped[list[Prescription]] = relationship(back_populates="patient")
    health_timeline_events: Mapped[list[HealthTimeline]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )
    emergency_health_card: Mapped[EmergencyHealthCard | None] = relationship(
        back_populates="patient", uselist=False, cascade="all, delete-orphan"
    )
    appointments: Mapped[list[Appointment]] = relationship(back_populates="patient")
    pharmacy_orders: Mapped[list[PharmacyOrder]] = relationship(back_populates="patient")
    consent_grants: Mapped[list[ConsentGrant]] = relationship(back_populates="patient")
    audit_logs: Mapped[list[AccessAuditLog]] = relationship(back_populates="patient")


class DoctorProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Doctor credentials, specialty, and verification metadata."""

    __tablename__ = "doctor_profiles"
    __table_args__ = (
        CheckConstraint(
            "years_of_experience >= 0", name="non_negative_experience"
        ),
        CheckConstraint(
            "consultation_fee_minor >= 0", name="non_negative_consultation_fee"
        ),
        Index("ix_doctor_profiles_specialization", "specialization"),
        Index("ix_doctor_profiles_verification_status", "verification_status"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    medical_license_number: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    specialization: Mapped[str] = mapped_column(String(120), nullable=False)
    sub_specialization: Mapped[str | None] = mapped_column(String(120), nullable=True)
    qualifications: Mapped[str | None] = mapped_column(String(255), nullable=True)
    years_of_experience: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    consultation_fee_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )
    verification_status: Mapped[DoctorVerificationStatus] = mapped_column(
        pg_enum(DoctorVerificationStatus, "doctor_verification_status_enum"),
        nullable=False,
        default=DoctorVerificationStatus.PENDING,
        server_default=DoctorVerificationStatus.PENDING.value,
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    user: Mapped[User] = relationship(back_populates="doctor_profile")
    hospital_affiliations: Mapped[list[HospitalDoctor]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )
    availability_schedules: Mapped[list[DoctorAvailability]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )
    appointments: Mapped[list[Appointment]] = relationship(back_populates="doctor")
    consultations: Mapped[list[Consultation]] = relationship(back_populates="doctor")
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(back_populates="author_doctor")
    prescriptions: Mapped[list[Prescription]] = relationship(back_populates="doctor")


class HospitalStaffProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Hospital receptionist, nurse, coordinator, or admin staff profile."""

    __tablename__ = "hospital_staff_profiles"
    __table_args__ = (
        Index("ix_hospital_staff_hospital_id", "hospital_id"),
        Index("ix_hospital_staff_role", "staff_role"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    staff_role: Mapped[HospitalStaffRole] = mapped_column(
        pg_enum(HospitalStaffRole, "hospital_staff_role_enum"),
        nullable=False,
    )
    employee_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    shift_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    user: Mapped[User] = relationship(back_populates="hospital_staff_profile")
    hospital: Mapped[Hospital] = relationship(back_populates="staff_members")
    department: Mapped[HospitalDepartment | None] = relationship(back_populates="staff_members")


class PharmacyStaffProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Pharmacist, pharmacy technician, or pharmacy admin profile."""

    __tablename__ = "pharmacy_staff_profiles"
    __table_args__ = (
        Index("ix_pharmacy_staff_pharmacy_id", "pharmacy_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    pharmacy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacies.id", ondelete="RESTRICT"), nullable=False
    )
    license_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    staff_role: Mapped[PharmacyStaffRole] = mapped_column(
        pg_enum(PharmacyStaffRole, "pharmacy_staff_role_enum"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    user: Mapped[User] = relationship(back_populates="pharmacy_staff_profile")
    pharmacy: Mapped[Pharmacy] = relationship(back_populates="staff_members")
    prescription_reviews: Mapped[list[PrescriptionReviewRecord]] = relationship(
        back_populates="reviewer_staff"
    )
