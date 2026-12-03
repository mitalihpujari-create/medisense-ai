"""Patient medical reports, triage, consultations, clinical notes, prescriptions, timeline, and emergency cards."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    BigInteger,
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
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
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

if TYPE_CHECKING:
    from app.models.appointments import Appointment
    from app.models.assistant import ChatSession
    from app.models.auth import DoctorProfile, PatientProfile, User
    from app.models.facilities import Hospital
    from app.models.pharmacy import PharmacyOrder


class MedicalReport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Metadata for patient-uploaded or facility-issued medical reports."""

    __tablename__ = "medical_reports"
    __table_args__ = (
        CheckConstraint(
            "file_size_bytes IS NULL OR file_size_bytes >= 0",
            name="non_negative_file_size",
        ),
        Index("ix_medical_reports_patient_created", "patient_id", "created_at"),
        Index("ix_medical_reports_extraction_status", "extraction_status"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    uploaded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    report_type: Mapped[ReportType] = mapped_column(
        pg_enum(ReportType, "report_type_enum"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    report_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    issuer_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    sha256_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        pg_enum(ExtractionStatus, "extraction_status_enum"),
        nullable=False,
        default=ExtractionStatus.PENDING,
        server_default=ExtractionStatus.PENDING.value,
    )
    is_sensitive: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    patient: Mapped[PatientProfile] = relationship(back_populates="medical_reports")
    uploaded_by: Mapped[User] = relationship(foreign_keys=[uploaded_by_user_id])
    extracted_data: Mapped[ExtractedReportData | None] = relationship(
        back_populates="report", uselist=False, cascade="all, delete-orphan"
    )


class ExtractedReportData(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Structured biomarker and clinical extraction derived from a medical report."""

    __tablename__ = "extracted_report_data"
    __table_args__ = (
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="valid_confidence_score",
        ),
    )

    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("medical_reports.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    structured_payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    biomarkers_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    summary_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Numeric(4, 3), nullable=True)
    verified_by_doctor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("doctor_profiles.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    report: Mapped[MedicalReport] = relationship(back_populates="extracted_data")
    verified_by_doctor: Mapped[DoctorProfile | None] = relationship(
        foreign_keys=[verified_by_doctor_id]
    )


class SymptomAssessment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Structured symptom intake collected via triage UI or Geeni assistant."""

    __tablename__ = "symptom_assessments"
    __table_args__ = (
        CheckConstraint(
            "severity_self_reported IS NULL OR "
            "(severity_self_reported >= 1 AND severity_self_reported <= 10)",
            name="valid_severity_scale",
        ),
        Index("ix_symptom_assessments_patient_created", "patient_id", "created_at"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    chat_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True
    )
    chief_complaint: Mapped[str] = mapped_column(String(255), nullable=False)
    symptoms_json: Mapped[list | dict] = mapped_column(JSONB, nullable=False, default=list)
    duration_text: Mapped[str | None] = mapped_column(String(120), nullable=True)
    severity_self_reported: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    vitals_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[AssessmentStatus] = mapped_column(
        pg_enum(AssessmentStatus, "assessment_status_enum"),
        nullable=False,
        default=AssessmentStatus.IN_PROGRESS,
        server_default=AssessmentStatus.IN_PROGRESS.value,
    )

    patient: Mapped[PatientProfile] = relationship(back_populates="symptom_assessments")
    chat_session: Mapped[ChatSession | None] = relationship(foreign_keys=[chat_session_id])
    triage_result: Mapped[TriageResult | None] = relationship(
        back_populates="assessment", uselist=False, cascade="all, delete-orphan"
    )


class TriageResult(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Smart triage urgency classification and care routing output."""

    __tablename__ = "triage_results"
    __table_args__ = (
        Index("ix_triage_results_patient_created", "patient_id", "created_at"),
        Index("ix_triage_results_urgency", "urgency_level"),
    )

    assessment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("symptom_assessments.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    urgency_level: Mapped[TriageUrgency] = mapped_column(
        pg_enum(TriageUrgency, "triage_urgency_enum"), nullable=False
    )
    recommended_specialty: Mapped[str | None] = mapped_column(String(120), nullable=True)
    red_flags_json: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)
    rationale_summary: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_actions_json: Mapped[list | dict | None] = mapped_column(JSONB, nullable=True)
    disclaimer_acknowledged: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    assessment: Mapped[SymptomAssessment] = relationship(back_populates="triage_result")
    patient: Mapped[PatientProfile] = relationship(back_populates="triage_results")


class Consultation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Clinical consultation encounter between a patient and doctor."""

    __tablename__ = "consultations"
    __table_args__ = (
        Index("ix_consultations_patient_created", "patient_id", "created_at"),
        Index("ix_consultations_doctor_created", "doctor_id", "created_at"),
    )

    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("appointments.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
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
    hospital_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True
    )
    consultation_mode: Mapped[ConsultationMode] = mapped_column(
        pg_enum(ConsultationMode, "consultation_mode_enum", create_type=False),
        nullable=False,
        default=ConsultationMode.IN_PERSON,
        server_default=ConsultationMode.IN_PERSON.value,
    )
    status: Mapped[ConsultationStatus] = mapped_column(
        pg_enum(ConsultationStatus, "consultation_status_enum"),
        nullable=False,
        default=ConsultationStatus.SCHEDULED,
        server_default=ConsultationStatus.SCHEDULED.value,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diagnosis_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    appointment: Mapped[Appointment | None] = relationship(back_populates="consultation")
    patient: Mapped[PatientProfile] = relationship(back_populates="consultations")
    doctor: Mapped[DoctorProfile] = relationship(back_populates="consultations")
    hospital: Mapped[Hospital | None] = relationship(foreign_keys=[hospital_id])
    clinical_notes: Mapped[list[ClinicalNote]] = relationship(
        back_populates="consultation", cascade="all, delete-orphan"
    )
    prescriptions: Mapped[list[Prescription]] = relationship(back_populates="consultation")


class ClinicalNote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Structured SOAP or progress notes authored by a doctor."""

    __tablename__ = "clinical_notes"
    __table_args__ = (
        Index("ix_clinical_notes_patient_created", "patient_id", "created_at"),
        Index("ix_clinical_notes_consultation_id", "consultation_id"),
    )

    consultation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    author_doctor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    note_type: Mapped[ClinicalNoteType] = mapped_column(
        pg_enum(ClinicalNoteType, "clinical_note_type_enum"),
        nullable=False,
        default=ClinicalNoteType.SOAP,
        server_default=ClinicalNoteType.SOAP.value,
    )
    subjective: Mapped[str | None] = mapped_column(Text, nullable=True)
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessment: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_finalized: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    consultation: Mapped[Consultation] = relationship(back_populates="clinical_notes")
    patient: Mapped[PatientProfile] = relationship(back_populates="clinical_notes")
    author_doctor: Mapped[DoctorProfile] = relationship(back_populates="clinical_notes")


class Prescription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Formal prescription issued by a doctor for a patient."""

    __tablename__ = "prescriptions"
    __table_args__ = (
        Index("ix_prescriptions_patient_created", "patient_id", "created_at"),
        Index("ix_prescriptions_doctor_id", "doctor_id"),
    )

    prescription_number: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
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
    consultation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultations.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[PrescriptionStatus] = mapped_column(
        pg_enum(PrescriptionStatus, "prescription_status_enum"),
        nullable=False,
        default=PrescriptionStatus.ISSUED,
        server_default=PrescriptionStatus.ISSUED.value,
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    diagnosis_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    general_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    patient: Mapped[PatientProfile] = relationship(back_populates="prescriptions")
    doctor: Mapped[DoctorProfile] = relationship(back_populates="prescriptions")
    consultation: Mapped[Consultation | None] = relationship(back_populates="prescriptions")
    items: Mapped[list[PrescriptionItem]] = relationship(
        back_populates="prescription", cascade="all, delete-orphan"
    )
    pharmacy_orders: Mapped[list[PharmacyOrder]] = relationship(back_populates="prescription")


class PrescriptionItem(UUIDPrimaryKeyMixin, Base):
    """Individual prescribed medication line item."""

    __tablename__ = "prescription_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="positive_prescription_quantity"),
        Index("ix_prescription_items_prescription_id", "prescription_id"),
    )

    prescription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prescriptions.id", ondelete="CASCADE"), nullable=False
    )
    medication_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage_strength: Mapped[str] = mapped_column(String(80), nullable=False)
    dosage_form: Mapped[str | None] = mapped_column(String(64), nullable=True)
    frequency: Mapped[str] = mapped_column(String(120), nullable=False)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    prescription: Mapped[Prescription] = relationship(back_populates="items")


class HealthTimeline(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Chronological patient health event summary index."""

    __tablename__ = "health_timeline"
    __table_args__ = (
        Index("ix_health_timeline_patient_event_time", "patient_id", "event_time"),
        Index("ix_health_timeline_source", "source_table", "source_record_id"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patient_profiles.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[TimelineEventType] = mapped_column(
        pg_enum(TimelineEventType, "timeline_event_type_enum"), nullable=False
    )
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_table: Mapped[str] = mapped_column(String(64), nullable=False)
    source_record_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    patient: Mapped[PatientProfile] = relationship(back_populates="health_timeline_events")


class EmergencyHealthCard(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Minimal emergency summary card for urgent/QR-assisted access."""

    __tablename__ = "emergency_health_cards"

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    card_token: Mapped[str] = mapped_column(String(96), nullable=False, unique=True, index=True)
    blood_group: Mapped[str | None] = mapped_column(String(8), nullable=True)
    critical_allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    chronic_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_medications_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    emergency_contact_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    organ_donor: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    visibility_scope: Mapped[EmergencyCardVisibility] = mapped_column(
        pg_enum(EmergencyCardVisibility, "emergency_card_visibility_enum"),
        nullable=False,
        default=EmergencyCardVisibility.PRIVATE,
        server_default=EmergencyCardVisibility.PRIVATE.value,
    )
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    patient: Mapped[PatientProfile] = relationship(back_populates="emergency_health_card")
