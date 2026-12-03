"""Pydantic schemas for appointments, slots, check-ins, and queues."""

from datetime import date, datetime
import uuid

from app.models.enums import (
    AppointmentStatus,
    CheckInMethod,
    ConsultationMode,
    QueuePriority,
    QueueStatus,
    SlotStatus,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class AppointmentSlotRead(TimestampedSchema):
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    availability_id: uuid.UUID | None = None
    slot_start: datetime
    slot_end: datetime
    consultation_mode: ConsultationMode
    status: SlotStatus


class AppointmentCreate(ORMBaseSchema):
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    slot_id: uuid.UUID | None = None
    triage_result_id: uuid.UUID | None = None
    scheduled_start: datetime
    scheduled_end: datetime
    consultation_mode: ConsultationMode = ConsultationMode.IN_PERSON
    reason_for_visit: str | None = None


class AppointmentRead(TimestampedSchema):
    booking_reference: str
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    slot_id: uuid.UUID | None = None
    triage_result_id: uuid.UUID | None = None
    scheduled_start: datetime
    scheduled_end: datetime
    consultation_mode: ConsultationMode
    reason_for_visit: str | None = None
    status: AppointmentStatus
    rescheduled_from_id: uuid.UUID | None = None
    cancellation_reason: str | None = None


class CheckInRecordRead(ORMBaseSchema):
    id: uuid.UUID
    appointment_id: uuid.UUID
    patient_id: uuid.UUID
    hospital_id: uuid.UUID
    check_in_method: CheckInMethod
    checked_in_at: datetime
    vitals_snapshot_json: dict | None = None
    notes: str | None = None


class QueueEntryRead(TimestampedSchema):
    appointment_id: uuid.UUID | None = None
    check_in_id: uuid.UUID | None = None
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    doctor_id: uuid.UUID | None = None
    patient_id: uuid.UUID
    queue_date: date
    token_number: int
    priority_level: QueuePriority
    status: QueueStatus
    called_at: datetime | None = None
    completed_at: datetime | None = None
