"""Receptionist and Hospital Connect APIs (for hospital staff & AI receptionist integration)."""

from datetime import datetime, timezone
import secrets

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_current_hospital_staff,
    get_current_user,
    require_roles,
)
from app.core.exceptions import AuthorizationError, NotFoundError
from app.db.session import get_db
from app.models.appointment import Appointment, FollowUp
from app.models.enums import EnquiryStatus, QueueStatus, UserRole
from app.models.hospital import Department, DoctorProfile, Hospital, HospitalStaff
from app.models.hospital_connect import Enquiry, QueueTicket, StaffHandoff
from app.models.patient import MedicalReport, PatientProfile
from app.models.payment import PaymentTransaction
from app.models.user import User
from app.schemas.appointment import AppointmentOut
from app.schemas.hospital_connect import (
    ConnectAppointmentLookupOut,
    ConnectBookingRequestCreate,
    EnquiryCreate,
    EnquiryOut,
    EnquiryUpdate,
    HospitalOperationalInfoOut,
    QueueTicketCreate,
    QueueTicketOut,
    QueueTicketUpdate,
    StaffHandoffCreate,
    StaffHandoffOut,
    StaffHandoffUpdate,
)
from app.services.appointment_service import check_in_appointment, create_pending_appointment
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/hospital-connect", tags=["Hospital Connect & Receptionist"])


def _assert_staff_hospital_scope(staff: HospitalStaff | None, hospital_id: str) -> None:
    if staff is not None and staff.hospital_id != hospital_id:
        raise AuthorizationError("Receptionist access is restricted to their assigned hospital.")


@router.get("/hospitals/{hospital_id}/operational-info", response_model=HospitalOperationalInfoOut)
def get_hospital_operational_info(hospital_id: str, db: Session = Depends(get_db)) -> HospitalOperationalInfoOut:
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id, Hospital.is_active.is_(True)).first()
    if hospital is None:
        raise NotFoundError("Hospital not found.")

    dept_count = (
        db.query(Department)
        .filter(Department.hospital_id == hospital.id, Department.is_active.is_(True))
        .count()
    )
    doc_count = db.query(DoctorProfile).filter(DoctorProfile.hospital_id == hospital.id).count()
    waiting_count = (
        db.query(QueueTicket)
        .filter(QueueTicket.hospital_id == hospital.id, QueueTicket.status == QueueStatus.WAITING.value)
        .count()
    )
    return HospitalOperationalInfoOut(
        hospital_id=hospital.id,
        name=hospital.name,
        code=hospital.code,
        address=hospital.address,
        phone=hospital.phone,
        opening_hours=hospital.opening_hours,
        bed_capacity=hospital.bed_capacity,
        available_beds=hospital.available_beds,
        emergency_services=hospital.emergency_services,
        active_departments_count=dept_count,
        active_doctors_count=doc_count,
        waiting_queue_count=waiting_count,
    )


