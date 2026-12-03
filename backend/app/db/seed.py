"""Idempotent fictional development seed data for MediSense AI.

IMPORTANT:
- Contains ONLY clearly labelled fictional demo accounts, facilities, and records.
- Never presents fictional facilities as real nearby hospitals.
- Never stores real patient information or plaintext passwords.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal, transaction_scope
from app.models import (
    AccessAuditLog,
    Appointment,
    AppointmentSlot,
    AppointmentStatusHistory,
    ConsentGrant,
    ConsentHistory,
    DoctorAvailability,
    DoctorProfile,
    EmergencyHealthCard,
    Hospital,
    HospitalDepartment,
    HospitalDoctor,
    HospitalStaffProfile,
    Notification,
    NotificationPreference,
    PatientProfile,
    Pharmacy,
    PharmacyServiceArea,
    PharmacyStaffProfile,
    Role,
    SymptomAssessment,
    TriageResult,
    User,
    UserRole,
)
from app.models.enums import (
    AccountStatus,
    AffiliationStatus,
    AppointmentStatus,
    AssessmentStatus,
    AuditAction,
    AuditOutcome,
    ConsentAction,
    ConsentScope,
    ConsentStatus,
    ConsultationMode,
    DoctorVerificationStatus,
    EmergencyCardVisibility,
    FacilityStatus,
    FacilityType,
    HospitalStaffRole,
    NotificationChannel,
    NotificationStatus,
    PharmacyStaffRole,
    RoleCode,
    SlotStatus,
    TriageUrgency,
)

DEMO_NAMESPACE = uuid.UUID("7f3d5f72-6f4a-4b4e-9c12-100000000001")
DEMO_DEFAULT_PASSWORD = "DemoUser!2026"


def _demo_uuid(key: str) -> uuid.UUID:
    return uuid.uuid5(DEMO_NAMESPACE, key)


def _ensure_roles(session: Session) -> dict[str, Role]:
    role_specs = [
        (RoleCode.PATIENT.value, "Patient", "Standard patient portal user"),
        (RoleCode.DOCTOR.value, "Doctor", "Verified clinician account"),
        (RoleCode.RECEPTIONIST.value, "Receptionist", "Hospital front-desk staff"),
        (RoleCode.PHARMACY_STAFF.value, "Pharmacy Staff", "Licensed pharmacist or technician"),
        (RoleCode.HOSPITAL_ADMIN.value, "Hospital Admin", "Facility administrator"),
        (RoleCode.ADMIN.value, "Platform Admin", "MediSense AI system administrator"),
    ]
    roles: dict[str, Role] = {}
    for code, name, description in role_specs:
        role = session.scalar(select(Role).where(Role.code == code))
        if role is None:
            role = Role(id=_demo_uuid(f"role:{code}"), code=code, name=name, description=description)
            session.add(role)
        roles[code] = role
    session.flush()
    return roles


def _get_or_create_demo_user(
    session: Session,
    *,
    key: str,
    email: str,
    phone: str,
    full_name: str,
    role: Role,
) -> User:
    user = session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            id=_demo_uuid(f"user:{key}"),
            email=email,
            phone=phone,
            password_hash=hash_password(DEMO_DEFAULT_PASSWORD),
            full_name=full_name,
            account_status=AccountStatus.ACTIVE,
            is_verified=True,
        )
        session.add(user)
        session.flush()

    existing_assignment = session.scalar(
        select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)
    )
    if existing_assignment is None:
        session.add(
            UserRole(
                id=_demo_uuid(f"user_role:{key}:{role.code}"),
                user_id=user.id,
                role_id=role.id,
            )
        )

    existing_pref = session.scalar(
        select(NotificationPreference).where(NotificationPreference.user_id == user.id)
    )
    if existing_pref is None:
        session.add(
            NotificationPreference(
                id=_demo_uuid(f"notif_pref:{key}"),
                user_id=user.id,
            )
        )
    return user


def seed_demo_data(session: Session) -> dict[str, int]:
    """Populate idempotent, clearly labelled fictional demo records.

    Returns a summary count of core demo entities present after seeding.
    """
    if not settings.allow_demo_seed:
        raise RuntimeError("Demo seeding is disabled because ALLOW_DEMO_SEED=false.")

    roles = _ensure_roles(session)

    # 1. Demo Hospitals & Departments (clearly labelled [DEMO] fictional facilities)
    hospital_1 = session.scalar(
        select(Hospital).where(Hospital.facility_code == "DEMO-HOSP-001")
    )
    if hospital_1 is None:
        hospital_1 = Hospital(
            id=_demo_uuid("hospital:1"),
            name="[DEMO] Nexora Care General Hospital",
            facility_code="DEMO-HOSP-001",
            facility_type=FacilityType.HOSPITAL,
            phone="+91-000-555-0101",
            email="demo-hospital-1@medisense.example",
            address_line1="100 Demo Health Avenue (Fictional)",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
            country="India",
            latitude=12.971600,
            longitude=77.594600,
            emergency_available=True,
            operating_hours_json={"mon_sun": "24x7 (Demo)"},
            status=FacilityStatus.ACTIVE,
            is_demo=True,
        )
        session.add(hospital_1)

    hospital_2 = session.scalar(
        select(Hospital).where(Hospital.facility_code == "DEMO-CLINIC-002")
    )
    if hospital_2 is None:
        hospital_2 = Hospital(
            id=_demo_uuid("hospital:2"),
            name="[DEMO] Horizon Wellness Clinic",
            facility_code="DEMO-CLINIC-002",
            facility_type=FacilityType.CLINIC,
            phone="+91-000-555-0102",
            email="demo-clinic-2@medisense.example",
            address_line1="25 Sample Care Park (Fictional)",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560034",
            country="India",
            latitude=12.935200,
            longitude=77.624500,
            emergency_available=False,
            operating_hours_json={"mon_sat": "08:00-20:00 (Demo)"},
            status=FacilityStatus.ACTIVE,
            is_demo=True,
        )
        session.add(hospital_2)
    session.flush()

    dept_specs = [
        (hospital_1, "CARD", "Cardiology", "Wing A, Floor 2"),
        (hospital_1, "GENM", "General Medicine", "Wing B, Floor 1"),
        (hospital_1, "EMER", "Emergency & Triage", "Ground Floor"),
        (hospital_2, "PEDI", "Pediatrics", "Suite 101"),
    ]
    departments: dict[str, HospitalDepartment] = {}
    for hosp, code, name, wing in dept_specs:
        dept = session.scalar(
            select(HospitalDepartment).where(
                HospitalDepartment.hospital_id == hosp.id,
                HospitalDepartment.code == code,
            )
        )
        if dept is None:
            dept = HospitalDepartment(
                id=_demo_uuid(f"dept:{hosp.facility_code}:{code}"),
                hospital_id=hosp.id,
                code=code,
                name=name,
                floor_or_wing=wing,
                is_active=True,
            )
            session.add(dept)
        departments[code] = dept
    session.flush()

    # 2. Demo Pharmacies & Service Areas
    pharmacy_1 = session.scalar(
        select(Pharmacy).where(Pharmacy.license_number == "DEMO-PHARM-LIC-001")
    )
    if pharmacy_1 is None:
        pharmacy_1 = Pharmacy(
            id=_demo_uuid("pharmacy:1"),
            name="[DEMO] Nexora Community Pharmacy",
            license_number="DEMO-PHARM-LIC-001",
            phone="+91-000-555-0201",
            email="demo-pharmacy-1@medisense.example",
            address_line1="102 Demo Health Avenue (Fictional)",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
            country="India",
            latitude=12.972100,
            longitude=77.595100,
            delivery_supported=True,
            pickup_supported=True,
            operating_hours_json={"mon_sun": "07:00-23:00 (Demo)"},
            status=FacilityStatus.ACTIVE,
            is_demo=True,
        )
        session.add(pharmacy_1)
        session.flush()

    for zip_code in ("560001", "560034"):
        area = session.scalar(
            select(PharmacyServiceArea).where(
                PharmacyServiceArea.pharmacy_id == pharmacy_1.id,
                PharmacyServiceArea.postal_code == zip_code,
            )
        )
        if area is None:
            session.add(
                PharmacyServiceArea(
                    id=_demo_uuid(f"pharm_area:1:{zip_code}"),
                    pharmacy_id=pharmacy_1.id,
                    postal_code=zip_code,
                    city="Bengaluru",
                    state="Karnataka",
                    delivery_radius_km=8.0,
                    delivery_fee_minor=3500,
                    estimated_delivery_minutes=45,
                    is_active=True,
                )
            )

    # 3. Demo Users & Profiles (Patients, Doctors, Receptionist, Pharmacy Staff, Admin)
    patient_user_1 = _get_or_create_demo_user(
        session,
        key="patient_1",
        email="patient.aarav.demo@medisense.example",
        phone="+910005551001",
        full_name="Aarav DemoPatient",
        role=roles[RoleCode.PATIENT.value],
    )
    patient_user_2 = _get_or_create_demo_user(
        session,
        key="patient_2",
        email="patient.ananya.demo@medisense.example",
        phone="+910005551002",
        full_name="Ananya DemoPatient",
        role=roles[RoleCode.PATIENT.value],
    )
    doc_user_1 = _get_or_create_demo_user(
        session,
        key="doctor_1",
        email="dr.meera.demo@medisense.example",
        phone="+910005552001",
        full_name="Dr. Meera DemoDoctor",
        role=roles[RoleCode.DOCTOR.value],
    )
    doc_user_2 = _get_or_create_demo_user(
        session,
        key="doctor_2",
        email="dr.rohan.demo@medisense.example",
        phone="+910005552002",
        full_name="Dr. Rohan DemoDoctor",
        role=roles[RoleCode.DOCTOR.value],
    )
    receptionist_user = _get_or_create_demo_user(
        session,
        key="receptionist_1",
        email="reception.demo@medisense.example",
        phone="+910005553001",
        full_name="Kavya DemoReceptionist",
        role=roles[RoleCode.RECEPTIONIST.value],
    )
    pharmacist_user = _get_or_create_demo_user(
        session,
        key="pharmacist_1",
        email="pharmacist.demo@medisense.example",
        phone="+910005554001",
        full_name="Vikram DemoPharmacist",
        role=roles[RoleCode.PHARMACY_STAFF.value],
    )
    _get_or_create_demo_user(
        session,
        key="admin_1",
        email="admin.demo@medisense.example",
        phone="+910005559001",
        full_name="Nexora DemoAdmin",
        role=roles[RoleCode.ADMIN.value],
    )
    session.flush()

    # Patient Profiles + Emergency Cards
    patient_1 = session.scalar(
        select(PatientProfile).where(PatientProfile.user_id == patient_user_1.id)
    )
    if patient_1 is None:
        patient_1 = PatientProfile(
            id=_demo_uuid("patient_profile:1"),
            user_id=patient_user_1.id,
            date_of_birth=date(1995, 5, 14),
            sex_at_birth="male",
            blood_group="O+",
            height_cm=174.0,
            weight_kg=70.5,
            preferred_language="en",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560001",
            country="India",
            emergency_contact_name="Demo Emergency Contact 1",
            emergency_contact_phone="+910005559901",
            allergies_summary="Demo record only: none reported",
            is_demo=True,
        )
        session.add(patient_1)

    patient_2 = session.scalar(
        select(PatientProfile).where(PatientProfile.user_id == patient_user_2.id)
    )
    if patient_2 is None:
        patient_2 = PatientProfile(
            id=_demo_uuid("patient_profile:2"),
            user_id=patient_user_2.id,
            date_of_birth=date(1998, 11, 22),
            sex_at_birth="female",
            blood_group="A+",
            height_cm=162.0,
            weight_kg=58.0,
            preferred_language="en",
            city="Bengaluru",
            state="Karnataka",
            postal_code="560034",
            country="India",
            emergency_contact_name="Demo Emergency Contact 2",
            emergency_contact_phone="+910005559902",
            is_demo=True,
        )
        session.add(patient_2)
    session.flush()

    if (
        session.scalar(
            select(EmergencyHealthCard).where(EmergencyHealthCard.patient_id == patient_1.id)
        )
        is None
    ):
        session.add(
            EmergencyHealthCard(
                id=_demo_uuid("emergency_card:1"),
                patient_id=patient_1.id,
                card_token="DEMO-EMC-0001",
                blood_group="O+",
                critical_allergies="Demo data only",
                emergency_contact_name="Demo Emergency Contact 1",
                emergency_contact_phone="+910005559901",
                visibility_scope=EmergencyCardVisibility.QR_EMERGENCY_ONLY,
            )
        )

    # Doctor Profiles & Affiliations
    doctor_1 = session.scalar(
        select(DoctorProfile).where(DoctorProfile.user_id == doc_user_1.id)
    )
    if doctor_1 is None:
        doctor_1 = DoctorProfile(
            id=_demo_uuid("doctor_profile:1"),
            user_id=doc_user_1.id,
            medical_license_number="DEMO-MED-REG-1001",
            specialization="Cardiology",
            qualifications="MBBS, MD (Demo)",
            years_of_experience=9,
            bio="Fictional demo cardiologist for MediSense AI development.",
            consultation_fee_minor=80000,
            currency="INR",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_demo=True,
        )
        session.add(doctor_1)

    doctor_2 = session.scalar(
        select(DoctorProfile).where(DoctorProfile.user_id == doc_user_2.id)
    )
    if doctor_2 is None:
        doctor_2 = DoctorProfile(
            id=_demo_uuid("doctor_profile:2"),
            user_id=doc_user_2.id,
            medical_license_number="DEMO-MED-REG-1002",
            specialization="General Medicine",
            qualifications="MBBS (Demo)",
            years_of_experience=6,
            bio="Fictional demo general physician for MediSense AI development.",
            consultation_fee_minor=50000,
            currency="INR",
            verification_status=DoctorVerificationStatus.VERIFIED,
            is_demo=True,
        )
        session.add(doctor_2)
    session.flush()

    for hosp, dept, doc, room in [
        (hospital_1, departments["CARD"], doctor_1, "Room 204"),
        (hospital_1, departments["GENM"], doctor_2, "Room 108"),
    ]:
        if (
            session.scalar(
                select(HospitalDoctor).where(
                    HospitalDoctor.hospital_id == hosp.id,
                    HospitalDoctor.doctor_id == doc.id,
                )
            )
            is None
        ):
            session.add(
                HospitalDoctor(
                    id=_demo_uuid(f"hosp_doc:{hosp.facility_code}:{doc.medical_license_number}"),
                    hospital_id=hosp.id,
                    department_id=dept.id,
                    doctor_id=doc.id,
                    consultation_room=room,
                    is_primary_facility=True,
                    status=AffiliationStatus.ACTIVE,
                )
            )

    # Hospital & Pharmacy Staff Profiles
    if (
        session.scalar(
            select(HospitalStaffProfile).where(
                HospitalStaffProfile.user_id == receptionist_user.id
            )
        )
        is None
    ):
        session.add(
            HospitalStaffProfile(
                id=_demo_uuid("hosp_staff:1"),
                user_id=receptionist_user.id,
                hospital_id=hospital_1.id,
                department_id=departments["EMER"].id,
                staff_role=HospitalStaffRole.RECEPTIONIST,
                employee_code="DEMO-REC-01",
                is_active=True,
                is_demo=True,
            )
        )

    if (
        session.scalar(
            select(PharmacyStaffProfile).where(
                PharmacyStaffProfile.user_id == pharmacist_user.id
            )
        )
        is None
    ):
        session.add(
            PharmacyStaffProfile(
                id=_demo_uuid("pharm_staff:1"),
                user_id=pharmacist_user.id,
                pharmacy_id=pharmacy_1.id,
                license_number="DEMO-RPH-001",
                staff_role=PharmacyStaffRole.PHARMACIST,
                is_active=True,
                is_demo=True,
            )
        )

    # 4. Demo Doctor Availability & Appointment Slots
    avail_1 = session.scalar(
        select(DoctorAvailability).where(
            DoctorAvailability.id == _demo_uuid("availability:doc1:mon")
        )
    )
    if avail_1 is None:
        avail_1 = DoctorAvailability(
            id=_demo_uuid("availability:doc1:mon"),
            doctor_id=doctor_1.id,
            hospital_id=hospital_1.id,
            day_of_week=1,
            start_time=time(9, 0),
            end_time=time(12, 0),
            slot_duration_minutes=30,
            consultation_mode=ConsultationMode.BOTH,
            is_available=True,
        )
        session.add(avail_1)
        session.flush()

    base_day = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
    slot_ids: list[AppointmentSlot] = []
    for idx in range(3):
        slot_start = base_day + timedelta(minutes=30 * idx)
        slot_end = slot_start + timedelta(minutes=30)
        slot = session.scalar(
            select(AppointmentSlot).where(
                AppointmentSlot.doctor_id == doctor_1.id,
                AppointmentSlot.hospital_id == hospital_1.id,
                AppointmentSlot.slot_start == slot_start,
            )
        )
        if slot is None:
            slot = AppointmentSlot(
                id=_demo_uuid(f"slot:doc1:{idx}"),
                doctor_id=doctor_1.id,
                hospital_id=hospital_1.id,
                department_id=departments["CARD"].id,
                availability_id=avail_1.id,
                slot_start=slot_start,
                slot_end=slot_end,
                consultation_mode=ConsultationMode.IN_PERSON,
                status=SlotStatus.BOOKED if idx == 0 else SlotStatus.OPEN,
            )
            session.add(slot)
        slot_ids.append(slot)
    session.flush()

    # 5. Demo Symptom Assessment, Triage, Appointment, Consent, Notification & Audit
    assessment = session.scalar(
        select(SymptomAssessment).where(
            SymptomAssessment.id == _demo_uuid("assessment:demo_1")
        )
    )
    if assessment is None:
        assessment = SymptomAssessment(
            id=_demo_uuid("assessment:demo_1"),
            patient_id=patient_1.id,
            chief_complaint="[DEMO] Mild seasonal fatigue and headache",
            symptoms_json=[{"name": "fatigue", "days": 2}, {"name": "headache", "days": 1}],
            duration_text="2 days",
            severity_self_reported=3,
            status=AssessmentStatus.COMPLETED,
        )
        session.add(assessment)
        session.flush()

        triage = TriageResult(
            id=_demo_uuid("triage:demo_1"),
            assessment_id=assessment.id,
            patient_id=patient_1.id,
            urgency_level=TriageUrgency.ROUTINE,
            recommended_specialty="General Medicine",
            red_flags_json=[],
            rationale_summary="Fictional demo triage record indicating routine outpatient follow-up.",
            recommended_actions_json=["Hydrate and monitor symptoms", "Schedule routine consultation"],
            disclaimer_acknowledged=True,
            model_version="demo-seed-v1",
        )
        session.add(triage)
    else:
        triage = session.scalar(
            select(TriageResult).where(TriageResult.assessment_id == assessment.id)
        )

    appt = session.scalar(
        select(Appointment).where(Appointment.booking_reference == "DEMO-APT-0001")
    )
    if appt is None:
        appt = Appointment(
            id=_demo_uuid("appointment:demo_1"),
            booking_reference="DEMO-APT-0001",
            patient_id=patient_1.id,
            doctor_id=doctor_1.id,
            hospital_id=hospital_1.id,
            department_id=departments["CARD"].id,
            slot_id=slot_ids[0].id,
            triage_result_id=triage.id if triage else None,
            scheduled_start=slot_ids[0].slot_start,
            scheduled_end=slot_ids[0].slot_end,
            consultation_mode=ConsultationMode.IN_PERSON,
            reason_for_visit="[DEMO] Routine check-up appointment",
            status=AppointmentStatus.CONFIRMED,
        )
        session.add(appt)
        session.flush()
        session.add(
            AppointmentStatusHistory(
                id=_demo_uuid("appt_hist:demo_1"),
                appointment_id=appt.id,
                from_status=AppointmentStatus.PENDING.value,
                to_status=AppointmentStatus.CONFIRMED.value,
                changed_by_user_id=patient_user_1.id,
                reason="Initial demo seed confirmation",
            )
        )

    consent = session.scalar(
        select(ConsentGrant).where(ConsentGrant.id == _demo_uuid("consent:demo_1"))
    )
    if consent is None:
        consent = ConsentGrant(
            id=_demo_uuid("consent:demo_1"),
            patient_id=patient_1.id,
            grantee_user_id=doc_user_1.id,
            scope=ConsentScope.MEDICAL_REPORTS,
            purpose="[DEMO] Share lab reports for routine consultation",
            status=ConsentStatus.ACTIVE,
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
        )
        session.add(consent)
        session.flush()
        session.add(
            ConsentHistory(
                id=_demo_uuid("consent_hist:demo_1"),
                consent_grant_id=consent.id,
                patient_id=patient_1.id,
                action=ConsentAction.GRANTED,
                actor_user_id=patient_user_1.id,
                new_state_json={"status": "active", "scope": "medical_reports"},
            )
        )
        session.add(
            AccessAuditLog(
                id=_demo_uuid("audit:demo_1"),
                actor_user_id=patient_user_1.id,
                actor_role=RoleCode.PATIENT.value,
                patient_id=patient_1.id,
                resource_type="consent_grant",
                resource_id=consent.id,
                action=AuditAction.CONSENT_CHECK,
                consent_grant_id=consent.id,
                outcome=AuditOutcome.ALLOWED,
                request_id="demo-seed-req-001",
            )
        )

    if (
        session.scalar(
            select(Notification).where(Notification.id == _demo_uuid("notif:demo_1"))
        )
        is None
    ):
        session.add(
            Notification(
                id=_demo_uuid("notif:demo_1"),
                user_id=patient_user_1.id,
                notification_type="welcome_demo",
                channel=NotificationChannel.IN_APP,
                title="Welcome to MediSense AI (Demo Mode)",
                body="Your demo appointment DEMO-APT-0001 is confirmed with Dr. Meera DemoDoctor.",
                related_entity_type="appointment",
                related_entity_id=appt.id,
                status=NotificationStatus.UNREAD,
            )
        )

    session.flush()
    return {
        "hospitals": 2,
        "departments": len(departments),
        "pharmacies": 1,
        "patients": 2,
        "doctors": 2,
        "appointment_slots": len(slot_ids),
    }


def main() -> None:
    """CLI entrypoint for seeding fictional development data."""
    with transaction_scope(SessionLocal) as session:
        summary = seed_demo_data(session)
    print(f"MediSense AI demo seed completed: {summary}")


if __name__ == "__main__":
    main()
