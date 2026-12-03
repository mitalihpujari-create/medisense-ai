"""Tests for appointment workflow, server-side payments, Razorpay HMAC, and QR validation."""

from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import create_qr_token
from app.tests.conftest import register_and_login_patient


def _bootstrap_booking_entities(client: TestClient, admin_headers: dict[str, str]) -> dict:
    hosp = client.post(
        "/api/v1/admin/hospitals",
        headers=admin_headers,
        json={"name": "Apollo Test Clinic", "code": "ATC-01", "city": "Pune", "latitude": 18.5204, "longitude": 73.8567},
    ).json()

    dept = client.post(
        f"/api/v1/admin/hospitals/{hosp['id']}/departments",
        headers=admin_headers,
        json={"name": "General Medicine", "code": "GEN"},
    ).json()

    doc_user = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"email": "doc.book@medisense.example.com", "password": "DoctorPass123!", "full_name": "Dr. Arjun", "role": "doctor"},
    ).json()
    doc = client.post(
        "/api/v1/admin/doctors",
        headers=admin_headers,
        json={
            "user_id": doc_user["id"],
            "hospital_id": hosp["id"],
            "department_id": dept["id"],
            "specialization": "General Physician",
            "registration_number": "MMC-55441",
            "consultation_fee": "400.00",
        },
    ).json()
    doc_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'doc.book@medisense.example.com', 'password': 'DoctorPass123!'}).json()['access_token']}"
    }

    staff_user = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"email": "desk@medisense.example.com", "password": "StaffPass123!", "full_name": "Front Desk", "role": "receptionist"},
    ).json()
    client.post(
        "/api/v1/admin/staff/hospital",
        headers=admin_headers,
        json={"user_id": staff_user["id"], "hospital_id": hosp["id"], "staff_code": "REC-01", "title": "Receptionist"},
    )
    staff_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'desk@medisense.example.com', 'password': 'StaffPass123!'}).json()['access_token']}"
    }

    t0 = datetime.now(timezone.utc) + timedelta(days=1)
    slot1 = client.post(
        "/api/v1/doctors/me/availability",
        headers=doc_headers,
        json={"start_time": t0.isoformat(), "end_time": (t0 + timedelta(minutes=30)).isoformat()},
    ).json()
    slot2 = client.post(
        "/api/v1/doctors/me/availability",
        headers=doc_headers,
        json={"start_time": (t0 + timedelta(hours=1)).isoformat(), "end_time": (t0 + timedelta(hours=1, minutes=30)).isoformat()},
    ).json()

    return {
        "hospital_id": hosp["id"],
        "department_id": dept["id"],
        "doctor_id": doc["id"],
        "doc_headers": doc_headers,
        "staff_headers": staff_headers,
        "slot1_id": slot1["id"],
        "slot2_id": slot2["id"],
    }


