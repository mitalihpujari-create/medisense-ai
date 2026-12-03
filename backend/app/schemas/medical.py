"""Pydantic schemas for medical reports, triage, consultations, notes, and prescriptions."""

from datetime import date, datetime
import uuid

from pydantic import Field

from app.models.enums import (
    AssessmentStatus,
    ClinicalNoteType,
    ConsultationMode,
    ConsultationStatus,
    EmergencyCardVisibility,
    ExtractionStatus,
    PrescriptionStatus,
    ReportType,
    TimelineEventType,
    TriageUrgency,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class MedicalReportRead(TimestampedSchema):
    patient_id: uuid.UUID
    uploaded_by_user_id: uuid.UUID
    report_type: ReportType
    title: str
    report_date: date | None = None
    issuer_name: str | None = None
    mime_type: str
    file_size_bytes: int | None = None
    extraction_status: ExtractionStatus
    is_sensitive: bool


class ExtractedReportDataRead(TimestampedSchema):
    report_id: uuid.UUID
    structured_payload: dict
    biomarkers_json: dict | None = None
    summary_text: str | None = None
    model_version: str | None = None
    confidence_score: float | None = None
    verified_by_doctor_id: uuid.UUID | None = None
    verified_at: datetime | None = None


class SymptomAssessmentCreate(ORMBaseSchema):
    patient_id: uuid.UUID
    chat_session_id: uuid.UUID | None = None
    chief_complaint: str = Field(max_length=255)
    symptoms_json: list | dict = Field(default_factory=list)
    duration_text: str | None = None
    severity_self_reported: int | None = Field(default=None, ge=1, le=10)
    vitals_json: dict | None = None


class SymptomAssessmentRead(TimestampedSchema):
    patient_id: uuid.UUID
    chat_session_id: uuid.UUID | None = None
    chief_complaint: str
    symptoms_json: list | dict
    duration_text: str | None = None
    severity_self_reported: int | None = None
    vitals_json: dict | None = None
    status: AssessmentStatus


class TriageResultRead(ORMBaseSchema):
    id: uuid.UUID
    assessment_id: uuid.UUID
    patient_id: uuid.UUID
    urgency_level: TriageUrgency
    recommended_specialty: str | None = None
    red_flags_json: list | dict | None = None
    rationale_summary: str
    recommended_actions_json: list | dict | None = None
    disclaimer_acknowledged: bool
    model_version: str | None = None
    created_at: datetime


class ConsultationRead(TimestampedSchema):
    appointment_id: uuid.UUID | None = None
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID | None = None
    consultation_mode: ConsultationMode
    status: ConsultationStatus
    started_at: datetime | None = None
    ended_at: datetime | None = None
    diagnosis_summary: str | None = None
    follow_up_instructions: str | None = None


class ClinicalNoteRead(TimestampedSchema):
    consultation_id: uuid.UUID
    patient_id: uuid.UUID
    author_doctor_id: uuid.UUID
    note_type: ClinicalNoteType
    subjective: str | None = None
    objective: str | None = None
    assessment: str | None = None
    plan: str | None = None
    is_finalized: bool
    finalized_at: datetime | None = None


class PrescriptionItemRead(ORMBaseSchema):
    id: uuid.UUID
    prescription_id: uuid.UUID
    medication_name: str
    dosage_strength: str
    dosage_form: str | None = None
    frequency: str
    duration_days: int | None = None
    quantity: int
    instructions: str | None = None


class PrescriptionRead(TimestampedSchema):
    prescription_number: str
    patient_id: uuid.UUID
    doctor_id: uuid.UUID
    consultation_id: uuid.UUID | None = None
    status: PrescriptionStatus
    issued_at: datetime
    valid_until: date | None = None
    diagnosis_notes: str | None = None
    general_instructions: str | None = None
    items: list[PrescriptionItemRead] = Field(default_factory=list)


class HealthTimelineRead(ORMBaseSchema):
    id: uuid.UUID
    patient_id: uuid.UUID
    event_type: TimelineEventType
    event_time: datetime
    title: str
    summary: str | None = None
    source_table: str
    source_record_id: uuid.UUID
    metadata_json: dict | None = None


class EmergencyHealthCardRead(TimestampedSchema):
    patient_id: uuid.UUID
    card_token: str
    blood_group: str | None = None
    critical_allergies: str | None = None
    chronic_conditions: str | None = None
    current_medications_summary: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    organ_donor: bool | None = None
    visibility_scope: EmergencyCardVisibility
    last_reviewed_at: datetime | None = None
