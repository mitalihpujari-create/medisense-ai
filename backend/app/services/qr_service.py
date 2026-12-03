"""QR reference issuance and verification service (purpose-separated, expiring, zero-PHI)."""

from datetime import datetime, timezone
import hashlib

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationDomainError
from app.core.security import create_qr_token, render_qr_png_data_uri, verify_qr_token
from app.models.appointment import Appointment, QRReference
from app.models.enums import QRPurpose
from app.models.payment import PaymentTransaction


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def issue_qr_reference(
    db: Session,
    *,
    purpose: QRPurpose,
    reference_id: str,
    reference_code: str,
    appointment_id: str | None = None,
    payment_id: str | None = None,
    expires_minutes: int | None = None,
) -> tuple[QRReference, str, str]:
    """Generate and persist a short-lived signed QR token and PNG data URI."""
    token, jti, expires_at = create_qr_token(
        purpose=purpose.value,  # type: ignore[arg-type]
        reference_id=reference_id,
        reference_code=reference_code,
        expires_minutes=expires_minutes,
    )
    record = QRReference(
        jti=jti,
        purpose=purpose.value,
        appointment_id=appointment_id,
        payment_id=payment_id,
        token_hash=_hash_token(token),
        expires_at=expires_at,
    )
    db.add(record)
    data_uri = render_qr_png_data_uri(token)
    return record, token, data_uri


def validate_qr_reference(
    db: Session,
    *,
    qr_token: str,
    expected_purpose: QRPurpose,
    consume: bool = False,
) -> tuple[QRReference, dict]:
    """Verify cryptographic signature, expiry, purpose separation, and DB revocation/reuse state."""
    payload = verify_qr_token(qr_token, expected_purpose=expected_purpose.value)  # type: ignore[arg-type]
    jti = payload["jti"]

    qr_record = db.query(QRReference).filter(QRReference.jti == jti).first()
    if qr_record is None:
        raise NotFoundError("QR reference record not found.")

    if qr_record.is_revoked:
        raise ValidationDomainError("QR reference has been revoked.")

    if qr_record.token_hash != _hash_token(qr_token):
        raise ValidationDomainError("QR token integrity check failed.")

    now = datetime.now(timezone.utc)
    exp = qr_record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp <= now:
        raise ValidationDomainError("QR reference has expired.")

    if qr_record.purpose != expected_purpose.value:
        raise ValidationDomainError("QR token purpose mismatch.")

    if consume:
        if qr_record.used_at is not None:
            raise ValidationDomainError("QR reference has already been used.")
        qr_record.used_at = now

    return qr_record, payload


def get_qr_target_status(db: Session, qr_record: QRReference) -> str:
    """Resolve current status of the referenced appointment or payment transaction."""
    if qr_record.purpose == QRPurpose.APPOINTMENT.value and qr_record.appointment_id:
        appt = db.query(Appointment).filter(Appointment.id == qr_record.appointment_id).first()
        return appt.status if appt else "unknown"
    if qr_record.purpose == QRPurpose.PAYMENT.value and qr_record.payment_id:
        txn = db.query(PaymentTransaction).filter(PaymentTransaction.id == qr_record.payment_id).first()
        return txn.status if txn else "unknown"
    return "unknown"
