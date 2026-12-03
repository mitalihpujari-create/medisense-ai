"""Appointment slots, bookings, status history, check-ins, and queue entries."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    AppointmentStatus,
    CheckInMethod,
    ConsultationMode,
    QueuePriority,
    QueueStatus,
    SlotStatus,
)

if TYPE_CHECKING:
    from app.models.auth import DoctorProfile, PatientProfile, User
    from app.models.facilities import (
        DoctorAvailability,
        Hospital,
        HospitalDepartment,
    )
    from app.models.medical import Consultation, TriageResult
    from app.models.payments import PaymentTransaction


class AppointmentSlot(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Materialized bookable appointment slot derived from doctor availability."""

    __tablename__ = "appointment_slots"
    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "hospital_id",
            "slot_start",
            name="uq_appointment_slots_doctor_hospital_start",
        ),
        CheckConstraint("slot_end > slot_start", name="valid_slot_time_range"),
        Index(
            "ix_appointment_slots_open_lookup",
            "doctor_id",
            "hospital_id",
            "slot_start",
            postgresql_where=text("status = 'open'"),
        ),
        Index("ix_appointment_slots_status", "status"),
    )

    doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctor_profiles.id", ondelete="CASCADE"), nullable=False
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="CASCADE"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    availability_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("doctor_availability.id", ondelete="SET NULL"),
        nullable=True,
    )
    slot_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    slot_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consultation_mode: Mapped[ConsultationMode] = mapped_column(
        pg_enum(ConsultationMode, "consultation_mode_enum", create_type=False),
        nullable=False,
        default=ConsultationMode.IN_PERSON,
        server_default=ConsultationMode.IN_PERSON.value,
    )
    status: Mapped[SlotStatus] = mapped_column(
        pg_enum(SlotStatus, "slot_status_enum"),
        nullable=False,
        default=SlotStatus.OPEN,
        server_default=SlotStatus.OPEN.value,
    )

    doctor: Mapped[DoctorProfile] = relationship(foreign_keys=[doctor_id])
    hospital: Mapped[Hospital] = relationship(back_populates="appointment_slots")
    department: Mapped[HospitalDepartment | None] = relationship(foreign_keys=[department_id])
    availability: Mapped[DoctorAvailability | None] = relationship(
        back_populates="appointment_slots"
    )
    appointment: Mapped[Appointment | None] = relationship(
        back_populates="slot", uselist=False
    )


