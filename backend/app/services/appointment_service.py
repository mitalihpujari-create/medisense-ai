"""Appointment booking, confirmation, cancellation, rescheduling, and check-in service."""

from datetime import datetime, timezone
import secrets

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.appointment import Appointment
from app.models.enums import AppointmentStatus, NotificationType, PaymentMode, PaymentStatus
from app.models.hospital import DoctorAvailabilitySlot, DoctorProfile, Hospital
from app.models.patient import PatientProfile
from app.models.payment import PaymentTransaction
from app.services.audit_service import log_audit_event
from app.services.notification_service import dispatch_notification
from app.services.payment_service import record_pay_at_hospital_transaction


def _generate_appointment_ref() -> str:
    return f"APT-{secrets.token_hex(4).upper()}"


def create_pending_appointment(
    db: Session,
    *,
    patient: PatientProfile,
    hospital_id: str,
    doctor_id: str,
    department_id: str | None,
    slot_id: str,
    payment_mode: PaymentMode,
    reason: str | None,
    actor_user_id: str,
) -> Appointment:
    """Validate availability slot, reserve it, and create a pending appointment."""
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id, Hospital.is_active.is_(True)).first()
    if hospital is None:
        raise NotFoundError("Hospital not found or inactive.")

    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id, DoctorProfile.hospital_id == hospital_id).first()
    if doctor is None:
        raise NotFoundError("Doctor not found at the selected hospital.")

    slot = (
        db.query(DoctorAvailabilitySlot)
        .filter(DoctorAvailabilitySlot.id == slot_id, DoctorAvailabilitySlot.doctor_id == doctor.id)
        .first()
    )
    if slot is None:
        raise NotFoundError("Availability slot not found for this doctor.")
    if slot.is_blocked or slot.is_booked:
        raise ConflictError("Selected availability slot is no longer available.")

    slot.is_booked = True
    appointment = Appointment(
        reference_code=_generate_appointment_ref(),
        patient_id=patient.id,
        hospital_id=hospital.id,
        department_id=department_id or doctor.department_id,
        doctor_id=doctor.id,
        slot_id=slot.id,
        scheduled_start=slot.start_time,
        scheduled_end=slot.end_time,
        status=AppointmentStatus.PENDING.value,
        payment_mode=payment_mode.value,
        consultation_fee=doctor.consultation_fee,
        reason=reason,
    )
    db.add(appointment)
    db.flush()

    if payment_mode == PaymentMode.PAY_AT_HOSPITAL:
        record_pay_at_hospital_transaction(db, appointment=appointment, actor_user_id=actor_user_id)

    log_audit_event(
        db,
        action="appointment.created_pending",
        resource_type="appointment",
        resource_id=appointment.id,
        actor_user_id=actor_user_id,
        details={"reference_code": appointment.reference_code, "payment_mode": payment_mode.value},
    )
    db.commit()
    db.refresh(appointment)
    return appointment


def confirm_appointment(
    db: Session,
    *,
    appointment: Appointment,
    payment_mode_override: PaymentMode | None,
    actor_user_id: str,
) -> Appointment:
    """Confirm a pending appointment only when pay-at-hospital is selected or payment is server-verified."""
    if appointment.status == AppointmentStatus.CANCELLED.value:
        raise ValidationDomainError("Cancelled appointments cannot be confirmed.")
    if appointment.status in {AppointmentStatus.CONFIRMED.value, AppointmentStatus.CHECKED_IN.value}:
        return appointment

    if payment_mode_override is not None:
        appointment.payment_mode = payment_mode_override.value
        if payment_mode_override == PaymentMode.PAY_AT_HOSPITAL:
            record_pay_at_hospital_transaction(db, appointment=appointment, actor_user_id=actor_user_id)

    if appointment.payment_mode == PaymentMode.ONLINE.value:
        verified_txn = (
            db.query(PaymentTransaction)
            .filter(
                PaymentTransaction.appointment_id == appointment.id,
                PaymentTransaction.status == PaymentStatus.VERIFIED.value,
            )
            .first()
        )
        if verified_txn is None:
            raise ValidationDomainError(
                "Online appointment cannot be confirmed until payment is verified by the server."
            )

    appointment.status = AppointmentStatus.CONFIRMED.value
    patient = db.query(PatientProfile).filter(PatientProfile.id == appointment.patient_id).first()
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == appointment.doctor_id).first()

    if patient is not None:
        dispatch_notification(
            db,
            user_id=patient.user_id,
            notification_type=NotificationType.APPOINTMENT_CONFIRMATION,
            title="Appointment Confirmed",
            message=f"Your appointment {appointment.reference_code} is confirmed.",
            related_entity_type="appointment",
            related_entity_id=appointment.id,
        )
    if doctor is not None:
        dispatch_notification(
            db,
            user_id=doctor.user_id,
            notification_type=NotificationType.APPOINTMENT_CONFIRMATION,
            title="New Confirmed Appointment",
            message=f"Appointment {appointment.reference_code} has been confirmed.",
            related_entity_type="appointment",
            related_entity_id=appointment.id,
        )

    log_audit_event(
        db,
        action="appointment.confirmed",
        resource_type="appointment",
        resource_id=appointment.id,
        actor_user_id=actor_user_id,
        details={"payment_mode": appointment.payment_mode},
    )
    db.commit()
    db.refresh(appointment)
    return appointment


