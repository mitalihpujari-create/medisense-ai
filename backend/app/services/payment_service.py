"""Server-side payment adapter service (Razorpay test mode + explicit sandbox fallback)."""

from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import hmac
import secrets
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import (
    ConflictError,
    ExternalProviderError,
    NotFoundError,
    ValidationDomainError,
)
from app.core.security import verify_hmac_sha256
from app.models.appointment import Appointment
from app.models.enums import AppointmentStatus, NotificationType, PaymentMode, PaymentStatus
from app.models.patient import PatientProfile
from app.models.payment import PaymentTransaction, PaymentWebhookEvent
from app.services.audit_service import log_audit_event
from app.services.notification_service import dispatch_notification


def _generate_payment_ref() -> str:
    return f"PAY-{secrets.token_hex(4).upper()}"


def _compute_sandbox_token(provider_order_id: str, appointment_id: str, amount_paise: int) -> str:
    message = f"{provider_order_id}|{appointment_id}|{amount_paise}"
    return hmac.new(settings.JWT_SECRET_KEY.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()


async def create_payment_order(
    db: Session,
    *,
    appointment: Appointment,
    actor_user_id: str,
) -> tuple[PaymentTransaction, dict[str, Any]]:
    """Create a server-side payment order using Razorpay test mode if configured, else sandbox."""
    if appointment.status == AppointmentStatus.CANCELLED.value:
        raise ValidationDomainError("Cannot create a payment order for a cancelled appointment.")
    if appointment.payment_mode != PaymentMode.ONLINE.value:
        raise ValidationDomainError("This appointment is set to pay-at-hospital.")

    existing_verified = (
        db.query(PaymentTransaction)
        .filter(
            PaymentTransaction.appointment_id == appointment.id,
            PaymentTransaction.status == PaymentStatus.VERIFIED.value,
        )
        .first()
    )
    if existing_verified is not None:
        raise ConflictError("Appointment already has a verified payment.")

    amount_decimal = Decimal(appointment.consultation_fee)
    amount_paise = int(amount_decimal * 100)
    ref_code = _generate_payment_ref()

    if settings.razorpay_configured:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.razorpay.com/v1/orders",
                auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
                json={
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": ref_code,
                    "notes": {"appointment_id": appointment.id, "reference_code": appointment.reference_code},
                },
            )
        if resp.status_code not in {200, 201}:
            raise ExternalProviderError("Failed to create Razorpay order.")
        rzp_order = resp.json()
        provider = "razorpay_test" if settings.RAZORPAY_KEY_ID.startswith("rzp_test_") else "razorpay"
        is_sandbox = provider == "razorpay_test"
        provider_order_id = rzp_order["id"]
        txn = PaymentTransaction(
            reference_code=ref_code,
            appointment_id=appointment.id,
            patient_id=appointment.patient_id,
            amount=amount_decimal,
            currency="INR",
            provider=provider,
            is_sandbox=is_sandbox,
            provider_order_id=provider_order_id,
            status=PaymentStatus.PENDING.value,
            metadata_json={"receipt": ref_code, "amount_paise": amount_paise},
        )
        db.add(txn)
        log_audit_event(
            db,
            action="payment.order_created",
            resource_type="payment_transaction",
            resource_id=txn.id,
            actor_user_id=actor_user_id,
            details={"provider": provider, "provider_order_id": provider_order_id},
        )
        db.commit()
        db.refresh(txn)
        checkout_payload = {
            "provider": provider,
            "is_sandbox": is_sandbox,
            "key_id": settings.RAZORPAY_KEY_ID,
            "order_id": provider_order_id,
            "amount_paise": amount_paise,
            "currency": "INR",
        }
        return txn, checkout_payload

    if not settings.ALLOW_SANDBOX_PAYMENTS:
        raise ValidationDomainError("Online payment gateway is not configured and sandbox fallback is disabled.")

    provider_order_id = f"sbx_order_{secrets.token_hex(6)}"
    sandbox_token = _compute_sandbox_token(provider_order_id, appointment.id, amount_paise)
    txn = PaymentTransaction(
        reference_code=ref_code,
        appointment_id=appointment.id,
        patient_id=appointment.patient_id,
        amount=amount_decimal,
        currency="INR",
        provider="sandbox",
        is_sandbox=True,
        provider_order_id=provider_order_id,
        status=PaymentStatus.PENDING.value,
        metadata_json={"receipt": ref_code, "amount_paise": amount_paise, "sandbox_mode": True},
    )
    db.add(txn)
    log_audit_event(
        db,
        action="payment.sandbox_order_created",
        resource_type="payment_transaction",
        resource_id=txn.id,
        actor_user_id=actor_user_id,
        details={"provider": "sandbox", "provider_order_id": provider_order_id},
    )
    db.commit()
    db.refresh(txn)
    checkout_payload = {
        "provider": "sandbox",
        "is_sandbox": True,
        "sandbox_notice": "SANDBOX MODE: Not a real financial transaction.",
        "order_id": provider_order_id,
        "amount_paise": amount_paise,
        "currency": "INR",
        "sandbox_token": sandbox_token,
    }
    return txn, checkout_payload