def test_online_appointment_sandbox_payment_qr_and_checkin(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    env = _bootstrap_booking_entities(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "pay_patient@example.com", "Pay Patient")

    # 1. Create pending online appointment
    appt_resp = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": env["hospital_id"],
            "doctor_id": env["doctor_id"],
            "department_id": env["department_id"],
            "slot_id": env["slot1_id"],
            "payment_mode": "online",
            "reason": "Fever and fatigue",
        },
    )
    assert appt_resp.status_code == 201
    appt = appt_resp.json()
    assert appt["status"] == "pending"

    # Double-booking same slot fails with 409
    dup_slot = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": env["hospital_id"],
            "doctor_id": env["doctor_id"],
            "slot_id": env["slot1_id"],
            "payment_mode": "online",
        },
    )
    assert dup_slot.status_code == 409

    # Cannot confirm online appointment before server payment verification
    premature_confirm = client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=p_headers)
    assert premature_confirm.status_code == 422

    # 2. Server-side payment order creation (sandbox mode)
    order_resp = client.post(
        "/api/v1/payments/orders",
        headers=p_headers,
        json={"appointment_id": appt["id"]},
    )
    assert order_resp.status_code == 201
    order_data = order_resp.json()
    txn = order_data["transaction"]
    assert txn["provider"] == "sandbox"
    assert txn["is_sandbox"] is True
    assert order_data["checkout_payload"]["is_sandbox"] is True

    # Tampered sandbox token must fail
    bad_sbx = client.post(
        "/api/v1/payments/sandbox/confirm",
        headers=p_headers,
        json={"payment_transaction_id": txn["id"], "sandbox_token": "fake-token-123456", "simulate_failure": False},
    )
    assert bad_sbx.status_code == 422

    # Valid server-issued sandbox token verifies payment and confirms appointment
    good_sbx = client.post(
        "/api/v1/payments/sandbox/confirm",
        headers=p_headers,
        json={
            "payment_transaction_id": txn["id"],
            "sandbox_token": order_data["checkout_payload"]["sandbox_token"],
            "simulate_failure": False,
        },
    )
    assert good_sbx.status_code == 200
    assert good_sbx.json()["status"] == "verified"

    appt_after = client.get(f"/api/v1/appointments/{appt['id']}", headers=p_headers).json()
    assert appt_after["status"] == "confirmed"

    # 3. Separate appointment QR and payment QR with purpose enforcement
    appt_qr = client.get(f"/api/v1/appointments/{appt['id']}/qr", headers=p_headers).json()
    pay_qr = client.get(f"/api/v1/payments/{txn['id']}/qr", headers=p_headers).json()
    assert appt_qr["purpose"] == "appointment"
    assert pay_qr["purpose"] == "payment"
    assert appt_qr["qr_image_data_uri"].startswith("data:image/png;base64,")

    # Verify QR token payload contains no patient medical records or PII
    import jwt as pyjwt
    decoded_qr = pyjwt.decode(appt_qr["qr_token"], settings.QR_SIGNING_SECRET, algorithms=[settings.JWT_ALGORITHM])
    assert set(decoded_qr.keys()) == {"jti", "purpose", "ref_id", "ref_code", "nonce", "iat", "exp"}

    # Payment QR rejected by appointment QR verifier and vice versa
    mismatch_1 = client.post(
        "/api/v1/appointments/verify-qr",
        headers=env["staff_headers"],
        json={"qr_token": pay_qr["qr_token"], "mark_checked_in": True},
    )
    assert mismatch_1.status_code == 422

    mismatch_2 = client.post(
        "/api/v1/payments/verify-qr",
        headers=env["staff_headers"],
        json={"qr_token": appt_qr["qr_token"]},
    )
    assert mismatch_2.status_code == 422

    # Expired QR token rejected
    expired_token, _, _ = create_qr_token(
        purpose="appointment",
        reference_id=appt["id"],
        reference_code=appt["reference_code"],
        expires_minutes=-5,
    )
    assert (
        client.post(
            "/api/v1/appointments/verify-qr",
            headers=env["staff_headers"],
            json={"qr_token": expired_token, "mark_checked_in": False},
        ).status_code
        == 422
    )

    # Valid payment QR verifies cleanly
    ok_pay_qr = client.post(
        "/api/v1/payments/verify-qr",
        headers=env["staff_headers"],
        json={"qr_token": pay_qr["qr_token"]},
    )
    assert ok_pay_qr.status_code == 200
    assert ok_pay_qr.json()["valid"] is True

    # Valid appointment QR checks in patient and cannot be reused once consumed
    checkin = client.post(
        "/api/v1/appointments/verify-qr",
        headers=env["staff_headers"],
        json={"qr_token": appt_qr["qr_token"], "mark_checked_in": True},
    )
    assert checkin.status_code == 200
    assert checkin.json()["status"] == "checked_in"

    reuse = client.post(
        "/api/v1/appointments/verify-qr",
        headers=env["staff_headers"],
        json={"qr_token": appt_qr["qr_token"], "mark_checked_in": True},
    )
    assert reuse.status_code == 422


def test_pay_at_hospital_reschedule_cancel_and_razorpay_webhook_signature(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    env = _bootstrap_booking_entities(client, admin_headers)
    p_headers, _ = register_and_login_patient(client, "hosp_pay@example.com", "Walk-In Patient")

    # Book pay_at_hospital and confirm
    appt = client.post(
        "/api/v1/appointments/",
        headers=p_headers,
        json={
            "hospital_id": env["hospital_id"],
            "doctor_id": env["doctor_id"],
            "slot_id": env["slot1_id"],
            "payment_mode": "pay_at_hospital",
        },
    ).json()
    confirmed = client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=p_headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "confirmed"

    # Reschedule to slot2
    rescheduled = client.post(
        f"/api/v1/appointments/{appt['id']}/reschedule",
        headers=p_headers,
        json={"new_slot_id": env["slot2_id"], "reason": "Travel delay"},
    )
    assert rescheduled.status_code == 200
    new_appt = rescheduled.json()
    assert new_appt["rescheduled_from_id"] == appt["id"]
    assert new_appt["status"] == "confirmed"

    # Cancel replacement appointment -> slot2 becomes available again
    cancelled = client.post(
        f"/api/v1/appointments/{new_appt['id']}/cancel",
        headers=p_headers,
        json={"reason": "No longer needed"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    avail = client.get(
        f"/api/v1/hospitals/{env['hospital_id']}/doctors/{env['doctor_id']}/availability"
    ).json()
    assert len(avail) == 2

    # Razorpay webhook signature validation
    settings.RAZORPAY_WEBHOOK_SECRET = "test_rzp_webhook_secret"
    body = json.dumps({"event": "payment.captured", "event_id": "evt_123", "payload": {"payment": {"entity": {"id": "pay_1"}}}}).encode("utf-8")
    valid_sig = hmac.new(settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), body, hashlib.sha256).hexdigest()

    bad_wh = client.post(
        "/api/v1/payments/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": "bad_sig", "Content-Type": "application/json"},
    )
    assert bad_wh.status_code == 422

    good_wh = client.post(
        "/api/v1/payments/webhooks/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": valid_sig, "Content-Type": "application/json"},
    )
    assert good_wh.status_code == 200
    assert good_wh.json()["received"] is True
