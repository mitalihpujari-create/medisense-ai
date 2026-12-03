"""Patient-facing APIs strictly isolated to the authenticated patient's own records."""

from datetime import datetime, timezone
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_patient_profile, get_current_user
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.db.session import get_db
from app.models.appointment import Appointment, ConsultationRecord, FollowUp
from app.models.enums import AppointmentStatus, ConsentStatus
from app.models.hospital import DoctorProfile, Hospital
from app.models.patient import (
    ConsentGrant,
    EmergencyCard,
    MedicalHistory,
    MedicalReport,
    PatientProfile,
    SymptomAssessment,
)
from app.models.system import Feedback, Notification
from app.models.user import User
from app.schemas.patient import (
    ConsentGrantCreate,
    ConsentGrantOut,
    EmergencyCardOut,
    EmergencyCardUpdate,
    HealthTimelineEvent,
    MedicalHistoryCreate,
    MedicalHistoryOut,
    MedicalReportOut,
    PatientDashboardOut,
    PatientProfileOut,
    PatientProfileUpdate,
    SymptomAssessmentCreate,
    SymptomAssessmentOut,
)
from app.schemas.system import FeedbackCreate, FeedbackOut, NotificationOut
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/patients", tags=["Patients"])

ALLOWED_REPORT_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "text/plain",
    "application/json",
}


def _to_report_out(report: MedicalReport) -> MedicalReportOut:
    return MedicalReportOut(
        id=report.id,
        patient_id=report.patient_id,
        title=report.title,
        report_type=report.report_type,
        summary=report.summary,
        original_filename=report.original_filename,
        content_type=report.content_type,
        has_file=bool(report.file_path),
        reported_at=report.reported_at,
        created_at=report.created_at,
    )


def _build_patient_timeline(db: Session, patient_id: str) -> list[HealthTimelineEvent]:
    events: list[HealthTimelineEvent] = []

    for appt in db.query(Appointment).filter(Appointment.patient_id == patient_id).all():
        events.append(
            HealthTimelineEvent(
                event_id=appt.id,
                event_type="appointment",
                title=f"Appointment {appt.reference_code}",
                summary=appt.reason or f"Status: {appt.status}",
                occurred_at=appt.scheduled_start,
                metadata={"status": appt.status, "hospital_id": appt.hospital_id, "doctor_id": appt.doctor_id},
            )
        )
    for cons in db.query(ConsultationRecord).filter(ConsultationRecord.patient_id == patient_id).all():
        events.append(
            HealthTimelineEvent(
                event_id=cons.id,
                event_type="consultation",
                title=f"Consultation: {cons.chief_complaint[:60]}",
                summary=cons.diagnosis or cons.clinical_summary,
                occurred_at=cons.created_at,
                metadata={"doctor_id": cons.doctor_id, "appointment_id": cons.appointment_id},
            )
        )
    for rep in db.query(MedicalReport).filter(MedicalReport.patient_id == patient_id).all():
        events.append(
            HealthTimelineEvent(
                event_id=rep.id,
                event_type="medical_report",
                title=rep.title,
                summary=rep.summary or rep.report_type,
                occurred_at=rep.reported_at,
                metadata={"report_type": rep.report_type},
            )
        )
    for sym in db.query(SymptomAssessment).filter(SymptomAssessment.patient_id == patient_id).all():
        events.append(
            HealthTimelineEvent(
                event_id=sym.id,
                event_type="symptom_assessment",
                title=f"Triage: {sym.triage_level}",
                summary=sym.ai_summary or ", ".join(sym.symptoms),
                occurred_at=sym.assessed_at,
                metadata={"recommended_department": sym.recommended_department},
            )
        )
    for hist in db.query(MedicalHistory).filter(MedicalHistory.patient_id == patient_id).all():
        events.append(
            HealthTimelineEvent(
                event_id=hist.id,
                event_type="medical_history",
                title=f"Condition: {hist.condition_name}",
                summary=hist.notes,
                occurred_at=hist.created_at,
                metadata={"status": hist.status},
            )
        )

    events.sort(
        key=lambda e: e.occurred_at.replace(tzinfo=timezone.utc) if e.occurred_at.tzinfo is None else e.occurred_at,
        reverse=True,
    )
    return events


@router.get("/me/profile", response_model=PatientProfileOut)
def get_my_profile(profile: PatientProfile = Depends(get_current_patient_profile)) -> PatientProfileOut:
    return PatientProfileOut.model_validate(profile)


