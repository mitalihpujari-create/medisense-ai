"""Patient profile, medical history, reports, consent, emergency card, and dashboard schemas."""

from datetime import date, datetime
from typing import Any

from pydantic import Field

from app.models.enums import ConsentStatus
from app.schemas.common import BaseSchema


class PatientProfileOut(BaseSchema):
    id: str
    user_id: str
    date_of_birth: date | None = None
    gender: str | None = None
    blood_group: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    allergies: list[str] = Field(default_factory=list)
    chronic_conditions: list[str] = Field(default_factory=list)
    updated_at: datetime


class PatientProfileUpdate(BaseSchema):
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=32)
    blood_group: str | None = Field(default=None, max_length=16)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)
    allergies: list[str] | None = None
    chronic_conditions: list[str] | None = None


class MedicalHistoryCreate(BaseSchema):
    condition_name: str = Field(min_length=2, max_length=200)
    diagnosis_date: date | None = None
    status: str = Field(default="active", max_length=50)
    notes: str | None = Field(default=None, max_length=2000)


class MedicalHistoryOut(BaseSchema):
    id: str
    patient_id: str
    condition_name: str
    diagnosis_date: date | None = None
    status: str
    notes: str | None = None
    recorded_by_user_id: str | None = None
    created_at: datetime


class MedicalReportOut(BaseSchema):
    id: str
    patient_id: str
    title: str
    report_type: str
    summary: str | None = None
    original_filename: str | None = None
    content_type: str | None = None
    has_file: bool = False
    reported_at: datetime
    created_at: datetime


class SymptomAssessmentCreate(BaseSchema):
    symptoms: list[str] = Field(min_length=1)
    severity: str | None = Field(default=None, max_length=40)
    triage_level: str = Field(min_length=2, max_length=40)
    recommended_department: str | None = Field(default=None, max_length=120)
    ai_summary: str | None = Field(default=None, max_length=4000)


class SymptomAssessmentOut(BaseSchema):
    id: str
    patient_id: str
    symptoms: list[str]
    severity: str | None = None
    triage_level: str
    recommended_department: str | None = None
    ai_summary: str | None = None
    assessed_at: datetime


class ConsentGrantCreate(BaseSchema):
    doctor_id: str | None = None
    hospital_id: str | None = None
    scope: str = Field(default="medical_records", max_length=80)
    expires_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=500)


class ConsentGrantOut(BaseSchema):
    id: str
    patient_id: str
    doctor_id: str | None = None
    hospital_id: str | None = None
    scope: str
    status: ConsentStatus
    granted_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    notes: str | None = None


class EmergencyCardUpdate(BaseSchema):
    blood_group: str | None = Field(default=None, max_length=16)
    critical_allergies: list[str] | None = None
    active_medications: list[str] | None = None
    chronic_conditions: list[str] | None = None
    emergency_contact_name: str | None = Field(default=None, max_length=150)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)
    organ_donor: bool | None = None
    notes: str | None = Field(default=None, max_length=1000)


class EmergencyCardOut(BaseSchema):
    id: str
    patient_id: str
    blood_group: str | None = None
    critical_allergies: list[str]
    active_medications: list[str]
    chronic_conditions: list[str]
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    organ_donor: bool
    notes: str | None = None
    updated_at: datetime


class HealthTimelineEvent(BaseSchema):
    event_id: str
    event_type: str
    title: str
    summary: str | None = None
    occurred_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)


class PatientDashboardOut(BaseSchema):
    profile: PatientProfileOut
    upcoming_appointments_count: int
    active_consents_count: int
    unread_notifications_count: int
    recent_reports_count: int
    pending_follow_ups_count: int
    recent_timeline: list[HealthTimelineEvent]
