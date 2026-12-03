"""Doctor APIs with strict patient authorization and consent enforcement."""

from pathlib import Path

from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import check_doctor_patient_consent, get_current_doctor_profile
from app.core.exceptions import AuthorizationError, NotFoundError, ValidationDomainError
from app.db.session import get_db
from app.models.appointment import Appointment, ConsultationRecord, DoctorNote, FollowUp
from app.models.enums import AppointmentStatus, NotificationType
from app.models.hospital import Department, DoctorAvailabilitySlot, DoctorProfile, Hospital
from app.models.patient import (
    EmergencyCard,
    MedicalHistory,
    MedicalReport,
    PatientProfile,
    SymptomAssessment,
)
from app.models.user import User
from app.schemas.appointment import (
    AppointmentOut,
    AuthorizedPatientOut,
    ConsultationCreate,
    ConsultationOut,
    DoctorNoteCreate,
    DoctorNoteOut,
    FollowUpCreate,
    FollowUpOut,
)
from app.schemas.hospital import (
    DoctorAvailabilityCreate,
    DoctorAvailabilityOut,
    DoctorDiscoveryOut,
    DoctorProfileUpdate,
)
from app.schemas.patient import (
    EmergencyCardOut,
    MedicalHistoryOut,
    MedicalReportOut,
    SymptomAssessmentOut,
)
from app.services.audit_service import log_audit_event
from app.services.notification_service import dispatch_notification

router = APIRouter(prefix="/doctors", tags=["Doctors"])


def _doctor_to_out(db: Session, doctor: DoctorProfile) -> DoctorDiscoveryOut:
    user = db.query(User).filter(User.id == doctor.user_id).first()
    hospital = db.query(Hospital).filter(Hospital.id == doctor.hospital_id).first()
    department = db.query(Department).filter(Department.id == doctor.department_id).first() if doctor.department_id else None
    return DoctorDiscoveryOut(
        id=doctor.id,
        user_id=doctor.user_id,
        full_name=user.full_name if user else "Doctor",
        hospital_id=doctor.hospital_id,
        hospital_name=hospital.name if hospital else None,
        department_id=doctor.department_id,
        department_name=department.name if department else None,
        specialization=doctor.specialization,
        registration_number=doctor.registration_number,
        qualification=doctor.qualification,
        experience_years=doctor.experience_years,
        consultation_fee=doctor.consultation_fee,
        bio=doctor.bio,
        is_verified=doctor.is_verified,
    )


def _require_doctor_patient_access(db: Session, *, doctor: DoctorProfile, patient_id: str) -> None:
    """Enforce active consent before releasing protected patient medical records."""
    grant = check_doctor_patient_consent(db, doctor=doctor, patient_id=patient_id)
    if grant is None:
        log_audit_event(
            db,
            action="doctor.patient_records_denied",
            resource_type="patient_profile",
            resource_id=patient_id,
            actor_user_id=doctor.user_id,
            actor_role="doctor",
            outcome="denied",
            details={"reason": "missing_active_consent"},
        )
        db.commit()
        raise AuthorizationError("Active patient consent is required to access protected medical records.")


