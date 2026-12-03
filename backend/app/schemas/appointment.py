"""Appointment, consultation, follow-up, doctor note, and QR schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import Field

from app.models.enums import AppointmentStatus, PaymentMode, QRPurpose
from app.schemas.common import BaseSchema


class AppointmentCreateRequest(BaseSchema):
    hospital_id: str
    doctor_id: str
    department_id: str | None = None
    slot_id: str
    payment_mode: PaymentMode = PaymentMode.ONLINE
    reason: str | None = Field(default=None, max_length=1000)


class AppointmentConfirmRequest(BaseSchema):
    payment_mode: PaymentMode | None = None
    payment_reference_code: str | None = None


class AppointmentRescheduleRequest(BaseSchema):
    new_slot_id: str
    reason: str | None = Field(default=None, max_length=500)


class AppointmentCancelRequest(BaseSchema):
    reason: str | None = Field(default=None, max_length=500)


class AppointmentOut(BaseSchema):
    id: str
    reference_code: str
    patient_id: str
    hospital_id: str
    department_id: str | None = None
    doctor_id: str
    slot_id: str
    scheduled_start: datetime
    scheduled_end: datetime
    status: AppointmentStatus
    payment_mode: PaymentMode
    consultation_fee: Decimal
    reason: str | None = None
    checked_in_at: datetime | None = None
    cancelled_at: datetime | None = None
    cancellation_reason: str | None = None
    rescheduled_from_id: str | None = None
    created_at: datetime


class QRTokenOut(BaseSchema):
    purpose: QRPurpose
    reference_code: str
    qr_token: str
    qr_image_data_uri: str
    expires_at: datetime


class QRVerifyRequest(BaseSchema):
    qr_token: str = Field(min_length=10)
    mark_checked_in: bool = False


class QRVerifyResponse(BaseSchema):
    valid: bool
    purpose: QRPurpose
    reference_code: str
    appointment_id: str | None = None
    payment_id: str | None = None
    status: str
    expires_at: datetime


class ConsultationCreate(BaseSchema):
    appointment_id: str
    chief_complaint: str = Field(min_length=2, max_length=2000)
    diagnosis: str | None = Field(default=None, max_length=2000)
    clinical_summary: str | None = Field(default=None, max_length=4000)
    prescriptions: list[dict[str, Any]] = Field(default_factory=list)
    vitals: dict[str, Any] = Field(default_factory=dict)


class ConsultationOut(BaseSchema):
    id: str
    appointment_id: str
    patient_id: str
    doctor_id: str
    chief_complaint: str
    diagnosis: str | None = None
    clinical_summary: str | None = None
    prescriptions: list[dict[str, Any]]
    vitals: dict[str, Any]
    created_at: datetime


class FollowUpCreate(BaseSchema):
    patient_id: str
    consultation_id: str | None = None
    appointment_id: str | None = None
    due_date: date
    instructions: str = Field(min_length=2, max_length=2000)


class FollowUpOut(BaseSchema):
    id: str
    consultation_id: str | None = None
    appointment_id: str | None = None
    patient_id: str
    doctor_id: str
    due_date: date
    instructions: str
    status: str
    created_at: datetime


class DoctorNoteCreate(BaseSchema):
    patient_id: str
    appointment_id: str | None = None
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=2, max_length=4000)
    is_private: bool = False


class DoctorNoteOut(BaseSchema):
    id: str
    patient_id: str
    doctor_id: str
    appointment_id: str | None = None
    title: str
    content: str
    is_private: bool
    created_at: datetime


class AuthorizedPatientOut(BaseSchema):
    patient_id: str
    user_id: str
    full_name: str
    blood_group: str | None = None
    has_active_consent: bool
    consent_scope: str | None = None
    last_appointment_at: datetime | None = None