def cancel_appointment(
    db: Session,
    *,
    appointment: Appointment,
    reason: str | None,
    actor_user_id: str,
) -> Appointment:
    """Cancel an appointment and release its availability slot."""
    if appointment.status in {
        AppointmentStatus.CANCELLED.value,
        AppointmentStatus.COMPLETED.value,
        AppointmentStatus.CHECKED_IN.value,
    }:
        raise ValidationDomainError(f"Cannot cancel an appointment with status '{appointment.status}'.")

    appointment.status = AppointmentStatus.CANCELLED.value
    appointment.cancelled_at = datetime.now(timezone.utc)
    appointment.cancellation_reason = reason

    slot = db.query(DoctorAvailabilitySlot).filter(DoctorAvailabilitySlot.id == appointment.slot_id).first()
    if slot is not None:
        slot.is_booked = False

    patient = db.query(PatientProfile).filter(PatientProfile.id == appointment.patient_id).first()
    if patient is not None:
        dispatch_notification(
            db,
            user_id=patient.user_id,
            notification_type=NotificationType.APPOINTMENT_REMINDER,
            title="Appointment Cancelled",
            message=f"Appointment {appointment.reference_code} has been cancelled.",
            related_entity_type="appointment",
            related_entity_id=appointment.id,
        )

    log_audit_event(
        db,
        action="appointment.cancelled",
        resource_type="appointment",
        resource_id=appointment.id,
        actor_user_id=actor_user_id,
        details={"reason": reason},
    )
    db.commit()
    db.refresh(appointment)
    return appointment


def reschedule_appointment(
    db: Session,
    *,
    appointment: Appointment,
    new_slot_id: str,
    reason: str | None,
    actor_user_id: str,
) -> Appointment:
    """Reschedule an active appointment to another available slot for the same doctor."""
    if appointment.status not in {AppointmentStatus.PENDING.value, AppointmentStatus.CONFIRMED.value}:
        raise ValidationDomainError(f"Cannot reschedule an appointment with status '{appointment.status}'.")
    if new_slot_id == appointment.slot_id:
        raise ValidationDomainError("New slot must differ from the current slot.")

    new_slot = (
        db.query(DoctorAvailabilitySlot)
        .filter(
            DoctorAvailabilitySlot.id == new_slot_id,
            DoctorAvailabilitySlot.doctor_id == appointment.doctor_id,
        )
        .first()
    )
    if new_slot is None:
        raise NotFoundError("Target availability slot not found for this doctor.")
    if new_slot.is_blocked or new_slot.is_booked:
        raise ConflictError("Target availability slot is not available.")

    old_slot = db.query(DoctorAvailabilitySlot).filter(DoctorAvailabilitySlot.id == appointment.slot_id).first()
    if old_slot is not None:
        old_slot.is_booked = False

    previous_status = appointment.status
    appointment.status = AppointmentStatus.RESCHEDULED.value
    new_slot.is_booked = True

    replacement = Appointment(
        reference_code=_generate_appointment_ref(),
        patient_id=appointment.patient_id,
        hospital_id=appointment.hospital_id,
        department_id=appointment.department_id,
        doctor_id=appointment.doctor_id,
        slot_id=new_slot.id,
        scheduled_start=new_slot.start_time,
        scheduled_end=new_slot.end_time,
        status=previous_status,
        payment_mode=appointment.payment_mode,
        consultation_fee=appointment.consultation_fee,
        reason=reason or appointment.reason,
        rescheduled_from_id=appointment.id,
    )
    db.add(replacement)
    db.flush()

    # Carry forward any existing payment transaction link to the replacement appointment
    txns = db.query(PaymentTransaction).filter(PaymentTransaction.appointment_id == appointment.id).all()
    for txn in txns:
        txn.appointment_id = replacement.id

    patient = db.query(PatientProfile).filter(PatientProfile.id == appointment.patient_id).first()
    if patient is not None:
        dispatch_notification(
            db,
            user_id=patient.user_id,
            notification_type=NotificationType.APPOINTMENT_CONFIRMATION,
            title="Appointment Rescheduled",
            message=(
                f"Appointment {appointment.reference_code} was rescheduled to "
                f"{replacement.reference_code}."
            ),
            related_entity_type="appointment",
            related_entity_id=replacement.id,
        )

    log_audit_event(
        db,
        action="appointment.rescheduled",
        resource_type="appointment",
        resource_id=replacement.id,
        actor_user_id=actor_user_id,
        details={"previous_appointment_id": appointment.id, "new_slot_id": new_slot.id},
    )
    db.commit()
    db.refresh(replacement)
    return replacement


def check_in_appointment(db: Session, *, appointment: Appointment, staff_user_id: str) -> Appointment:
    """Check in a confirmed appointment at the hospital reception."""
    if appointment.status == AppointmentStatus.CHECKED_IN.value:
        return appointment
    if appointment.status != AppointmentStatus.CONFIRMED.value:
        raise ValidationDomainError("Only confirmed appointments can be checked in.")

    appointment.status = AppointmentStatus.CHECKED_IN.value
    appointment.checked_in_at = datetime.now(timezone.utc)
    appointment.checked_in_by_user_id = staff_user_id

    log_audit_event(
        db,
        action="appointment.checked_in",
        resource_type="appointment",
        resource_id=appointment.id,
        actor_user_id=staff_user_id,
        details={"reference_code": appointment.reference_code},
    )
    db.commit()
    db.refresh(appointment)
    return appointment
