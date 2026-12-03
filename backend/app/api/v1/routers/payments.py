"""Payment order creation, server-side verification, webhooks, sandbox fallback, and payment QR APIs."""

from fastapi import APIRouter, Depends, Header, Request, status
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
from app.models.hospital import HospitalStaff
from app.models.patient import PatientProfile
from app.models.user import User
from app.schemas.appointment import QRTokenOut, QRVerifyRequest, QRVerifyResponse
from app.schemas.payment import (
    PaymentOrderCreateRequest,
    PaymentOrderOut,
    PaymentTransactionOut,
    PaymentVerifyRequest,
    SandboxPaymentConfirmRequest,
)
from app.services.payment_service import (
    confirm_sandbox_payment,
    create_payment_order,
    get_transaction_or_404,
    mark_pay_at_hospital_collected,
    process_razorpay_webhook,
    verify_razorpay_payment,
)
from app.services.qr_service import get_qr_target_status, issue_qr_reference, validate_qr_reference

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/orders", response_model=PaymentOrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: PaymentOrderCreateRequest,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PaymentOrderOut:
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == payload.appointment_id, Appointment.patient_id == patient.id)
        .first()
    )
    if appt is None:
        raise NotFoundError("Appointment not found for this patient.")

    txn, checkout_payload = await create_payment_order(db, appointment=appt, actor_user_id=patient.user_id)
    return PaymentOrderOut(
        transaction=PaymentTransactionOut.model_validate(txn),
        checkout_payload=checkout_payload,
    )


@router.post("/verify", response_model=PaymentTransactionOut)
def verify_online_payment(
    payload: PaymentVerifyRequest,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    txn = get_transaction_or_404(db, payload.payment_transaction_id)
    if txn.patient_id != patient.id:
        raise AuthorizationError("Cannot verify another patient's payment transaction.")

    updated = verify_razorpay_payment(
        db,
        txn=txn,
        provider_order_id=payload.provider_order_id,
        provider_payment_id=payload.provider_payment_id,
        provider_signature=payload.provider_signature,
        actor_user_id=patient.user_id,
    )
    return PaymentTransactionOut.model_validate(updated)


@router.post("/sandbox/confirm", response_model=PaymentTransactionOut)
def confirm_sandbox(
    payload: SandboxPaymentConfirmRequest,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    txn = get_transaction_or_404(db, payload.payment_transaction_id)
    if txn.patient_id != patient.id:
        raise AuthorizationError("Cannot confirm another patient's sandbox transaction.")

    updated = confirm_sandbox_payment(
        db,
        txn=txn,
        sandbox_token=payload.sandbox_token,
        simulate_failure=payload.simulate_failure,
        actor_user_id=patient.user_id,
    )
    return PaymentTransactionOut.model_validate(updated)


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    raw_body = await request.body()
    payload_json = await request.json()
    event = process_razorpay_webhook(
        db,
        raw_body=raw_body,
        signature_header=x_razorpay_signature,
        payload_json=payload_json,
    )
    return {"received": True, "event_id": event.id, "processed": event.processed}


@router.get("/{transaction_id}", response_model=PaymentTransactionOut)
def get_payment_transaction(
    transaction_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    txn = get_transaction_or_404(db, transaction_id)
    if current_user.role == UserRole.PATIENT.value:
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not pat or txn.patient_id != pat.id:
            raise AuthorizationError("Cannot view another patient's payment transaction.")
    elif current_user.role == UserRole.RECEPTIONIST.value:
        staff = db.query(HospitalStaff).filter(HospitalStaff.user_id == current_user.id).first()
        appt = db.query(Appointment).filter(Appointment.id == txn.appointment_id).first()
        if not staff or not appt or appt.hospital_id != staff.hospital_id:
            raise AuthorizationError("Transaction does not belong to your hospital.")
    elif current_user.role != UserRole.ADMIN.value:
        raise AuthorizationError("Insufficient permissions to inspect payment transaction.")
    return PaymentTransactionOut.model_validate(txn)


@router.get("/{transaction_id}/qr", response_model=QRTokenOut)
def get_payment_qr(
    transaction_id: str,
    patient: PatientProfile = Depends(get_current_patient_profile),
    db: Session = Depends(get_db),
) -> QRTokenOut:
    txn = get_transaction_or_404(db, transaction_id)
    if txn.patient_id != patient.id:
        raise AuthorizationError("You can only generate payment QRs for your own transactions.")

    record, token, data_uri = issue_qr_reference(
        db,
        purpose=QRPurpose.PAYMENT,
        reference_id=txn.id,
        reference_code=txn.reference_code,
        payment_id=txn.id,
    )
    db.commit()
    return QRTokenOut(
        purpose=QRPurpose.PAYMENT,
        reference_code=txn.reference_code,
        qr_token=token,
        qr_image_data_uri=data_uri,
        expires_at=record.expires_at,
    )


@router.post("/verify-qr", response_model=QRVerifyResponse)
def verify_payment_qr(
    payload: QRVerifyRequest,
    _: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> QRVerifyResponse:
    qr_record, token_payload = validate_qr_reference(
        db,
        qr_token=payload.qr_token,
        expected_purpose=QRPurpose.PAYMENT,
        consume=False,
    )
    txn = get_transaction_or_404(db, qr_record.payment_id or "")
    if staff is not None:
        appt = db.query(Appointment).filter(Appointment.id == txn.appointment_id).first()
        if appt and appt.hospital_id != staff.hospital_id:
            raise AuthorizationError("Staff can only verify payment QRs for their assigned hospital.")

    db.commit()
    return QRVerifyResponse(
        valid=True,
        purpose=QRPurpose.PAYMENT,
        reference_code=token_payload["ref_code"],
        payment_id=txn.id,
        status=get_qr_target_status(db, qr_record),
        expires_at=qr_record.expires_at,
    )


@router.post("/appointments/{appointment_id}/collect-at-hospital", response_model=PaymentTransactionOut)
def collect_pay_at_hospital(
    appointment_id: str,
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    staff: HospitalStaff | None = Depends(get_current_hospital_staff),
    db: Session = Depends(get_db),
) -> PaymentTransactionOut:
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if appt is None:
        raise NotFoundError("Appointment not found.")
    if staff is not None and appt.hospital_id != staff.hospital_id:
        raise AuthorizationError("Cannot collect payment for another hospital's appointment.")
    txn = mark_pay_at_hospital_collected(db, appointment=appt, staff_user_id=current_user.id)
    db.commit()
    db.refresh(txn)
    return PaymentTransactionOut.model_validate(txn)