def _finalize_verified_payment(db: Session, *, txn: PaymentTransaction, actor_user_id: str | None) -> PaymentTransaction:
    now = datetime.now(timezone.utc)
    txn.status = PaymentStatus.VERIFIED.value
    txn.verified_at = now

    appointment = db.query(Appointment).filter(Appointment.id == txn.appointment_id).first()
    if appointment is not None and appointment.status == AppointmentStatus.PENDING.value:
        appointment.status = AppointmentStatus.CONFIRMED.value

    patient = db.query(PatientProfile).filter(PatientProfile.id == txn.patient_id).first()
    if patient is not None:
        dispatch_notification(
            db,
            user_id=patient.user_id,
            notification_type=NotificationType.PAYMENT_STATUS,
            title="Payment Verified",
            message=(
                f"Payment {txn.reference_code} ({txn.currency} {txn.amount}) verified"
                f"{' [SANDBOX]' if txn.is_sandbox else ''}. Appointment is confirmed."
            ),
            related_entity_type="payment_transaction",
            related_entity_id=txn.id,
        )
    log_audit_event(
        db,
        action="payment.verified",
        resource_type="payment_transaction",
        resource_id=txn.id,
        actor_user_id=actor_user_id,
        details={"provider": txn.provider, "is_sandbox": txn.is_sandbox, "appointment_id": txn.appointment_id},
    )
    return txn


def verify_razorpay_payment(
    db: Session,
    *,
    txn: PaymentTransaction,
    provider_order_id: str,
    provider_payment_id: str,
    provider_signature: str,
    actor_user_id: str,
) -> PaymentTransaction:
    """Server-side Razorpay signature verification."""
    if not settings.razorpay_configured:
        raise ValidationDomainError("Razorpay credentials are not configured on the server.")
    if txn.provider_order_id != provider_order_id:
        raise ValidationDomainError("Order ID does not match the payment transaction.")

    payload = f"{provider_order_id}|{provider_payment_id}"
    if not verify_hmac_sha256(payload, settings.RAZORPAY_KEY_SECRET, provider_signature):
        txn.status = PaymentStatus.FAILED.value
        log_audit_event(
            db,
            action="payment.verification_failed",
            resource_type="payment_transaction",
            resource_id=txn.id,
            actor_user_id=actor_user_id,
            outcome="denied",
            details={"reason": "invalid_signature"},
        )
        db.commit()
        raise ValidationDomainError("Payment signature verification failed.")

    txn.provider_payment_id = provider_payment_id
    txn.provider_signature = provider_signature
    _finalize_verified_payment(db, txn=txn, actor_user_id=actor_user_id)
    db.commit()
    db.refresh(txn)
    return txn


def confirm_sandbox_payment(
    db: Session,
    *,
    txn: PaymentTransaction,
    sandbox_token: str,
    simulate_failure: bool,
    actor_user_id: str,
) -> PaymentTransaction:
    """Server-side sandbox confirmation requiring the server-issued HMAC token."""
    if not settings.ALLOW_SANDBOX_PAYMENTS or txn.provider != "sandbox":
        raise ValidationDomainError("Sandbox confirmation is only valid for sandbox transactions.")
    if txn.status == PaymentStatus.VERIFIED.value:
        raise ConflictError("Transaction is already verified.")

    amount_paise = int(Decimal(txn.amount) * 100)
    expected_token = _compute_sandbox_token(txn.provider_order_id or "", txn.appointment_id, amount_paise)
    if not hmac.compare_digest(expected_token, sandbox_token):
        raise ValidationDomainError("Invalid sandbox verification token.")

    if simulate_failure:
        txn.status = PaymentStatus.FAILED.value
        log_audit_event(
            db,
            action="payment.sandbox_failed",
            resource_type="payment_transaction",
            resource_id=txn.id,
            actor_user_id=actor_user_id,
        )
        db.commit()
        db.refresh(txn)
        return txn

    txn.provider_payment_id = f"sbx_pay_{secrets.token_hex(6)}"
    txn.provider_signature = sandbox_token
    _finalize_verified_payment(db, txn=txn, actor_user_id=actor_user_id)
    db.commit()
    db.refresh(txn)
    return txn