class Appointment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Patient appointment booking supporting scheduling, rescheduling, and check-in."""

    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("scheduled_end > scheduled_start", name="valid_appointment_time_range"),
        Index("ix_appointments_patient_start", "patient_id", "scheduled_start"),
        Index("ix_appointments_doctor_start", "doctor_id", "scheduled_start"),
        Index("ix_appointments_hospital_status_start", "hospital_id", "status", "scheduled_start"),
    )

    booking_reference: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    slot_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("appointment_slots.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    triage_result_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("triage_results.id", ondelete="SET NULL"),
        nullable=True,
    )
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consultation_mode: Mapped[ConsultationMode] = mapped_column(
        pg_enum(ConsultationMode, "consultation_mode_enum", create_type=False),
        nullable=False,
        default=ConsultationMode.IN_PERSON,
        server_default=ConsultationMode.IN_PERSON.value,
    )
    reason_for_visit: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[AppointmentStatus] = mapped_column(
        pg_enum(AppointmentStatus, "appointment_status_enum"),
        nullable=False,
        default=AppointmentStatus.PENDING,
        server_default=AppointmentStatus.PENDING.value,
    )
    rescheduled_from_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("appointments.id", ondelete="SET NULL"),
        nullable=True,
    )
    cancelled_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    patient: Mapped[PatientProfile] = relationship(back_populates="appointments")
    doctor: Mapped[DoctorProfile] = relationship(back_populates="appointments")
    hospital: Mapped[Hospital] = relationship(back_populates="appointments")
    department: Mapped[HospitalDepartment | None] = relationship(back_populates="appointments")
    slot: Mapped[AppointmentSlot | None] = relationship(back_populates="appointment")
    triage_result: Mapped[TriageResult | None] = relationship(foreign_keys=[triage_result_id])
    rescheduled_from: Mapped[Appointment | None] = relationship(
        remote_side="Appointment.id", foreign_keys=[rescheduled_from_id]
    )
    cancelled_by_user: Mapped[User | None] = relationship(foreign_keys=[cancelled_by_user_id])
    status_history: Mapped[list[AppointmentStatusHistory]] = relationship(
        back_populates="appointment", cascade="all, delete-orphan"
    )
    check_in_record: Mapped[CheckInRecord | None] = relationship(
        back_populates="appointment", uselist=False, cascade="all, delete-orphan"
    )
    queue_entry: Mapped[QueueEntry | None] = relationship(
        back_populates="appointment", uselist=False
    )
    consultation: Mapped[Consultation | None] = relationship(
        back_populates="appointment", uselist=False
    )
    payment_transactions: Mapped[list[PaymentTransaction]] = relationship(
        back_populates="appointment"
    )


class AppointmentStatusHistory(UUIDPrimaryKeyMixin, Base):
    """Immutable audit trail of appointment status transitions."""

    __tablename__ = "appointment_status_history"
    __table_args__ = (
        Index("ix_appointment_status_history_appt_changed", "appointment_id", "changed_at"),
    )

    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    appointment: Mapped[Appointment] = relationship(back_populates="status_history")
    changed_by_user: Mapped[User | None] = relationship(foreign_keys=[changed_by_user_id])


class CheckInRecord(UUIDPrimaryKeyMixin, Base):
    """Patient arrival check-in record at reception, kiosk, or mobile."""

    __tablename__ = "check_in_records"
    __table_args__ = (
        Index("ix_check_in_records_hospital_time", "hospital_id", "checked_in_at"),
    )

    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("appointments.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    checked_in_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    check_in_method: Mapped[CheckInMethod] = mapped_column(
        pg_enum(CheckInMethod, "check_in_method_enum"), nullable=False
    )
    checked_in_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    vitals_snapshot_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    appointment: Mapped[Appointment] = relationship(back_populates="check_in_record")
    patient: Mapped[PatientProfile] = relationship(foreign_keys=[patient_id])
    hospital: Mapped[Hospital] = relationship(foreign_keys=[hospital_id])
    checked_in_by: Mapped[User | None] = relationship(foreign_keys=[checked_in_by_user_id])
    queue_entry: Mapped[QueueEntry | None] = relationship(
        back_populates="check_in_record", uselist=False
    )


class QueueEntry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Hospital waiting-room queue token entry."""

    __tablename__ = "queue_entries"
    __table_args__ = (
        UniqueConstraint(
            "hospital_id",
            "queue_date",
            "token_number",
            name="uq_queue_entries_hospital_date_token",
        ),
        CheckConstraint("token_number > 0", name="positive_token_number"),
        Index("ix_queue_entries_hospital_date_status", "hospital_id", "queue_date", "status"),
    )

    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("appointments.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    check_in_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("check_in_records.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    doctor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctor_profiles.id", ondelete="SET NULL"), nullable=True
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    queue_date: Mapped[date] = mapped_column(Date, nullable=False)
    token_number: Mapped[int] = mapped_column(Integer, nullable=False)
    priority_level: Mapped[QueuePriority] = mapped_column(
        pg_enum(QueuePriority, "queue_priority_enum"),
        nullable=False,
        default=QueuePriority.STANDARD,
        server_default=QueuePriority.STANDARD.value,
    )
    status: Mapped[QueueStatus] = mapped_column(
        pg_enum(QueueStatus, "queue_status_enum"),
        nullable=False,
        default=QueueStatus.WAITING,
        server_default=QueueStatus.WAITING.value,
    )
    called_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    appointment: Mapped[Appointment | None] = relationship(back_populates="queue_entry")
    check_in_record: Mapped[CheckInRecord | None] = relationship(back_populates="queue_entry")
    hospital: Mapped[Hospital] = relationship(back_populates="queue_entries")
    department: Mapped[HospitalDepartment | None] = relationship(foreign_keys=[department_id])
    doctor: Mapped[DoctorProfile | None] = relationship(foreign_keys=[doctor_id])
    patient: Mapped[PatientProfile] = relationship(foreign_keys=[patient_id])
