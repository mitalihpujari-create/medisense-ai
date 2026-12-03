"""Admin APIs for platform management, analytics, audit logs, and system configuration.

Note: Admins manage accounts, facilities, feedback, analytics, and audit logs,
and are intentionally NOT granted unrestricted access to patient medical records.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import hash_password
from app.db.session import get_db
from app.models.appointment import Appointment
from app.models.enums import EnquiryStatus, PaymentStatus, UserRole
from app.models.hospital import Department, DoctorProfile, Hospital, HospitalStaff
from app.models.hospital_connect import Enquiry
from app.models.patient import EmergencyCard, PatientProfile
from app.models.payment import PaymentTransaction
from app.models.pharmacy import Pharmacy, PharmacyOrder, PharmacyStaff
from app.models.system import AuditLog, Feedback, SystemConfig
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.hospital import (
    DepartmentCreate,
    DepartmentOut,
    DoctorDiscoveryOut,
    HospitalCreate,
    HospitalOut,
    HospitalUpdate,
)
from app.schemas.pharmacy import PharmacyCreate, PharmacyOut
from app.schemas.system import (
    AdminDoctorProvision,
    AdminPharmacyStaffProvision,
    AdminStaffProvision,
    AdminUserCreate,
    AdminUserUpdate,
    AuditLogOut,
    FeedbackOut,
    FeedbackRespond,
    PlatformAnalyticsOut,
    SystemConfigOut,
    SystemConfigUpsert,
)
from app.services.audit_service import log_audit_event

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_roles(UserRole.ADMIN))])


@router.get("/users", response_model=list[UserOut])
def list_users(
    role: UserRole | None = None,
    db: Session = Depends(get_db),
) -> list[UserOut]:
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role.value)
    return [UserOut.model_validate(u) for u in query.order_by(User.created_at.desc()).all()]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserOut:
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first() is not None:
        raise ConflictError("User email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        is_active=True,
        is_verified=payload.is_verified,
    )
    db.add(user)
    db.flush()
    if payload.role == UserRole.PATIENT:
        pat = PatientProfile(user_id=user.id)
        db.add(pat)
        db.flush()
        db.add(EmergencyCard(patient_id=pat.id))

    log_audit_event(
        db,
        action="admin.user_created",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
        details={"role": user.role},
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: AdminUserUpdate,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise NotFoundError("User not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value.value if isinstance(value, UserRole) else value)
    log_audit_event(
        db,
        action="admin.user_updated",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/hospitals", response_model=HospitalOut, status_code=status.HTTP_201_CREATED)
def create_hospital(
    payload: HospitalCreate,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> HospitalOut:
    if db.query(Hospital).filter(Hospital.code == payload.code).first() is not None:
        raise ConflictError("Hospital code already exists.")
    hospital = Hospital(**payload.model_dump(), source="internal_verified")
    db.add(hospital)
    log_audit_event(
        db,
        action="admin.hospital_created",
        resource_type="hospital",
        resource_id=hospital.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(hospital)
    return HospitalOut.model_validate(hospital)


@router.patch("/hospitals/{hospital_id}", response_model=HospitalOut)
def update_hospital(
    hospital_id: str,
    payload: HospitalUpdate,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> HospitalOut:
    hospital = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    if hospital is None:
        raise NotFoundError("Hospital not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(hospital, field, value)
    log_audit_event(
        db,
        action="admin.hospital_updated",
        resource_type="hospital",
        resource_id=hospital.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(hospital)
    return HospitalOut.model_validate(hospital)


@router.post("/hospitals/{hospital_id}/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(
    hospital_id: str,
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
) -> DepartmentOut:
    if db.query(Hospital).filter(Hospital.id == hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")
    dept = Department(hospital_id=hospital_id, **payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentOut.model_validate(dept)


@router.post("/doctors", response_model=DoctorDiscoveryOut, status_code=status.HTTP_201_CREATED)
def provision_doctor(
    payload: AdminDoctorProvision,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> DoctorDiscoveryOut:
    user = db.query(User).filter(User.id == payload.user_id).first()
    if user is None:
        raise NotFoundError("User not found.")
    if db.query(Hospital).filter(Hospital.id == payload.hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")
    if db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first() is not None:
        raise ConflictError("Doctor profile already exists for this user.")
    if db.query(DoctorProfile).filter(DoctorProfile.registration_number == payload.registration_number).first() is not None:
        raise ConflictError("Doctor registration number already exists.")

    user.role = UserRole.DOCTOR.value
    doctor = DoctorProfile(**payload.model_dump())
    db.add(doctor)
    log_audit_event(
        db,
        action="admin.doctor_provisioned",
        resource_type="doctor_profile",
        resource_id=doctor.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(doctor)
    return DoctorDiscoveryOut(
        id=doctor.id,
        user_id=doctor.user_id,
        full_name=user.full_name,
        hospital_id=doctor.hospital_id,
        department_id=doctor.department_id,
        specialization=doctor.specialization,
        registration_number=doctor.registration_number,
        qualification=doctor.qualification,
        experience_years=doctor.experience_years,
        consultation_fee=doctor.consultation_fee,
        bio=doctor.bio,
        is_verified=doctor.is_verified,
    )


@router.patch("/doctors/{doctor_id}/verify", response_model=DoctorDiscoveryOut)
def verify_doctor(
    doctor_id: str,
    is_verified: bool = True,
    db: Session = Depends(get_db),
) -> DoctorDiscoveryOut:
    doctor = db.query(DoctorProfile).filter(DoctorProfile.id == doctor_id).first()
    if doctor is None:
        raise NotFoundError("Doctor profile not found.")
    doctor.is_verified = is_verified
    db.commit()
    db.refresh(doctor)
    user = db.query(User).filter(User.id == doctor.user_id).first()
    return DoctorDiscoveryOut(
        id=doctor.id,
        user_id=doctor.user_id,
        full_name=user.full_name if user else "Doctor",
        hospital_id=doctor.hospital_id,
        department_id=doctor.department_id,
        specialization=doctor.specialization,
        registration_number=doctor.registration_number,
        qualification=doctor.qualification,
        experience_years=doctor.experience_years,
        consultation_fee=doctor.consultation_fee,
        bio=doctor.bio,
        is_verified=doctor.is_verified,
    )


@router.post("/pharmacies", response_model=PharmacyOut, status_code=status.HTTP_201_CREATED)
def create_pharmacy(
    payload: PharmacyCreate,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> PharmacyOut:
    if db.query(Pharmacy).filter(Pharmacy.code == payload.code).first() is not None:
        raise ConflictError("Pharmacy code already exists.")
    pharmacy = Pharmacy(**payload.model_dump())
    db.add(pharmacy)
    log_audit_event(
        db,
        action="admin.pharmacy_created",
        resource_type="pharmacy",
        resource_id=pharmacy.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(pharmacy)
    return PharmacyOut.model_validate(pharmacy)


@router.post("/staff/hospital", status_code=status.HTTP_201_CREATED)
def provision_hospital_staff(
    payload: AdminStaffProvision,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user = db.query(User).filter(User.id == payload.user_id).first()
    if user is None:
        raise NotFoundError("User not found.")
    if db.query(Hospital).filter(Hospital.id == payload.hospital_id).first() is None:
        raise NotFoundError("Hospital not found.")
    if db.query(HospitalStaff).filter(HospitalStaff.user_id == user.id).first() is not None:
        raise ConflictError("Hospital staff profile already exists for this user.")
    user.role = UserRole.RECEPTIONIST.value
    staff = HospitalStaff(**payload.model_dump())
    db.add(staff)
    log_audit_event(
        db,
        action="admin.hospital_staff_provisioned",
        resource_type="hospital_staff",
        resource_id=staff.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    return {"id": staff.id, "user_id": staff.user_id, "hospital_id": staff.hospital_id, "staff_code": staff.staff_code}


@router.post("/staff/pharmacy", status_code=status.HTTP_201_CREATED)
def provision_pharmacy_staff(
    payload: AdminPharmacyStaffProvision,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    user = db.query(User).filter(User.id == payload.user_id).first()
    if user is None:
        raise NotFoundError("User not found.")
    if db.query(Pharmacy).filter(Pharmacy.id == payload.pharmacy_id).first() is None:
        raise NotFoundError("Pharmacy not found.")
    if db.query(PharmacyStaff).filter(PharmacyStaff.user_id == user.id).first() is not None:
        raise ConflictError("Pharmacy staff profile already exists for this user.")
    user.role = UserRole.PHARMACY_STAFF.value
    staff = PharmacyStaff(**payload.model_dump())
    db.add(staff)
    log_audit_event(
        db,
        action="admin.pharmacy_staff_provisioned",
        resource_type="pharmacy_staff",
        resource_id=staff.id,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    return {"id": staff.id, "user_id": staff.user_id, "pharmacy_id": staff.pharmacy_id}


@router.get("/feedback", response_model=list[FeedbackOut])
def list_feedback(db: Session = Depends(get_db)) -> list[FeedbackOut]:
    rows = db.query(Feedback).order_by(Feedback.created_at.desc()).all()
    return [FeedbackOut.model_validate(r) for r in rows]


@router.patch("/feedback/{feedback_id}", response_model=FeedbackOut)
def respond_to_feedback(
    feedback_id: str,
    payload: FeedbackRespond,
    db: Session = Depends(get_db),
) -> FeedbackOut:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if fb is None:
        raise NotFoundError("Feedback record not found.")
    fb.status = payload.status
    fb.admin_response = payload.admin_response
    db.commit()
    db.refresh(fb)
    return FeedbackOut.model_validate(fb)


@router.get("/analytics", response_model=PlatformAnalyticsOut)
def get_platform_analytics(db: Session = Depends(get_db)) -> PlatformAnalyticsOut:
    users_by_role = {
        role: count for role, count in db.query(User.role, func.count(User.id)).group_by(User.role).all()
    }
    appts_by_status = {
        st: count for st, count in db.query(Appointment.status, func.count(Appointment.id)).group_by(Appointment.status).all()
    }
    return PlatformAnalyticsOut(
        total_users=sum(users_by_role.values()),
        users_by_role=users_by_role,
        total_hospitals=db.query(Hospital).count(),
        total_doctors=db.query(DoctorProfile).count(),
        total_pharmacies=db.query(Pharmacy).count(),
        total_appointments=sum(appts_by_status.values()),
        appointments_by_status=appts_by_status,
        total_pharmacy_orders=db.query(PharmacyOrder).count(),
        verified_payments_count=db.query(PaymentTransaction)
        .filter(PaymentTransaction.status == PaymentStatus.VERIFIED.value)
        .count(),
        open_enquiries_count=db.query(Enquiry).filter(Enquiry.status == EnquiryStatus.OPEN.value).count(),
    )


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> list[AuditLogOut]:
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type)
    rows = query.order_by(AuditLog.created_at.desc()).limit(min(limit, 500)).all()
    return [AuditLogOut.model_validate(r) for r in rows]


@router.get("/config", response_model=list[SystemConfigOut])
def list_system_configs(db: Session = Depends(get_db)) -> list[SystemConfigOut]:
    return [SystemConfigOut.model_validate(c) for c in db.query(SystemConfig).order_by(SystemConfig.key.asc()).all()]


@router.put("/config/{key}", response_model=SystemConfigOut)
def upsert_system_config(
    key: str,
    payload: SystemConfigUpsert,
    admin_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> SystemConfigOut:
    cfg = db.query(SystemConfig).filter(SystemConfig.key == key).first()
    if cfg is None:
        cfg = SystemConfig(
            key=key,
            value=payload.value,
            description=payload.description,
            updated_by_user_id=admin_user.id,
        )
        db.add(cfg)
    else:
        cfg.value = payload.value
        cfg.description = payload.description
        cfg.updated_by_user_id = admin_user.id
    log_audit_event(
        db,
        action="admin.config_updated",
        resource_type="system_config",
        resource_id=key,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
    )
    db.commit()
    db.refresh(cfg)
    return SystemConfigOut.model_validate(cfg)
