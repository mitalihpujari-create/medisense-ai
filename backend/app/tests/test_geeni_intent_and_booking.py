"""Regression tests for Geeni intent separation, doctor availability, multi-turn booking, and multilingual support."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.exceptions import ConflictError
from app.tests.conftest import register_and_login_patient


def _seed_doctors_and_slots(client: TestClient, admin_headers: dict[str, str]) -> dict:
    hosp = client.post(
        "/api/v1/admin/hospitals",
        headers=admin_headers,
        json={"name": "Nexora Heart & Care", "code": "NHC-01", "city": "Bengaluru", "emergency_services": True},
    ).json()

    dept_gp = client.post(
        f"/api/v1/admin/hospitals/{hosp['id']}/departments",
        headers=admin_headers,
        json={"name": "General Medicine", "code": "GEN"},
    ).json()
    dept_cardio = client.post(
        f"/api/v1/admin/hospitals/{hosp['id']}/departments",
        headers=admin_headers,
        json={"name": "Cardiology", "code": "CARD"},
    ).json()

    # Doctor 1: Dr. Meera (General Medicine)
    u1 = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"email": "dr.meera.geeni@example.com", "password": "DoctorPass123!", "full_name": "Dr. Meera", "role": "doctor"},
    ).json()
    d1 = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "user_id": u1["id"],
            "hospital_id": hosp["id"],
            "department_id": dept_gp["id"],
            "specialization": "General Medicine",
            "registration_number": "KMC-G101",
            "consultation_fee": "350.00",
        },
    ).json()
    d1_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'dr.meera.geeni@example.com', 'password': 'DoctorPass123!'}).json()['access_token']}"
    }

    # Doctor 2: Dr. Vikram (Cardiology)
    u2 = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"email": "dr.vikram.geeni@example.com", "password": "DoctorPass123!", "full_name": "Dr. Vikram", "role": "doctor"},
    ).json()
    d2 = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "user_id": u2["id"],
            "hospital_id": hosp["id"],
            "department_id": dept_cardio["id"],
            "specialization": "Cardiology",
            "registration_number": "KMC-G102",
            "consultation_fee": "700.00",
        },
    ).json()
    d2_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'dr.vikram.geeni@example.com', 'password': 'DoctorPass123!'}).json()['access_token']}"
    }

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).date()
    t_11am = datetime.combine(tomorrow, datetime.min.time(), tzinfo=timezone.utc).replace(hour=11, minute=0)
    t_04pm = datetime.combine(tomorrow, datetime.min.time(), tzinfo=timezone.utc).replace(hour=16, minute=0)

    slot_meera_11 = client.post(
        "/api/v1/doctors/me/availability",
        headers=d1_headers,
        json={"start_time": t_11am.isoformat(), "end_time": (t_11am + timedelta(minutes=30)).isoformat()},
    ).json()
    slot_meera_16 = client.post(
        "/api/v1/doctors/me/availability",
        headers=d1_headers,
        json={"start_time": t_04pm.isoformat(), "end_time": (t_04pm + timedelta(minutes=30)).isoformat()},
    ).json()
    slot_vikram_11 = client.post(
        "/api/v1/doctors/me/availability",
        headers=d2_headers,
        json={"start_time": t_11am.isoformat(), "end_time": (t_11am + timedelta(minutes=30)).isoformat()},
    ).json()

    return {
        "hospital_id": hosp["id"],
        "dr_meera_id": d1["id"],
        "dr_vikram_id": d2["id"],
        "slot_meera_11_id": slot_meera_11["id"],
        "slot_meera_16_id": slot_meera_16["id"],
        "slot_vikram_11_id": slot_vikram_11["id"],
    }


def _chat(client: TestClient, headers: dict[str, str], message: str, language: str = "en", session_id: str | None = None) -> dict:
    payload: dict = {"message": message, "language": language}
    if session_id:
        payload["session_id"] = session_id
    resp = client.post("/api/v1/ai/geeni/chat", headers=headers, json=payload)
    assert resp.status_code == 200
    return resp.json()


def test_doctor_availability_queries_never_return_appointment_history(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    env = _seed_doctors_and_slots(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "avail.geeni@example.com", "Avail Patient")

    # Create an existing appointment first to ensure availability questions don't leak it
    appt = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": env["hospital_id"],
            "doctor_id": env["dr_vikram_id"],
            "slot_id": env["slot_vikram_11_id"],
            "payment_mode": "pay_at_hospital",
        },
    ).json()
    client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=p_headers)

    # 1. "Is a doctor available?" must not return appointment history
    r1 = _chat(client, p_headers, "Is a doctor available?")
    assert r1["intent"] == "CHECK_DOCTOR_AVAILABILITY"
    assert r1["workflow_state"] == "IDLE"
    assert appt["reference_code"] not in r1["reply"]
    assert "Dr. Meera" in r1["reply"]

    # 2. "Which doctors are available tomorrow?" must invoke availability discovery
    r2 = _chat(client, p_headers, "Which doctors are available tomorrow?")
    assert r2["intent"] in {"CHECK_DOCTOR_AVAILABILITY", "CHECK_APPOINTMENT_AVAILABILITY"}
    assert len(r2["data"]["slots"]) >= 1
    assert appt["reference_code"] not in r2["reply"]

    # 3. "Is Dr. Meera available at 11 AM?" must check the requested slot
    r3 = _chat(client, p_headers, "Is Dr. Meera available at 11 AM?")
    assert r3["intent"] == "CHECK_APPOINTMENT_AVAILABILITY"
    assert r3["data"]["availability_type"] == "appointment_slot_availability"
    assert len(r3["data"]["slots"]) == 1
    assert r3["data"]["slots"][0]["doctor_id"] == env["dr_meera_id"]


def test_strict_appointment_intent_separation_and_existing_appointments(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    env = _seed_doctors_and_slots(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "intents.geeni@example.com", "Intent Patient")

    appt = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": env["hospital_id"],
            "doctor_id": env["dr_vikram_id"],
            "slot_id": env["slot_vikram_11_id"],
            "payment_mode": "pay_at_hospital",
        },
    ).json()
    client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=p_headers)

    # 4. "Book an appointment" must start a new booking workflow
    r_book = _chat(client, p_headers, "Hey Geeni, book an appointment.")
    assert r_book["intent"] == "BOOK_APPOINTMENT"
    assert r_book["workflow_state"] == "COLLECTING_SPECIALTY"
    assert appt["reference_code"] not in r_book["reply"]

    # 5. "Book another appointment" must start a new booking workflow even with existing appointments
    r_another = _chat(client, p_headers, "Book another appointment.")
    assert r_another["intent"] == "BOOK_APPOINTMENT"
    assert r_another["workflow_state"] == "COLLECTING_SPECIALTY"
    assert appt["reference_code"] not in r_another["reply"]

    # 6. "Show my appointments" must retrieve existing appointments & stay IDLE
    r_list = _chat(client, p_headers, "Show my appointments.")
    assert r_list["intent"] == "LIST_MY_APPOINTMENTS"
    assert r_list["workflow_state"] == "IDLE"
    assert appt["reference_code"] in r_list["reply"]

    # 7. "What is my next appointment?" must retrieve the next appointment
    r_next = _chat(client, p_headers, "What is my next appointment?")
    assert r_next["intent"] == "GET_NEXT_APPOINTMENT"
    assert appt["reference_code"] in r_next["reply"]

    # 8. "Cancel my appointment" must start cancellation, not booking
    r_cancel = _chat(client, p_headers, "Cancel my appointment.")
    assert r_cancel["intent"] == "CANCEL_APPOINTMENT"
    assert r_cancel["workflow_state"] == "CANCELLING_APPOINTMENT"

    # 9. "Reschedule my appointment" must start rescheduling
    r_resched = _chat(client, p_headers, "Reschedule my appointment.")
    assert r_resched["intent"] == "RESCHEDULE_APPOINTMENT"
    assert r_resched["workflow_state"] == "RESCHEDULING_APPOINTMENT"

    # Status check
    r_status = _chat(client, p_headers, "Is my appointment confirmed?")
    assert r_status["intent"] == "CHECK_APPOINTMENT_STATUS"
    assert "confirmed" in r_status["reply"].lower()


def test_multiturn_booking_context_retention_ordinal_selection_and_backend_verification(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _seed_doctors_and_slots(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "flow.geeni@example.com", "Flow Patient")

    # Multi-turn flow: Book -> General physician -> Tomorrow -> 11 AM -> The first one -> Yes, book it
    s1 = _chat(client, p_headers, "Book an appointment.")
    sid = s1["session_id"]
    assert s1["workflow_state"] == "COLLECTING_SPECIALTY"

    s2 = _chat(client, p_headers, "General physician.", session_id=sid)
    assert s2["workflow_state"] == "COLLECTING_DATE"

    s3 = _chat(client, p_headers, "Tomorrow.", session_id=sid)
    assert s3["workflow_state"] == "COLLECTING_TIME"

    s4 = _chat(client, p_headers, "11 AM.", session_id=sid)
    assert s4["workflow_state"] == "SELECTING_SLOT"
    assert len(s4["data"]["slots"]) == 1
    assert "Dr. Meera" in s4["reply"]

    # 11. "the first one" refers to the actual previously returned slot
    s5 = _chat(client, p_headers, "The first one.", session_id=sid)
    assert s5["workflow_state"] == "AWAITING_CONFIRMATION"
    assert s5["data"]["selected_slot"]["doctor_name"] == "Dr. Meera"

    # Confirm booking -> creates real Appointment record in backend
    s6 = _chat(client, p_headers, "Yes, book it.", session_id=sid)
    assert s6["workflow_state"] == "BOOKED"
    ref_code = s6["data"]["reference_code"]
    assert ref_code.startswith("APT-")

    appts = client.get("/api/v1/appointments/", headers=p_headers).json()
    assert any(a["reference_code"] == ref_code and a["status"] == "confirmed" for a in appts)

    # 10. Selecting a doctor retains that selection in subsequent messages
    d1 = _chat(client, p_headers, "Book an appointment with Dr. Meera")
    dsid = d1["session_id"]
    assert d1["workflow_state"] == "COLLECTING_DATE"
    d2 = _chat(client, p_headers, "Tomorrow", session_id=dsid)
    assert d2["workflow_state"] == "COLLECTING_TIME"
    d3 = _chat(client, p_headers, "4 PM", session_id=dsid)
    assert d3["workflow_state"] == "SELECTING_SLOT"
    assert d3["data"]["slots"][0]["doctor_name"] == "Dr. Meera"

    # 12. Booking must not be reported successful before backend confirms it
    d4 = _chat(client, p_headers, "The first one", session_id=dsid)
    assert d4["workflow_state"] == "AWAITING_CONFIRMATION"
    with patch("app.services.geeni_service.create_pending_appointment", side_effect=ConflictError("Slot taken")):
        d5 = _chat(client, p_headers, "Yes, book it", session_id=dsid)
    assert d5["workflow_state"] == "BOOKING_FAILED"
    assert "could not be completed" in d5["reply"].lower()


def test_multilingual_english_hindi_kannada_requests(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    _seed_doctors_and_slots(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "multi.geeni@example.com", "Multi Patient")

    # 13. Hindi & Kannada availability, listing, and booking
    hi_avail = _chat(client, p_headers, "क्या डॉक्टर उपलब्ध हैं?", language="hi")
    assert hi_avail["intent"] == "CHECK_DOCTOR_AVAILABILITY"
    assert hi_avail["workflow_state"] == "IDLE"

    hi_book = _chat(client, p_headers, "मुझे अपॉइंटमेंट बुक करना है", language="hi")
    assert hi_book["intent"] == "BOOK_APPOINTMENT"
    assert hi_book["workflow_state"] == "COLLECTING_SPECIALTY"

    hi_list = _chat(client, p_headers, "मेरे अपॉइंटमेंट दिखाओ", language="hi")
    assert hi_list["intent"] == "LIST_MY_APPOINTMENTS"

    kn_avail = _chat(client, p_headers, "ವೈದ್ಯರು ಲಭ್ಯವಿದ್ದಾರೆಯೇ?", language="kn")
    assert kn_avail["intent"] == "CHECK_DOCTOR_AVAILABILITY"
    assert kn_avail["workflow_state"] == "IDLE"

    kn_book = _chat(client, p_headers, "ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ಬುಕ್ ಮಾಡಿ", language="kn")
    assert kn_book["intent"] == "BOOK_APPOINTMENT"
    assert kn_book["workflow_state"] == "COLLECTING_SPECIALTY"

    kn_list = _chat(client, p_headers, "ನನ್ನ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್‌ಗಳನ್ನು ತೋರಿಸಿ", language="kn")
    assert kn_list["intent"] == "LIST_MY_APPOINTMENTS"
