"""Tests for pharmacy order lifecycle, Hospital Connect, locations, and admin boundaries."""

from fastapi.testclient import TestClient

from app.main import app as fastapi_app
from app.tests.conftest import register_and_login_patient


def test_pharmacy_order_lifecycle_and_invalid_transitions(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    pharm = client.post(
        "/api/v1/admin/pharmacies",
        headers=admin_headers,
        json={
            "name": "Nexora MedPlus",
            "code": "PHM-01",
            "city": "Bengaluru",
            "postal_code": "560001",
            "service_areas": ["560001", "560002"],
            "supports_pickup": True,
            "supports_delivery": True,
        },
    ).json()

    staff_user = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={
            "email": "pharmacist@medisense.example.com",
            "password": "PharmPass123!",
            "full_name": "Riya Pharmacist",
            "role": "pharmacy_staff",
        },
    ).json()
    client.post(
        "/api/v1/admin/staff/pharmacy",
        headers=admin_headers,
        json={"user_id": staff_user["id"], "pharmacy_id": pharm["id"], "license_number": "KPC-1001"},
    )
    pharm_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'pharmacist@medisense.example.com', 'password': 'PharmPass123!'}).json()['access_token']}"
    }
    p_headers, _ = register_and_login_patient(client, "rx_patient@example.com", "Rx Patient")

    # Outside service area fails validation
    out_area = client.post(
        "/api/v1/pharmacies/orders",
        headers=p_headers,
        json={
            "pharmacy_id": pharm["id"],
            "fulfillment_type": "delivery",
            "delivery_address": "12 MG Road",
            "delivery_postal_code": "999999",
            "items": [{"medicine_name": "Paracetamol 500mg", "quantity": 1}],
        },
    )
    assert out_area.status_code == 422

    # Valid delivery order starts in AWAITING_PHARMACIST_REVIEW
    order_resp = client.post(
        "/api/v1/pharmacies/orders",
        headers=p_headers,
        json={
            "pharmacy_id": pharm["id"],
            "fulfillment_type": "delivery",
            "delivery_address": "12 MG Road",
            "delivery_postal_code": "560001",
            "requires_pharmacist_review": True,
            "items": [{"medicine_name": "Paracetamol 500mg", "dosage": "500mg", "quantity": 2}],
        },
    )
    assert order_resp.status_code == 201
    order = order_resp.json()
    assert order["status"] == "AWAITING_PHARMACIST_REVIEW"

    # Cannot skip straight to DELIVERED
    skip = client.patch(
        f"/api/v1/pharmacies/staff/orders/{order['id']}/status",
        headers=pharm_headers,
        json={"status": "DELIVERED"},
    )
    assert skip.status_code == 422

    # Pharmacist approves -> CONFIRMED
    reviewed = client.post(
        f"/api/v1/pharmacies/staff/orders/{order['id']}/review",
        headers=pharm_headers,
        json={"approved": True, "notes": "Prescription verified"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "CONFIRMED"

    # CONFIRMED -> PREPARING
    assert (
        client.patch(
            f"/api/v1/pharmacies/staff/orders/{order['id']}/status",
            headers=pharm_headers,
            json={"status": "PREPARING"},
        ).json()["status"]
        == "PREPARING"
    )

    # Delivery order cannot transition to READY_FOR_PICKUP
    wrong_fulfill = client.patch(
        f"/api/v1/pharmacies/staff/orders/{order['id']}/status",
        headers=pharm_headers,
        json={"status": "READY_FOR_PICKUP"},
    )
    assert wrong_fulfill.status_code == 422

    # PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
    assert (
        client.patch(
            f"/api/v1/pharmacies/staff/orders/{order['id']}/status",
            headers=pharm_headers,
            json={"status": "OUT_FOR_DELIVERY"},
        ).json()["status"]
        == "OUT_FOR_DELIVERY"
    )
    assert (
        client.patch(
            f"/api/v1/pharmacies/staff/orders/{order['id']}/status",
            headers=pharm_headers,
            json={"status": "DELIVERED"},
        ).json()["status"]
        == "DELIVERED"
    )

    # Terminal DELIVERED cannot be cancelled
    assert (
        client.post(f"/api/v1/pharmacies/orders/{order['id']}/cancel", headers=p_headers).status_code
        == 422
    )


def test_hospital_connect_location_directions_and_admin_boundaries(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    hosp = client.post(
        "/api/v1/admin/hospitals",
        headers=admin_headers,
        json={
            "name": "City General",
            "code": "CGH-01",
            "city": "Bengaluru",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "emergency_services": True,
        },
    ).json()

    staff_user = client.post(
        "/api/v1/admin/users",
        headers=admin_headers,
        json={"email": "rec@medisense.example.com", "password": "StaffPass123!", "full_name": "Reception", "role": "receptionist"},
    ).json()
    client.post(
        "/api/v1/admin/staff/hospital",
        headers=admin_headers,
        json={"user_id": staff_user["id"], "hospital_id": hosp["id"], "staff_code": "REC-CGH"},
    )
    staff_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'rec@medisense.example.com', 'password': 'StaffPass123!'}).json()['access_token']}"
    }
    p_headers, _ = register_and_login_patient(client, "connect_pat@example.com", "Connect Patient")

    # Nearby registered hospital search (skipping external network call) & directions
    nearby = client.get(
        "/api/v1/hospitals/nearby",
        params={"lat": 12.9716, "lon": 77.5946, "radius_km": 5, "include_external": False},
    )
    assert nearby.status_code == 200
    assert len(nearby.json()["registered_hospitals"]) == 1
    assert nearby.json()["registered_hospitals"][0]["opening_hours"] is None  # never fabricated

    dirs = client.get(f"/api/v1/hospitals/{hosp['id']}/directions", params={"origin_lat": 12.95, "origin_lon": 77.58})
    assert dirs.status_code == 200
    assert "openstreetmap.org/directions" in dirs.json()["openstreetmap_directions_url"]

    # Enquiry & AI receptionist staff handoff
    enq = client.post(
        "/api/v1/hospital-connect/enquiries",
        headers=p_headers,
        json={
            "hospital_id": hosp["id"],
            "channel": "ai_receptionist",
            "category": "billing",
            "subject": "Insurance desk timing",
            "message": "Is the TPA desk open today?",
        },
    )
    assert enq.status_code == 201
    enq_id = enq.json()["id"]

    handoff = client.post(
        "/api/v1/hospital-connect/handoffs",
        headers=p_headers,
        json={"hospital_id": hosp["id"], "enquiry_id": enq_id, "reason": "Complex billing question"},
    )
    assert handoff.status_code == 201
    handoff_id = handoff.json()["id"]

    # Receptionist accepts handoff & issues queue ticket
    assert (
        client.patch(
            f"/api/v1/hospital-connect/handoffs/{handoff_id}",
            headers=staff_headers,
            json={"status": "accepted"},
        ).json()["status"]
        == "accepted"
    )
    ticket = client.post(
        "/api/v1/hospital-connect/queue",
        headers=staff_headers,
        json={"hospital_id": hosp["id"], "priority": "urgent"},
    )
    assert ticket.status_code == 201
    assert ticket.json()["token_number"] == 1

    # Admin analytics, audit logs, system config
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_hospitals"] >= 1

    cfg = client.put(
        "/api/v1/admin/config/appointment_hold_minutes",
        headers=admin_headers,
        json={"value": {"minutes": 15}, "description": "Pending booking hold timeout"},
    )
    assert cfg.status_code == 200
    assert len(client.get("/api/v1/admin/audit-logs", headers=admin_headers).json()) >= 1

    # Verify admin router does NOT expose any medical-record routes
    openapi_paths = list(fastapi_app.openapi()["paths"].keys())
    admin_paths = [p for p in openapi_paths if p.startswith("/api/v1/admin")]
    assert len(admin_paths) >= 10
    assert not any("medical" in p or "records" in p or "emergency-card" in p for p in admin_paths)