@router.put("/me/profile", response_model=PatientProfileOut)
def update_my_profile(
    payload: PatientProfileUpdate,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PatientProfileOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return PatientProfileOut.model_validate(profile)


@router.get("/me/dashboard", response_model=PatientDashboardOut)
def get_my_dashboard(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PatientDashboardOut:
    upcoming_appts = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == profile.id,
            Appointment.status.in_([AppointmentStatus.PENDING.value, AppointmentStatus.CONFIRMED.value]),
        )
        .count()
    )
    active_consents = (
        db.query(ConsentGrant)
        .filter(ConsentGrant.patient_id == profile.id, ConsentGrant.status == ConsentStatus.ACTIVE.value)
        .count()
    )
    unread_notifs = (
        db.query(Notification)
        .filter(Notification.user_id == profile.user_id, Notification.is_read.is_(False))
        .count()
    )
    reports_count = db.query(MedicalReport).filter(MedicalReport.patient_id == profile.id).count()
    follow_ups_count = (
        db.query(FollowUp).filter(FollowUp.patient_id == profile.id, FollowUp.status == "scheduled").count()
    )
    timeline = _build_patient_timeline(db, profile.id)[:10]

    return PatientDashboardOut(
        profile=PatientProfileOut.model_validate(profile),
        upcoming_appointments_count=upcoming_appts,
        active_consents_count=active_consents,
        unread_notifications_count=unread_notifs,
        recent_reports_count=reports_count,
        pending_follow_ups_count=follow_ups_count,
        recent_timeline=timeline,
    )


