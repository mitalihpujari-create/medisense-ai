"""Password hashing, JWT access tokens, and expiring QR token signing utilities."""

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import io
import secrets
from typing import Any, Literal
import uuid

import jwt
from pwdlib import PasswordHash
import qrcode

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ValidationDomainError

_password_hasher = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its stored hash."""
    try:
        return _password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    *,
    subject: str,
    role: str,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, str, datetime]:
    """Create a signed JWT access token.

    Returns (encoded_token, jti, expires_at).
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    jti = str(uuid.uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "jti": jti,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expire


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an access JWT token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "role", "jti", "exp", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type.")
    return payload


def create_qr_token(
    *,
    purpose: Literal["appointment", "payment"],
    reference_id: str,
    reference_code: str,
    expires_minutes: int | None = None,
) -> tuple[str, str, datetime]:
    """Create a short-lived signed QR token without any patient medical records or PII."""
    now = datetime.now(timezone.utc)
    ttl = expires_minutes if expires_minutes is not None else settings.QR_TOKEN_EXPIRE_MINUTES
    expire = now + timedelta(minutes=ttl)
    nonce = secrets.token_urlsafe(12)
    jti = str(uuid.uuid4())
    payload = {
        "jti": jti,
        "purpose": purpose,
        "ref_id": reference_id,
        "ref_code": reference_code,
        "nonce": nonce,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, settings.QR_SIGNING_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expire


def verify_qr_token(token: str, *, expected_purpose: Literal["appointment", "payment"]) -> dict[str, Any]:
    """Validate a signed QR token and enforce its purpose separation."""
    try:
        payload = jwt.decode(
            token,
            settings.QR_SIGNING_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["jti", "purpose", "ref_id", "ref_code", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ValidationDomainError("QR token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise ValidationDomainError("Invalid QR token.") from exc

    if payload.get("purpose") != expected_purpose:
        raise ValidationDomainError(
            f"QR token purpose mismatch: expected '{expected_purpose}', got '{payload.get('purpose')}'."
        )
    return payload


def render_qr_png_data_uri(payload: str) -> str:
    """Render a QR payload string into a base64-encoded PNG data URI."""
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=6, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def verify_hmac_sha256(message: bytes | str, secret: str, signature: str) -> bool:
    """Constant-time HMAC-SHA256 verification helper."""
    msg_bytes = message.encode("utf-8") if isinstance(message, str) else message
    expected = hmac.new(secret.encode("utf-8"), msg_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
