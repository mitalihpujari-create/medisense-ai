"""Tests for patient data isolation and doctor consent enforcement."""

from fastapi.testclient import TestClient

from app.tests.conftest import register_and_login_patient


def _setup_hospital_and_doctor(client: TestClient, admin_headers: dict[str, str]) -> tuple[str, str, dict[str, str]]:
    hosp_resp = client.post(
        "/api/v1/admin/hospitals",
        headers=admin_headers,
        json={
            "name": "Nexora Care Hospital",
            "code": "NCH-01",
            "city": "Bengaluru",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "emergency_services": True,
        },
    )
    assert hosp_resp.status_code == 201
    hospital_id = hosp_resp.json()["id"]

    doc_user_resp = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={
            "email": "dr.meera@medisense.example.com",
            "password": "DoctorPass123!",
            "full_name": "Dr. Meera Rao",
            "role": "doctor",
        },
    )
    assert doc_user_resp.status_code == 201
    doc_user_id = doc_user_resp.json()["id"]

    doc_prov = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "user_id": doc_user_id,
            "hospital_id": hospital_id,
            "specialization": "Cardiology",
            "registration_number": "KMC-99881",
            "consultation_fee": "500.00",
        },
    )
    assert doc_prov.status_code == 201
    doctor_id = doc_prov.json()["id"]

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "dr.meera@medisense.example.com", "password": "DoctorPass123!"},
    )
    assert login_resp.status_code == 200
    doctor_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
    return hospital_id, doctor_id, doctor_headers


