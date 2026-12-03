"""Authentication endpoints: register, login, logout, current user, and password change."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.enums import NotificationType, UserRole
from app.models.patient import EmergencyCard, PatientProfile
from app.models.user import RevokedToken, User
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.schemas.common import MessageResponse
from app.services.audit_service import log_audit_event
from app.services.notification_service import dispatch_notification

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_patient(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new Patient user account and initialize their profile and emergency card."""
    email = payload.email.lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.PATIENT.value,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    profile = PatientProfile(user_id=user.id)
    db.add(profile)
    db.flush()
    db.add(EmergencyCard(patient_id=profile.id))

    token, _, expires_at = create_access_token(subject=user.id, role=user.role)
    dispatch_notification(
        db,
        user_id=user.id,
        notification_type=NotificationType.ACCOUNT_NOTICE,
        title="Welcome to MediSense AI",
        message="Your patient account has been created.",
        related_entity_type="user",
        related_entity_id=user.id,
    )
    log_audit_event(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_role=user.role,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=token, expires_at=expires_at, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate an existing user and issue a JWT access token."""
    email = payload.email.lower()
    user = db.query(User).filter(User.email == email).first()
    ip_addr = request.client.host if request.client else None

    if user is None or not verify_password(payload.password, user.password_hash):
        log_audit_event(
            db,
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            outcome="denied",
            ip_address=ip_addr,
            details={"email": email},
        )
        db.commit()
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        raise AuthenticationError("User account is deactivated.")

    token, _, expires_at = create_access_token(subject=user.id, role=user.role)
    log_audit_event(
        db,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_role=user.role,
        ip_address=ip_addr,
    )
    db.commit()
    return TokenResponse(access_token=token, expires_at=expires_at, user=UserOut.model_validate(user))


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the current JWT access token."""
    jti = getattr(request.state, "token_jti", None)
    exp_ts = getattr(request.state, "token_exp", None)
    expires_at = (
        datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else datetime.now(timezone.utc)
    )
    if jti and db.query(RevokedToken).filter(RevokedToken.jti == jti).first() is None:
        db.add(
            RevokedToken(
                jti=jti,
                user_id=current_user.id,
                expires_at=expires_at,
                revoked_at=datetime.now(timezone.utc),
            )
        )
    log_audit_event(
        db,
        action="auth.logout",
        resource_type="user",
        resource_id=current_user.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's account summary."""
    return UserOut.model_validate(current_user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Update password after verifying the current password and revoke the active token."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise AuthenticationError("Current password is incorrect.")

    current_user.password_hash = hash_password(payload.new_password)
    jti = getattr(request.state, "token_jti", None)
    exp_ts = getattr(request.state, "token_exp", None)
    if jti and db.query(RevokedToken).filter(RevokedToken.jti == jti).first() is None:
        db.add(
            RevokedToken(
                jti=jti,
                user_id=current_user.id,
                expires_at=datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else datetime.now(timezone.utc),
                revoked_at=datetime.now(timezone.utc),
            )
        )
    dispatch_notification(
        db,
        user_id=current_user.id,
        notification_type=NotificationType.ACCOUNT_NOTICE,
        title="Password Changed",
        message="Your account password was changed. Please sign in again.",
        related_entity_type="user",
        related_entity_id=current_user.id,
    )
    log_audit_event(
        db,
        action="auth.password_changed",
        resource_type="user",
        resource_id=current_user.id,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
    )
    db.commit()
    return MessageResponse(message="Password updated successfully. Please log in again.")
