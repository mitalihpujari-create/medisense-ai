"""FastAPI authentication, RBAC, ownership, and consent dependencies."""

from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.enums import ConsentStatus, UserRole
from app.models.hospital import DoctorProfile, HospitalStaff
from app.models.patient import ConsentGrant, PatientProfile
from app.models.pharmacy import PharmacyStaff
from app.models.user import RevokedToken, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_token_credentials(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> tuple[str, dict]:
    """Extract and validate the Bearer JWT access token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Authentication credentials were not provided.")
    payload = decode_access_token(credentials.credentials)
    return credentials.credentials, payload


def get_current_user(
    request: Request,
    token_data: tuple[str, dict] = Depends(get_token_credentials),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the active authenticated user and verify token has not been revoked."""
    _, payload = token_data
    jti = payload.get("jti")
    user_id = payload.get("sub")

    if not jti or not user_id:
        raise AuthenticationError("Malformed authentication token.")

    revoked = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
    if revoked is not None:
        raise AuthenticationError("Session has been logged out.")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise AuthenticationError("User account is inactive or no longer exists.")

    request.state.user_id = user.id
    request.state.user_role = user.role
    request.state.token_jti = jti
    request.state.token_exp = payload.get("exp")
    return user


def require_roles(*allowed_roles: UserRole | str) -> Callable[[User], User]:
    """Return a FastAPI dependency enforcing that the user has one of allowed_roles."""
    allowed_values = {r.value if isinstance(r, UserRole) else str(r) for r in allowed_roles}

    def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_values:
            raise AuthorizationError("You do not have permission to perform this action.")
        return current_user

    return _role_guard


def get_current_patient_profile(
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
    db: Session = Depends(get_db),
) -> PatientProfile:
    """Ensure the authenticated patient has a PatientProfile (creating lazily if needed)."""
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if profile is None:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def get_current_doctor_profile(
    current_user: User = Depends(require_roles(UserRole.DOCTOR)),
    db: Session = Depends(get_db),
) -> DoctorProfile:
    """Resolve the authenticated doctor's profile."""
    profile = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if profile is None:
        raise AuthorizationError("Doctor profile is not provisioned yet. Contact an administrator.")
    return profile


def get_current_hospital_staff(
    current_user: User = Depends(require_roles(UserRole.RECEPTIONIST, UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> HospitalStaff | None:
    """Resolve hospital staff assignment for receptionists (optional for platform admins)."""
    staff = db.query(HospitalStaff).filter(HospitalStaff.user_id == current_user.id).first()
    if current_user.role == UserRole.RECEPTIONIST.value and (staff is None or not staff.is_active):
        raise AuthorizationError("Active hospital staff assignment is required.")
    return staff


def get_current_pharmacy_staff(
    current_user: User = Depends(require_roles(UserRole.PHARMACY_STAFF)),
    db: Session = Depends(get_db),
) -> PharmacyStaff:
    """Resolve the authenticated pharmacy staff assignment."""
    staff = db.query(PharmacyStaff).filter(PharmacyStaff.user_id == current_user.id).first()
    if staff is None or not staff.is_active:
        raise AuthorizationError("Active pharmacy staff assignment is required.")
    return staff


def check_doctor_patient_consent(db: Session, *, doctor: DoctorProfile, patient_id: str) -> ConsentGrant | None:
    """Check whether a doctor holds an active, non-expired consent grant for a patient."""
    now = datetime.now(timezone.utc)
    grants = (
        db.query(ConsentGrant)
        .filter(
            ConsentGrant.patient_id == patient_id,
            ConsentGrant.status == ConsentStatus.ACTIVE.value,
        )
        .all()
    )
    for grant in grants:
        if grant.expires_at is not None:
            exp = grant.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= now:
                continue
        if grant.doctor_id == doctor.id or (grant.doctor_id is None and grant.hospital_id == doctor.hospital_id):
            return grant
    return None
