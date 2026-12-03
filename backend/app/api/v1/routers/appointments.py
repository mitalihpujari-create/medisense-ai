"""Appointment booking, confirmation, cancellation, rescheduling, QR, and check-in APIs."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_hospital_staff,
    get_current_patient_profile,
    get_current_user,
    require_roles,
)
from app.core.exceptions import AuthorizationError, NotFoundError
from app.db.session import get_db
from app.models.appointment import Appointment
from app.models.enums import QRPurpose, UserRole
from app.models.hospital import DoctorProfile, HospitalStaff
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.appointment import (
    AppointmentCancelRequest,
    AppointmentConfirmRequest,
    AppointmentCreateRequest,
    AppointmentOut,
    AppointmentRescheduleRequest,
    QRTokenOut,
    QRVerifyRequest,
    QRVerifyResponse,
)
from app.services.appointment_service import (
    cancel_appointment,
    check_in_appointment,
    confirm_appointment,
    create_pending_appointment,
    reschedule_appointment,
)
from app.services.qr_service import get_qr_target_status, issue_qr_reference, validate_qr_reference

router = APIRouter(prefix="/appointments", tags=["Appointments"])


def _get_appointment_or_404(db: Session, appointment_id: str) -> Appointment:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if appt is None:
        raise NotFoundError("Appointment not found.")
    return appt


def _assert_appointment_manage_access(db: Session, *, user: User, appt: Appointment) -> None:
    if user.role == UserRole.ADMIN.value:
        return
    if user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        if pat and pat.id == appt.patient_id:
            return
    if user.role == UserRole.RECEPTIONIST.value:
        staff = db.query(HospitalStaff).filter(HospitalStaff.user_id == user.id, HospitalStaff.is_active.is_(True)).first()
        if staff and staff.hospital_id == appt.hospital_id:
            return
    if user.role == UserRole.DOCTOR.value:
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        if doc and doc.id == appt.doctor_id:
            return
    raise AuthorizationError("You are not authorized to access or modify this appointment.")


@router.post("/", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def book_pending_appointment(
    payload: AppointmentCreateRequest,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = create_pending_appointment(
        db,
        patient=patient,
        hospital_id=payload.hospital_id,
        doctor_id=payload.doctor_id,
        department_id=payload.department_id,
        slot_id=payload.slot_id,
        payment_mode=payload.payment_mode,
        reason=payload.reason,
        actor_user_id=patient.user_id,
    )
    return AppointmentOut.model_validate(appt)


@router.get("/", response_model=list[AppointmentOut])
def list_my_appointments(
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> list[AppointmentOut]:
    rows = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient.id)
        .order_by(Appointment.scheduled_start.desc())
        .all()
    )
    return [AppointmentOut.model_validate(r) for r in rows]


@router.get("/{appointment_id}", response_model=AppointmentOut)
def get_appointment_details(
    appointment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = _get_appointment_or_404(db, appointment_id)
    _assert_appointment_manage_access(db, user=current_user, appt=appt)
    return AppointmentOut.model_validate(appt)


@router.post("/{appointment_id}/confirm", response_model=AppointmentOut)
def confirm_pending_appointment(
    appointment_id: str,
    payload: AppointmentConfirmRequest | None = None,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = _get_appointment_or_404(db, appointment_id)
    _assert_appointment_manage_access(db, user=current_user, appt=appt)
    confirmed = confirm_appointment(
        db,
        appointment=appt,
        payment_mode_override=payload.payment_mode if payload else None,
        actor_user_id=current_user.id,
    )
    return AppointmentOut.model_validate(confirmed)


@router.post("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel_existing_appointment(
    appointment_id: str,
    payload: AppointmentCancelRequest | None = None,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = _get_appointment_or_404(db, appointment_id)
    _assert_appointment_manage_access(db, user=current_user, appt=appt)
    cancelled = cancel_appointment(
        db,
        appointment=appt,
        reason=payload.reason if payload else None,
        actor_user_id=current_user.id,
    )
    return AppointmentOut.model_validate(cancelled)


@router.post("/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule_existing_appointment(
    appointment_id: str,
    payload: AppointmentRescheduleRequest,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = _get_appointment_or_404(db, appointment_id)
    _assert_appointment_manage_access(db, user=current_user, appt=appt)
    replacement = reschedule_appointment(
        db,
        appointment=appt,
        new_slot_id=payload.new_slot_id,
        reason=payload.reason,
        actor_user_id=current_user.id,
    )
    return AppointmentOut.model_validate(replacement)


@router.get("/{appointment_id}/qr", response_model=QRTokenOut)
def get_appointment_qr(
    appointment_id: str,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> QRTokenOut:
    appt = _get_appointment_or_404(db, appointment_id)
    if appt.patient_id != patient.id:
        raise AuthorizationError("You can only generate QR codes for your own appointments.")

    record, token, data_uri = issue_qr_reference(
        db,
        purpose=QRPurpose.APPOINTMENT,
        reference_id=appt.id,
        reference_code=appt.reference_code,
        appointment_id=appt.id,
    )
    db.commit()
    return QRTokenOut(
        purpose=QRPurpose.APPOINTMENT,
        reference_code=appt.reference_code,
        qr_token=token,
        qr_image_data_uri=data_uri,
        expires_at=record.expires_at,
    )


@router.post("/verify-qr", response_model=QRVerifyResponse)
def verify_appointment_qr(
    payload: QRVerifyRequest,
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> QRVerifyResponse:
    qr_record, token_payload = validate_qr_reference(
        db,
        qr_token=payload.qr_token,
        expected_purpose=QRPurpose.APPOINTMENT,
        consume=payload.mark_checked_in,
    )
    appt = _get_appointment_or_404(db, qr_record.appointment_id or "")
    if staff is not None and appt.hospital_id != staff.hospital_id:
        raise AuthorizationError("Staff can only verify appointment QRs for their assigned hospital.")

    if payload.mark_checked_in:
        check_in_appointment(db, appointment=appt, staff_user_id=current_user.id)
    else:
        db.commit()

    return QRVerifyResponse(
        valid=True,
        purpose=QRPurpose.APPOINTMENT,
        reference_code=token_payload["ref_code"],
        appointment_id=appt.id,
        status=get_qr_target_status(db, qr_record),
        expires_at=qr_record.expires_at,
    )


@router.post("/{appointment_id}/check-in", response_model=AppointmentOut)
def staff_check_in_appointment(
    appointment_id: str,
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = _get_appointment_or_404(db, appointment_id)
    if staff is not None and appt.hospital_id != staff.hospital_id:
        raise AuthorizationError("Staff can only check in appointments for their assigned hospital.")
    updated = check_in_appointment(db, appointment=appt, staff_user_id=current_user.id)
    return AppointmentOut.model_validate(updated)
