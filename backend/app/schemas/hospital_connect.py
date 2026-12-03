"""Receptionist and Hospital Connect (AI receptionist integration) schemas."""

from datetime import datetime
from typing import Any

from pydantic import Field

from app.models.enums import AppointmentStatus, EnquiryStatus, PaymentMode, QueueStatus
from app.schemas.common import BaseSchema


class EnquiryCreate(BaseSchema):
    hospital_id: str
    patient_id: str | None = None
    channel: str = Field(default="ai_receptionist", max_length=40)
    category: str = Field(min_length=2, max_length=80)
    subject: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=2, max_length=4000)


class EnquiryUpdate(BaseSchema):
    status: EnquiryStatus
    assigned_staff_id: str | None = None
    resolution_notes: str | None = Field(default=None, max_length=2000)


class EnquiryOut(BaseSchema):
    id: str
    reference_code: str
    hospital_id: str
    patient_id: str | None = None
    channel: str
    category: str
    subject: str
    message: str
    status: EnquiryStatus
    assigned_staff_id: str | None = None
    resolution_notes: str | None = None
    created_at: datetime
    updated_at: datetime


class QueueTicketCreate(BaseSchema):
    hospital_id: str
    department_id: str | None = None
    appointment_id: str | None = None
    patient_id: str | None = None
    priority: str = Field(default="normal", pattern="^(normal|urgent|emergency)$")


class QueueTicketUpdate(BaseSchema):
    status: QueueStatus


class QueueTicketOut(BaseSchema):
    id: str
    hospital_id: str
    department_id: str | None = None
    appointment_id: str | None = None
    patient_id: str | None = None
    token_number: int
    priority: str
    status: QueueStatus
    called_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class StaffHandoffCreate(BaseSchema):
    hospital_id: str
    enquiry_id: str | None = None
    patient_id: str | None = None
    requested_by_module: str = Field(default="ai_receptionist", max_length=60)
    reason: str = Field(min_length=2, max_length=200)
    transcript_summary: str | None = Field(default=None, max_length=4000)


class StaffHandoffUpdate(BaseSchema):
    status: str = Field(pattern="^(accepted|resolved|cancelled)$")


class StaffHandoffOut(BaseSchema):
    id: str
    hospital_id: str
    enquiry_id: str | None = None
    patient_id: str | None = None
    requested_by_module: str
    reason: str
    transcript_summary: str | None = None
    status: str
    accepted_by_user_id: str | None = None
    accepted_at: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime


class ConnectBookingRequestCreate(BaseSchema):
    patient_id: str
    hospital_id: str
    doctor_id: str
    department_id: str | None = None
    slot_id: str
    payment_mode: PaymentMode = PaymentMode.PAY_AT_HOSPITAL
    reason: str | None = Field(default=None, max_length=1000)


class ConnectAppointmentLookupOut(BaseSchema):
    appointment_id: str
    reference_code: str
    hospital_id: str
    doctor_id: str
    patient_id: str
    scheduled_start: datetime
    scheduled_end: datetime
    status: AppointmentStatus
    payment_mode: PaymentMode
    checked_in_at: datetime | None = None


class HospitalOperationalInfoOut(BaseSchema):
    hospital_id: str
    name: str
    code: str
    address: str | None = None
    phone: str | None = None
    opening_hours: dict[str, Any] | None = None
    bed_capacity: int | None = None
    available_beds: int | None = None
    emergency_services: bool | None = None
    active_departments_count: int
    active_doctors_count: int
    waiting_queue_count: int