@router.get("/me/profile", response_model=DoctorDiscoveryOut)
def get_my_doctor_profile(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> DoctorDiscoveryOut:
    return _doctor_to_out(db, doctor)


@router.put("/me/profile", response_model=DoctorDiscoveryOut)
def update_my_doctor_profile(
    payload: DoctorProfileUpdate,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> DoctorDiscoveryOut:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(doctor, field, value)
    db.commit()
    db.refresh(doctor)
    return _doctor_to_out(db, doctor)


@router.get("/me/availability", response_model=list[DoctorAvailabilityOut])
def list_my_availability(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[DoctorAvailabilityOut]:
    slots = (
        db.query(DoctorAvailabilitySlot)
        .filter(DoctorAvailabilitySlot.doctor_id == doctor.id)
        .order_by(DoctorAvailabilitySlot.start_time.asc())
        .all()
    )
    return [DoctorAvailabilityOut.model_validate(s) for s in slots]


@router.post("/me/availability", response_model=DoctorAvailabilityOut, status_code=status.HTTP_201_CREATED)
def create_availability_slot(
    payload: DoctorAvailabilityCreate,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> DoctorAvailabilityOut:
    if payload.end_time <= payload.start_time:
        raise ValidationDomainError("Slot end_time must be after start_time.")

    overlapping = (
        db.query(DoctorAvailabilitySlot)
        .filter(
            DoctorAvailabilitySlot.doctor_id == doctor.id,
            DoctorAvailabilitySlot.start_time < payload.end_time,
            DoctorAvailabilitySlot.end_time > payload.start_time,
        )
        .first()
    )
    if overlapping is not None:
        raise ValidationDomainError("New availability slot overlaps an existing slot.")

    slot = DoctorAvailabilitySlot(
        doctor_id=doctor.id,
        hospital_id=doctor.hospital_id,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return DoctorAvailabilityOut.model_validate(slot)


@router.delete("/me/availability/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_availability_slot(
    slot_id: str,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> None:
    slot = (
        db.query(DoctorAvailabilitySlot)
        .filter(DoctorAvailabilitySlot.id == slot_id, DoctorAvailabilitySlot.doctor_id == doctor.id)
        .first()
    )
    if slot is None:
        raise NotFoundError("Availability slot not found.")
    if slot.is_booked:
        raise ValidationDomainError("Cannot delete an already booked availability slot.")
    db.delete(slot)
    db.commit()


@router.get("/me/appointments", response_model=list[AppointmentOut])
def list_my_appointments(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[AppointmentOut]:
    appts = (
        db.query(Appointment)
        .filter(Appointment.doctor_id == doctor.id)
        .order_by(Appointment.scheduled_start.asc())
        .all()
    )
    return [AppointmentOut.model_validate(a) for a in appts]


@router.get("/me/patients", response_model=list[AuthorizedPatientOut])
def list_authorized_patients(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[AuthorizedPatientOut]:
    """List only patients who booked with this doctor or granted active consent."""
    appts = db.query(Appointment).filter(Appointment.doctor_id == doctor.id).all()
    patient_last_appt: dict[str, object] = {}
    for appt in appts:
        prev = patient_last_appt.get(appt.patient_id)
        if prev is None or appt.scheduled_start > prev:
            patient_last_appt[appt.patient_id] = appt.scheduled_start

    all_patients = db.query(PatientProfile).all()
    authorized: list[AuthorizedPatientOut] = []
    for pat in all_patients:
        grant = check_doctor_patient_consent(db, doctor=doctor, patient_id=pat.id)
        has_appt = pat.id in patient_last_appt
        if not grant and not has_appt:
            continue
        user = db.query(User).filter(User.id == pat.user_id).first()
        authorized.append(
            AuthorizedPatientOut(
                patient_id=pat.id,
                user_id=pat.user_id,
                full_name=user.full_name if user else "Patient",
                blood_group=pat.blood_group if grant else None,
                has_active_consent=grant is not None,
                consent_scope=grant.scope if grant else None,
                last_appointment_at=patient_last_appt.get(pat.id),  # type: ignore[arg-type]
            )
        )
    return authorized


@router.get("/me/consents/verify/{patient_id}")
def verify_patient_consent(
    patient_id: str,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> dict:
    grant = check_doctor_patient_consent(db, doctor=doctor, patient_id=patient_id)
    return {
        "patient_id": patient_id,
        "doctor_id": doctor.id,
        "authorized": grant is not None,
        "scope": grant.scope if grant else None,
        "expires_at": grant.expires_at.isoformat() if grant and grant.expires_at else None,
    }


@router.get("/me/patients/{patient_id}/records")
def get_authorized_patient_records(
    patient_id: str,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> dict:
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if patient is None:
        raise NotFoundError("Patient profile not found.")
    _require_doctor_patient_access(db, doctor=doctor, patient_id=patient_id)

    histories = db.query(MedicalHistory).filter(MedicalHistory.patient_id == patient_id).all()
    reports = db.query(MedicalReport).filter(MedicalReport.patient_id == patient_id).all()
    assessments = db.query(SymptomAssessment).filter(SymptomAssessment.patient_id == patient_id).all()
    emergency_card = db.query(EmergencyCard).filter(EmergencyCard.patient_id == patient_id).first()

    log_audit_event(
        db,
        action="doctor.patient_records_accessed",
        resource_type="patient_profile",
        resource_id=patient_id,
        actor_user_id=doctor.user_id,
        actor_role="doctor",
    )
    db.commit()

    return {
        "patient_id": patient_id,
        "medical_history": [MedicalHistoryOut.model_validate(h) for h in histories],
        "medical_reports": [
            MedicalReportOut(
                id=r.id,
                patient_id=r.patient_id,
                title=r.title,
                report_type=r.report_type,
                summary=r.summary,
                original_filename=r.original_filename,
                content_type=r.content_type,
                has_file=bool(r.file_path),
                reported_at=r.reported_at,
                created_at=r.created_at,
            )
            for r in reports
        ],
        "symptom_assessments": [SymptomAssessmentOut.model_validate(a) for a in assessments],
        "emergency_card": EmergencyCardOut.model_validate(emergency_card) if emergency_card else None,
    }


@router.get("/me/patients/{patient_id}/reports/{report_id}/download")
def download_authorized_patient_report(
    patient_id: str,
    report_id: str,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> FileResponse:
    _require_doctor_patient_access(db, doctor=doctor, patient_id=patient_id)
    report = (
        db.query(MedicalReport)
        .filter(MedicalReport.id == report_id, MedicalReport.patient_id == patient_id)
        .first()
    )
    if report is None:
        raise NotFoundError("Medical report not found.")
    if not report.file_path or not Path(report.file_path).is_file():
        raise NotFoundError("No file attached to this report.")
    return FileResponse(
        path=report.file_path,
        media_type=report.content_type or "application/octet-stream",
        filename=report.original_filename or Path(report.file_path).name,
    )


@router.post("/me/consultations", response_model=ConsultationOut, status_code=status.HTTP_201_CREATED)
def create_consultation(
    payload: ConsultationCreate,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> ConsultationOut:
    appointment = (
        db.query(Appointment)
        .filter(Appointment.id == payload.appointment_id, Appointment.doctor_id == doctor.id)
        .first()
    )
    if appointment is None:
        raise NotFoundError("Appointment not found for this doctor.")
    if appointment.status not in {AppointmentStatus.CONFIRMED.value, AppointmentStatus.CHECKED_IN.value}:
        raise ValidationDomainError("Consultations can only be recorded for confirmed or checked-in appointments.")
    if appointment.consultation is not None:
        raise ValidationDomainError("A consultation record already exists for this appointment.")

    consultation = ConsultationRecord(
        appointment_id=appointment.id,
        patient_id=appointment.patient_id,
        doctor_id=doctor.id,
        chief_complaint=payload.chief_complaint,
        diagnosis=payload.diagnosis,
        clinical_summary=payload.clinical_summary,
        prescriptions=payload.prescriptions,
        vitals=payload.vitals,
    )
    appointment.status = AppointmentStatus.COMPLETED.value
    db.add(consultation)
    log_audit_event(
        db,
        action="doctor.consultation_created",
        resource_type="consultation_record",
        resource_id=consultation.id,
        actor_user_id=doctor.user_id,
        actor_role="doctor",
        details={"appointment_id": appointment.id},
    )
    db.commit()
    db.refresh(consultation)
    return ConsultationOut.model_validate(consultation)


@router.get("/me/consultations", response_model=list[ConsultationOut])
def list_my_consultations(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[ConsultationOut]:
    rows = (
        db.query(ConsultationRecord)
        .filter(ConsultationRecord.doctor_id == doctor.id)
        .order_by(ConsultationRecord.created_at.desc())
        .all()
    )
    return [ConsultationOut.model_validate(r) for r in rows]


@router.post("/me/follow-ups", response_model=FollowUpOut, status_code=status.HTTP_201_CREATED)
def create_follow_up(
    payload: FollowUpCreate,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> FollowUpOut:
    patient = db.query(PatientProfile).filter(PatientProfile.id == payload.patient_id).first()
    if patient is None:
        raise NotFoundError("Patient not found.")

    has_appt = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id, Appointment.doctor_id == doctor.id)
        .first()
        is not None
    )
    if not has_appt and check_doctor_patient_consent(db, doctor=doctor, patient_id=patient.id) is None:
        raise AuthorizationError("Doctor is not authorized to schedule follow-ups for this patient.")

    follow_up = FollowUp(
        consultation_id=payload.consultation_id,
        appointment_id=payload.appointment_id,
        patient_id=patient.id,
        doctor_id=doctor.id,
        due_date=payload.due_date,
        instructions=payload.instructions,
    )
    db.add(follow_up)
    dispatch_notification(
        db,
        user_id=patient.user_id,
        notification_type=NotificationType.FOLLOW_UP_REMINDER,
        title="Follow-Up Scheduled",
        message=f"Follow-up scheduled for {payload.due_date.isoformat()}: {payload.instructions[:120]}",
        related_entity_type="follow_up",
        related_entity_id=follow_up.id,
    )
    db.commit()
    db.refresh(follow_up)
    return FollowUpOut.model_validate(follow_up)


@router.get("/me/follow-ups", response_model=list[FollowUpOut])
def list_my_follow_ups(
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[FollowUpOut]:
    rows = db.query(FollowUp).filter(FollowUp.doctor_id == doctor.id).order_by(FollowUp.due_date.asc()).all()
    return [FollowUpOut.model_validate(r) for r in rows]


@router.post("/me/notes", response_model=DoctorNoteOut, status_code=status.HTTP_201_CREATED)
def create_doctor_note(
    payload: DoctorNoteCreate,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> DoctorNoteOut:
    patient = db.query(PatientProfile).filter(PatientProfile.id == payload.patient_id).first()
    if patient is None:
        raise NotFoundError("Patient not found.")

    has_appt = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id, Appointment.doctor_id == doctor.id)
        .first()
        is not None
    )
    if not has_appt and check_doctor_patient_consent(db, doctor=doctor, patient_id=patient.id) is None:
        raise AuthorizationError("Doctor is not authorized to add notes for this patient.")

    note = DoctorNote(
        patient_id=patient.id,
        doctor_id=doctor.id,
        appointment_id=payload.appointment_id,
        title=payload.title,
        content=payload.content,
        is_private=payload.is_private,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return DoctorNoteOut.model_validate(note)


@router.get("/me/notes", response_model=list[DoctorNoteOut])
def list_my_doctor_notes(
    patient_id: str | None = None,
    doctor: DoctorProfile = Depends(get_current_doctor_profile),
    db: Session = Depends(get_db),
) -> list[DoctorNoteOut]:
    query = db.query(DoctorNote).filter(DoctorNote.doctor_id == doctor.id)
    if patient_id:
        query = query.filter(DoctorNote.patient_id == patient_id)
    rows = query.order_by(DoctorNote.created_at.desc()).all()
    return [DoctorNoteOut.model_validate(r) for r in rows]