def test_patient_medical_records_isolation_and_file_protection(client: TestClient) -> None:
    p1_headers, _ = register_and_login_patient(client, "p1@example.com", "Patient One")
    p2_headers, _ = register_and_login_patient(client, "p2@example.com", "Patient Two")

    # Patient 1 creates profile, medical history, symptom assessment, emergency card, and uploads a report
    assert client.put("/api/v1/patients/me/profile", headers=p1_headers, json={"blood_group": "O+"}).status_code == 200
    assert (
        client.post(
            "/api/v1/patients/me/medical-history",
            headers=p1_headers,
            json={"condition_name": "Mild Asthma", "status": "managed"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/patients/me/symptom-assessments",
            headers=p1_headers,
            json={"symptoms": ["cough", "wheezing"], "triage_level": "moderate", "recommended_department": "Pulmonology"},
        ).status_code
        == 201
    )
    assert (
        client.put(
            "/api/v1/patients/me/emergency-card",
            headers=p1_headers,
            json={"blood_group": "O+", "critical_allergies": ["Penicillin"], "organ_donor": True},
        ).status_code
        == 200
    )

    upload = client.post(
        "/api/v1/patients/me/reports",
        headers=p1_headers,
        data={"title": "CBC Blood Report", "report_type": "lab", "summary": "Normal range"},
        files={"file": ("cbc.txt", b"Hemoglobin: 14.2 g/dL", "text/plain")},
    )
    assert upload.status_code == 201
    report_id = upload.json()["id"]
    assert upload.json()["has_file"] is True

    # Patient 1 can download their own report
    dl_p1 = client.get(f"/api/v1/patients/me/reports/{report_id}/download", headers=p1_headers)
    assert dl_p1.status_code == 200
    assert b"Hemoglobin" in dl_p1.content

    # Patient 2 sees zero of Patient 1's histories/reports and gets 404 on Patient 1's report ID
    assert client.get("/api/v1/patients/me/medical-history", headers=p2_headers).json() == []
    assert client.get(f"/api/v1/patients/me/reports/{report_id}/download", headers=p2_headers).status_code == 404

    dash = client.get("/api/v1/patients/me/dashboard", headers=p1_headers)
    assert dash.status_code == 200
    assert dash.json()["recent_reports_count"] == 1
    assert len(dash.json()["recent_timeline"]) >= 3


def test_doctor_access_requires_active_consent_and_respects_revocation(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _, doctor_id, doctor_headers = _setup_hospital_and_doctor(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "consent_patient@example.com", "Consent Patient")

    profile = client.get("/api/v1/patients/me/profile", headers=p_headers).json()
    patient_id = profile["id"]

    # Without consent, doctor is denied
    denied = client.get(f"/api/v1/doctors/me/patients/{patient_id}/records", headers=doctor_headers)
    assert denied.status_code == 403
    assert client.get(f"/api/v1/doctors/me/consents/verify/{patient_id}", headers=doctor_headers).json()["authorized"] is False

    # Patient grants consent to this doctor
    grant = client.post(
        "/api/v1/patients/me/consents",
        headers=p_headers,
        json={"doctor_id": doctor_id, "scope": "full_clinical"},
    )
    assert grant.status_code == 201
    consent_id = grant.json()["id"]

    # Doctor can now verify consent and read patient records
    assert client.get(f"/api/v1/doctors/me/consents/verify/{patient_id}", headers=doctor_headers).json()["authorized"] is True
    allowed = client.get(f"/api/v1/doctors/me/patients/{patient_id}/records", headers=doctor_headers)
    assert allowed.status_code == 200
    assert allowed.json()["patient_id"] == patient_id

    # Patient revokes consent -> doctor is blocked again
    revoke = client.post(f"/api/v1/patients/me/consents/{consent_id}/revoke", headers=p_headers)
    assert revoke.status_code == 200
    assert revoke.json()["status"] == "revoked"
    assert client.get(f"/api/v1/doctors/me/patients/{patient_id}/records", headers=doctor_headers).status_code == 403


def test_doctor_consultation_followup_notes_and_invalid_slot(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    from datetime import datetime, timedelta, timezone

    hospital_id, doctor_id, doctor_headers = _setup_hospital_and_doctor(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "consult_pat@example.com", "Consult Patient")
    patient_id = client.get("/api/v1/patients/me/profile", headers=p_headers).json()["id"]

    t0 = datetime.now(timezone.utc) + timedelta(days=2)
    # Invalid slot (end <= start) rejected
    bad_slot = client.post(
        "/api/v1/doctors/me/availability",
        headers=doctor_headers,
        json={"start_time": t0.isoformat(), "end_time": (t0 - timedelta(minutes=10)).isoformat()},
    )
    assert bad_slot.status_code == 422

    slot = client.post(
        "/api/v1/doctors/me/availability",
        headers=doctor_headers,
        json={"start_time": t0.isoformat(), "end_time": (t0 + timedelta(minutes=30)).isoformat()},
    ).json()

    appt = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": hospital_id,
            "doctor_id": doctor_id,
            "slot_id": slot["id"],
            "payment_mode": "pay_at_hospital",
            "reason": "Chest checkup",
        },
    ).json()
    client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=p_headers)

    # Doctor records consultation, follow-up, and clinical note
    cons = client.post(
        "/api/v1/doctors/me/consultations",
        headers=doctor_headers,
        json={
            "appointment_id": appt["id"],
            "chief_complaint": "Mild palpitations",
            "diagnosis": "Sinus tachycardia - benign",
            "clinical_summary": "Advised hydration and ECG follow-up",
            "prescriptions": [{"medicine": "Electrolytes", "dosage": "1 sachet"}],
            "vitals": {"bp": "120/80", "hr": 88},
        },
    )
    assert cons.status_code == 201
    cons_id = cons.json()["id"]

    follow_up = client.post(
        "/api/v1/doctors/me/follow-ups",
        headers=doctor_headers,
        json={
            "patient_id": patient_id,
            "consultation_id": cons_id,
            "appointment_id": appt["id"],
            "due_date": (datetime.now(timezone.utc) + timedelta(days=14)).date().isoformat(),
            "instructions": "Repeat resting ECG",
        },
    )
    assert follow_up.status_code == 201

    note = client.post(
        "/api/v1/doctors/me/notes",
        headers=doctor_headers,
        json={"patient_id": patient_id, "appointment_id": appt["id"], "title": "ECG Review", "content": "Normal sinus rhythm"},
    )
    assert note.status_code == 201

    notifs = client.get("/api/v1/patients/me/notifications", headers=p_headers).json()
    assert any(n["notification_type"] == "follow_up_reminder" for n in notifs)