@router.get("/appointments/lookup", response_model=list[ConnectAppointmentLookupOut])
def lookup_appointments(
    reference_code: str | None = None,
    patient_id: str | None = None,
    hospital_id: str | None = None,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> list[ConnectAppointmentLookupOut]:
    query = db.query(Appointment)
    if staff is not None:
        query = query.filter(Appointment.hospital_id == staff.hospital_id)
    elif hospital_id:
        query = query.filter(Appointment.hospital_id == hospital_id)

    if reference_code:
        query = query.filter(Appointment.reference_code == reference_code.upper())
    if patient_id:
        query = query.filter(Appointment.patient_id == patient_id)

    rows = query.order_by(Appointment.scheduled_start.asc()).limit(50).all()
    return [
        ConnectAppointmentLookupOut(
            appointment_id=a.id,
            reference_code=a.reference_code,
            hospital_id=a.hospital_id,
            doctor_id=a.doctor_id,
            patient_id=a.patient_id,
            scheduled_start=a.scheduled_start,
            scheduled_end=a.scheduled_end,
            status=a.status,  # type: ignore[arg-type]
            payment_mode=a.payment_mode,  # type: ignore[arg-type]
            checked_in_at=a.checked_in_at,
        )
        for a in rows
    ]


@router.post("/booking-requests", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def create_connect_booking_request(
    payload: ConnectBookingRequestCreate,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    patient = db.query(PatientProfile).filter(PatientProfile.id == payload.patient_id).first()
    if patient is None:
        raise NotFoundError("Patient profile not found.")
    if current_user.role == UserRole.PATIENT.value and patient.user_id != current_user.id:
        raise AuthorizationError("Patients can only create booking requests for themselves.")
    if current_user.role == UserRole.RECEPTIONIST.value:
        staff_rec = db.query(HospitalStaff).filter(HospitalStaff.user_id == current_user.id).first()
        _assert_staff_hospital_scope(staff_rec, payload.hospital_id)

    appt = create_pending_appointment(
        db,
        patient=patient,
        hospital_id=payload.hospital_id,
        doctor_id=payload.doctor_id,
        department_id=payload.department_id,
        slot_id=payload.slot_id,
        payment_mode=payload.payment_mode,
        reason=payload.reason,
        actor_user_id=current_user.id,
    )
    return AppointmentOut.model_validate(appt)


@router.post("/appointments/{appointment_id}/check-in", response_model=AppointmentOut)
def connect_check_in(
    appointment_id: str,
    issue_queue_ticket: bool = True,
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> AppointmentOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if appt is None:
        raise NotFoundError("Appointment not found.")
    _assert_staff_hospital_scope(staff, appt.hospital_id)
    updated = check_in_appointment(db, appointment=appt, staff_user_id=current_user.id)

    if issue_queue_ticket:
        existing_ticket = db.query(QueueTicket).filter(QueueTicket.appointment_id == updated.id).first()
        if existing_ticket is None:
            current_max = db.query(QueueTicket).filter(QueueTicket.hospital_id == updated.hospital_id).count()
            db.add(
                QueueTicket(
                    hospital_id=updated.hospital_id,
                    department_id=updated.department_id,
                    appointment_id=updated.id,
                    patient_id=updated.patient_id,
                    token_number=current_max + 1,
                    priority="normal",
                    status=QueueStatus.WAITING.value,
                )
            )
            db.commit()
    return AppointmentOut.model_validate(updated)


@router.post("/enquiries", response_model=EnquiryOut, status_code=status.HTTP_201_CREATED)
def create_enquiry(
    payload: EnquiryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EnquiryOut:
    if db.query(Hospital).filter(Hospital.id == payload.hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")

    patient_id = payload.patient_id
    if current_user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        patient_id = pat.id if pat else None

    enquiry = Enquiry(
        reference_code=f"ENQ-{secrets.token_hex(4).upper()}",
        hospital_id=payload.hospital_id,
        patient_id=patient_id,
        created_by_user_id=current_user.id,
        channel=payload.channel,
        category=payload.category,
        subject=payload.subject,
        message=payload.message,
        status=EnquiryStatus.OPEN.value,
    )
    db.add(enquiry)
    db.commit()
    db.refresh(enquiry)
    return EnquiryOut.model_validate(enquiry)


@router.get("/enquiries", response_model=list[EnquiryOut])
def list_enquiries(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EnquiryOut]:
    query = db.query(Enquiry)
    if current_user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not pat:
            return []
        query = query.filter(Enquiry.patient_id == pat.id)
    elif current_user.role == UserRole.RECEPTIONIST.value:
        staff = db.query(HospitalStaff).filter(HospitalStaff.user_id == current_user.id).first()
        if not staff:
            return []
        query = query.filter(Enquiry.hospital_id == staff.hospital_id)
    elif current_user.role != UserRole.ADMIN.value:
        raise AuthorizationError("Insufficient permissions to list hospital enquiries.")

    rows = query.order_by(Enquiry.created_at.desc()).all()
    return [EnquiryOut.model_validate(r) for r in rows]


@router.patch("/enquiries/{enquiry_id}", response_model=EnquiryOut)
def update_enquiry(
    enquiry_id: str,
    payload: EnquiryUpdate,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> EnquiryOut:
    enquiry = db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()
    if enquiry is None:
        raise NotFoundError("Enquiry not found.")
    _assert_staff_hospital_scope(staff, enquiry.hospital_id)

    enquiry.status = payload.status.value
    if payload.assigned_staff_id is not None:
        enquiry.assigned_staff_id = payload.assigned_staff_id
    if payload.resolution_notes is not None:
        enquiry.resolution_notes = payload.resolution_notes
    db.commit()
    db.refresh(enquiry)
    return EnquiryOut.model_validate(enquiry)


@router.post("/queue", response_model=QueueTicketOut, status_code=status.HTTP_201_CREATED)
def issue_queue_ticket(
    payload: QueueTicketCreate,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> QueueTicketOut:
    _assert_staff_hospital_scope(staff, payload.hospital_id)
    next_token = db.query(QueueTicket).filter(QueueTicket.hospital_id == payload.hospital_id).count() + 1
    ticket = QueueTicket(
        hospital_id=payload.hospital_id,
        department_id=payload.department_id,
        appointment_id=payload.appointment_id,
        patient_id=payload.patient_id,
        token_number=next_token,
        priority=payload.priority,
        status=QueueStatus.WAITING.value,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return QueueTicketOut.model_validate(ticket)


@router.get("/queue", response_model=list[QueueTicketOut])
def list_queue_tickets(
    hospital_id: str | None = None,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> list[QueueTicketOut]:
    query = db.query(QueueTicket)
    if staff is not None:
        query = query.filter(QueueTicket.hospital_id == staff.hospital_id)
    elif hospital_id:
        query = query.filter(QueueTicket.hospital_id == hospital_id)
    rows = query.order_by(QueueTicket.token_number.asc()).all()
    return [QueueTicketOut.model_validate(r) for r in rows]


@router.patch("/queue/{ticket_id}", response_model=QueueTicketOut)
def update_queue_ticket(
    ticket_id: str,
    payload: QueueTicketUpdate,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> QueueTicketOut:
    ticket = db.query(QueueTicket).filter(QueueTicket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Queue ticket not found.")
    _assert_staff_hospital_scope(staff, ticket.hospital_id)
    ticket.status = payload.status.value
    now = datetime.now(timezone.utc)
    if payload.status == QueueStatus.CALLED:
        ticket.called_at = now
    elif payload.status in {QueueStatus.COMPLETED, QueueStatus.NO_SHOW}:
        ticket.completed_at = now
    db.commit()
    db.refresh(ticket)
    return QueueTicketOut.model_validate(ticket)


@router.get("/patients/{patient_id}/status-summary")
def get_patient_operational_status(
    patient_id: str,
    current_user: User = Depends(require_roles(UserRole.PATIENT, UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    """Expose billing, report readiness, and follow-up statuses without leaking clinical report contents."""
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_id).first()
    if patient is None:
        raise NotFoundError("Patient not found.")

    if current_user.role == UserRole.PATIENT.value and patient.user_id != current_user.id:
        raise AuthorizationError("Patients can only access their own status summary.")

    txns = db.query(PaymentTransaction).filter(PaymentTransaction.patient_id == patient_id).all()
    reports = db.query(MedicalReport).filter(MedicalReport.patient_id == patient_id).all()
    follow_ups = db.query(FollowUp).filter(FollowUp.patient_id == patient_id).all()

    if current_user.role == UserRole.RECEPTIONIST.value:
        staff = db.query(HospitalStaff).filter(HospitalStaff.user_id == current_user.id).first()
        if staff is None:
            raise AuthorizationError("Active hospital staff assignment required.")
        hospital_appts = {
            a.id
            for a in db.query(Appointment)
            .filter(Appointment.patient_id == patient_id, Appointment.hospital_id == staff.hospital_id)
            .all()
        }
        txns = [t for t in txns if t.appointment_id in hospital_appts]

    return {
        "patient_id": patient_id,
        "billing_status": [
            {
                "reference_code": t.reference_code,
                "appointment_id": t.appointment_id,
                "amount": str(t.amount),
                "currency": t.currency,
                "status": t.status,
                "provider": t.provider,
            }
            for t in txns
        ],
        "medical_report_status": [
            {
                "report_id": r.id,
                "title": r.title,
                "report_type": r.report_type,
                "ready": True,
                "reported_at": r.reported_at.isoformat(),
            }
            for r in reports
        ],
        "follow_up_status": [
            {
                "follow_up_id": f.id,
                "due_date": f.due_date.isoformat(),
                "status": f.status,
            }
            for f in follow_ups
        ],
    }


@router.post("/handoffs", response_model=StaffHandoffOut, status_code=status.HTTP_201_CREATED)
def request_human_staff_handoff(
    payload: StaffHandoffCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StaffHandoffOut:
    if db.query(Hospital).filter(Hospital.id == payload.hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")
    handoff = StaffHandoff(
        hospital_id=payload.hospital_id,
        enquiry_id=payload.enquiry_id,
        patient_id=payload.patient_id,
        requested_by_module=payload.requested_by_module,
        reason=payload.reason,
        transcript_summary=payload.transcript_summary,
        status="pending",
    )
    db.add(handoff)
    log_audit_event(
        db,
        action="hospital_connect.handoff_requested",
        resource_type="staff_handoff",
        resource_id=handoff.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
    )
    db.commit()
    db.refresh(handoff)
    return StaffHandoffOut.model_validate(handoff)


@router.get("/handoffs", response_model=list[StaffHandoffOut])
def list_handoffs(
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> list[StaffHandoffOut]:
    query = db.query(StaffHandoff)
    if staff is not None:
        query = query.filter(StaffHandoff.hospital_id == staff.hospital_id)
    rows = query.order_by(StaffHandoff.created_at.desc()).all()
    return [StaffHandoffOut.model_validate(r) for r in rows]


@router.patch("/handoffs/{handoff_id}", response_model=StaffHandoffOut)
def update_handoff(
    handoff_id: str,
    payload: StaffHandoffUpdate,
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> StaffHandoffOut:
    handoff = db.query(StaffHandoff).filter(StaffHandoff.id == handoff_id).first()
    if handoff is None:
        raise NotFoundError("Staff handoff request not found.")
    _assert_staff_hospital_scope(staff, handoff.hospital_id)
    now = datetime.now(timezone.utc)
    handoff.status = payload.status
    if payload.status == "accepted":
        handoff.accepted_by_user_id = current_user.id
        handoff.accepted_at = now
    elif payload.status == "resolved":
        handoff.resolved_at = now
    db.commit()
    db.refresh(handoff)
    return StaffHandoffOut.model_validate(handoff)