def process_razorpay_webhook(
    db: Session,
    *,
    raw_body: bytes,
    signature_header: str | None,
    payload_json: dict[str, Any],
) -> PaymentWebhookEvent:
    """Validate Razorpay webhook HMAC signature and update matching payment transaction."""
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        raise ValidationDomainError("Razorpay webhook secret is not configured.")
    if not signature_header or not verify_hmac_sha256(raw_body, settings.RAZORPAY_WEBHOOK_SECRET, signature_header):
        raise ValidationDomainError("Invalid webhook signature.")

    event_type = str(payload_json.get("event", "unknown"))
    payment_entity = payload_json.get("payload", {}).get("payment", {}).get("entity", {})
    event_id = payload_json.get("event_id") or payment_entity.get("id")
    order_id = payment_entity.get("order_id")

    webhook_event = PaymentWebhookEvent(
        provider="razorpay",
        event_id=str(event_id) if event_id else None,
        event_type=event_type,
        payload_json=payload_json,
        signature_verified=True,
        processed=False,
    )
    db.add(webhook_event)

    if order_id and event_type in {"payment.captured", "order.paid"}:
        txn = db.query(PaymentTransaction).filter(PaymentTransaction.provider_order_id == order_id).first()
        if txn is not None and txn.status != PaymentStatus.VERIFIED.value:
            txn.provider_payment_id = payment_entity.get("id")
            _finalize_verified_payment(db, txn=txn, actor_user_id=None)
            webhook_event.processed = True

    db.commit()
    db.refresh(webhook_event)
    return webhook_event


def record_pay_at_hospital_transaction(db: Session, *, appointment: Appointment, actor_user_id: str) -> PaymentTransaction:
    """Record a pay-at-hospital billing entry without falsely marking online payment verified."""
    existing = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.appointment_id == appointment.id)
        .first()
    )
    if existing is not None:
        return existing

    txn = PaymentTransaction(
        reference_code=_generate_payment_ref(),
        appointment_id=appointment.id,
        patient_id=appointment.patient_id,
        amount=Decimal(appointment.consultation_fee),
        currency="INR",
        provider="pay_at_hospital",
        is_sandbox=False,
        status=PaymentStatus.PAY_AT_HOSPITAL_PENDING.value,
        metadata_json={"mode": "pay_at_hospital"},
    )
    db.add(txn)
    log_audit_event(
        db,
        action="payment.pay_at_hospital_recorded",
        resource_type="payment_transaction",
        resource_id=txn.id,
        actor_user_id=actor_user_id,
        details={"appointment_id": appointment.id},
    )
    return txn


def mark_pay_at_hospital_collected(db: Session, *, appointment: Appointment, staff_user_id: str) -> PaymentTransaction:
    """Called by hospital receptionist/staff when counter payment is collected."""
    txn = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.appointment_id == appointment.id)
        .first()
    )
    if txn is None:
        txn = record_pay_at_hospital_transaction(db, appointment=appointment, actor_user_id=staff_user_id)
    txn.status = PaymentStatus.PAID_AT_HOSPITAL.value
    txn.verified_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        action="payment.collected_at_hospital",
        resource_type="payment_transaction",
        resource_id=txn.id,
        actor_user_id=staff_user_id,
        details={"appointment_id": appointment.id},
    )
    return txn


def get_transaction_or_404(db: Session, transaction_id: str) -> PaymentTransaction:
    txn = db.query(PaymentTransaction).filter(PaymentTransaction.id == transaction_id).first()
    if txn is None:
        raise NotFoundError("Payment transaction not found.")
    return txn