@router.get("/me/medical-history", response_model=list[MedicalHistoryOut])
def list_my_medical_history(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[MedicalHistoryOut]:
    rows = (
        db.query(MedicalHistory)
        .filter(MedicalHistory.patient_id == profile.id)
        .order_by(MedicalHistory.created_at.desc())
        .all()
    )
    return [MedicalHistoryOut.model_validate(r) for r in rows]


@router.post("/me/medical-history", response_model=MedicalHistoryOut, status_code=status.HTTP_201_CREATED)
def add_my_medical_history(
    payload: MedicalHistoryCreate,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> MedicalHistoryOut:
    entry = MedicalHistory(
        patient_id=profile.id,
        condition_name=payload.condition_name,
        diagnosis_date=payload.diagnosis_date,
        status=payload.status,
        notes=payload.notes,
        recorded_by_user_id=profile.user_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return MedicalHistoryOut.model_validate(entry)


@router.get("/me/reports", response_model=list[MedicalReportOut])
def list_my_reports(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[MedicalReportOut]:
    rows = (
        db.query(MedicalReport)
        .filter(MedicalReport.patient_id == profile.id)
        .order_by(MedicalReport.reported_at.desc())
        .all()
    )
    return [_to_report_out(r) for r in rows]


@router.post("/me/reports", response_model=MedicalReportOut, status_code=status.HTTP_201_CREATED)
async def upload_my_report(
    title: str = Form(..., min_length=2, max_length=200),
    report_type: str = Form(..., min_length=2, max_length=80),
    summary: str | None = Form(default=None, max_length=4000),
    file: UploadFile | None = File(default=None),
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> MedicalReportOut:
    saved_path: str | None = None
    orig_name: str | None = None
    content_type: str | None = None

    if file is not None and file.filename:
        content_type = file.content_type or "application/octet-stream"
        if content_type not in ALLOWED_REPORT_CONTENT_TYPES:
            raise ValidationDomainError(f"Unsupported report file type '{content_type}'.")
        raw = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(raw) > max_bytes:
            raise ValidationDomainError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")

        upload_root = Path(settings.UPLOAD_DIR) / profile.id
        upload_root.mkdir(parents=True, exist_ok=True)
        suffix = Path(file.filename).suffix[:12]
        safe_filename = f"{uuid.uuid4()}{suffix}"
        target_path = upload_root / safe_filename
        target_path.write_bytes(raw)
        saved_path = str(target_path)
        orig_name = Path(file.filename).name[:255]

    report = MedicalReport(
        patient_id=profile.id,
        title=title,
        report_type=report_type,
        summary=summary,
        file_path=saved_path,
        original_filename=orig_name,
        content_type=content_type,
        uploaded_by_user_id=profile.user_id,
    )
    db.add(report)
    log_audit_event(
        db,
        action="patient.report_uploaded",
        resource_type="medical_report",
        resource_id=report.id,
        actor_user_id=profile.user_id,
        actor_role="patient",
    )
    db.commit()
    db.refresh(report)
    return _to_report_out(report)


@router.get("/me/reports/{report_id}/download")
def download_my_report(
    report_id: str,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> FileResponse:
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.patient_id == profile.id)
        .first()
    )
    if report is None:
        raise NotFoundError("Medical report not found.")
    if not report.file_path or not Path(report.file_path).is_file():
        raise NotFoundError("No downloadable file is attached to this report.")
    return FileResponse(
        path=report.file_path,
        media_type=report.content_type or "application/octet-stream",
        filename=report.original_filename or Path(report.file_path).name,
    )


@router.get("/me/timeline", response_model=list[HealthTimelineEvent])
def get_my_timeline(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[HealthTimelineEvent]:
    return _build_patient_timeline(db, profile.id)


@router.get("/me/emergency-card", response_model=EmergencyCardOut)
def get_my_emergency_card(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> EmergencyCardOut:
    card = db.query(EmergencyCard).filter(EmergencyCard.patient_id == profile.id).first()
    if card is None:
        card = EmergencyCard(
            patient_id=profile.id,
            blood_group=profile.blood_group,
            critical_allergies=list(profile.allergies or []),
            chronic_conditions=list(profile.chronic_conditions or []),
            emergency_contact_name=profile.emergency_contact_name,
            emergency_contact_phone=profile.emergency_contact_phone,
        )
        db.add(card)
        db.commit()
        db.refresh(card)
    return EmergencyCardOut.model_validate(card)


@router.put("/me/emergency-card", response_model=EmergencyCardOut)
def update_my_emergency_card(
    payload: EmergencyCardUpdate,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> EmergencyCardOut:
    card = db.query(EmergencyCard).filter(EmergencyCard.patient_id == profile.id).first()
    if card is None:
        card = EmergencyCard(patient_id=profile.id)
        db.add(card)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(card, field, value)
    db.commit()
    db.refresh(card)
    return EmergencyCardOut.model_validate(card)


@router.get("/me/consents", response_model=list[ConsentGrantOut])
def list_my_consents(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[ConsentGrantOut]:
    rows = (
        db.query(ConsentGrant)
        .filter(ConsentGrant.patient_id == profile.id)
        .order_by(ConsentGrant.granted_at.desc())
        .all()
    )
    return [ConsentGrantOut.model_validate(r) for r in rows]


@router.post("/me/consents", response_model=ConsentGrantOut, status_code=status.HTTP_201_CREATED)
def grant_consent(
    payload: ConsentGrantCreate,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> ConsentGrantOut:
    if not payload.doctor_id and not payload.hospital_id:
        raise ValidationDomainError("Either doctor_id or hospital_id must be specified.")
    if payload.doctor_id and db.query(DoctorProfile).filter(DoctorProfile.id == payload.doctor_id).first() is None:
        raise NotFoundError("Doctor not found.")
    if payload.hospital_id and db.query(Hospital).filter(Hospital.id == payload.hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")

    grant = ConsentGrant(
        patient_id=profile.id,
        doctor_id=payload.doctor_id,
        hospital_id=payload.hospital_id,
        scope=payload.scope,
        status=ConsentStatus.ACTIVE.value,
        expires_at=payload.expires_at,
        notes=payload.notes,
    )
    db.add(grant)
    log_audit_event(
        db,
        action="consent.granted",
        resource_type="consent_grant",
        resource_id=grant.id,
        actor_user_id=profile.user_id,
        actor_role="patient",
        details={"doctor_id": payload.doctor_id, "hospital_id": payload.hospital_id, "scope": payload.scope},
    )
    db.commit()
    db.refresh(grant)
    return ConsentGrantOut.model_validate(grant)


@router.post("/me/consents/{consent_id}/revoke", response_model=ConsentGrantOut)
def revoke_consent(
    consent_id: str,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> ConsentGrantOut:
    grant = (
        db.query(ConsentGrant)
        .filter(ConsentGrant.id == consent_id, ConsentGrant.patient_id == profile.id)
        .first()
    )
    if grant is None:
        raise NotFoundError("Consent grant not found.")
    grant.status = ConsentStatus.REVOKED.value
    grant.revoked_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        action="consent.revoked",
        resource_type="consent_grant",
        resource_id=grant.id,
        actor_user_id=profile.user_id,
        actor_role="patient",
    )
    db.commit()
    db.refresh(grant)
    return ConsentGrantOut.model_validate(grant)


@router.get("/me/symptom-assessments", response_model=list[SymptomAssessmentOut])
def list_my_symptom_assessments(
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[SymptomAssessmentOut]:
    rows = (
        db.query(SymptomAssessment)
        .filter(SymptomAssessment.patient_id == profile.id)
        .order_by(SymptomAssessment.assessed_at.desc())
        .all()
    )
    return [SymptomAssessmentOut.model_validate(r) for r in rows]


@router.post("/me/symptom-assessments", response_model=SymptomAssessmentOut, status_code=status.HTTP_201_CREATED)
def record_symptom_assessment(
    payload: SymptomAssessmentCreate,
    profile: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> SymptomAssessmentOut:
    assessment = SymptomAssessment(
        patient_id=profile.id,
        symptoms=payload.symptoms,
        severity=payload.severity,
        triage_level=payload.triage_level,
        recommended_department=payload.recommended_department,
        ai_summary=payload.ai_summary,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return SymptomAssessmentOut.model_validate(assessment)


@router.get("/me/notifications", response_model=list[NotificationOut])
def list_my_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationOut]:
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@router.post("/me/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationOut:
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if notif is None:
        raise NotFoundError("Notification not found.")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)


@router.post("/me/feedback", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedbackOut:
    feedback = Feedback(
        user_id=current_user.id,
        hospital_id=payload.hospital_id,
        doctor_id=payload.doctor_id,
        rating=payload.rating,
        category=payload.category,
        comment=payload.comment,
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return FeedbackOut.model_validate(feedback)
