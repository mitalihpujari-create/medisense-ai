"""Tests for authentication, JWT logout revocation, password hashing, and RBAC."""

from fastapi.testclient import TestClient

from app.tests.conftest import register_and_login_patient


def test_patient_registration_login_logout_and_revocation(client: TestClient) -> None:
    headers, user = register_and_login_patient(client, "alice@example.com", "Alice Patient")
    assert user["role"] == "patient"
    assert "password_hash" not in user

    # Duplicate email fails with 409
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "PatientPass123!", "full_name": "Alice Dup"},
    )
    assert dup.status_code == 409

    # /me succeeds with valid token
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    # Logout revokes current token
    logout = client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 200

    revoked_me = client.get("/api/v1/auth/me", headers=headers)
    assert revoked_me.status_code == 401

    # Login with wrong password fails
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Login with right password succeeds
    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "PatientPass123!"},
    )
    assert good_login.status_code == 200


def test_rbac_blocks_patient_from_admin_doctor_and_pharmacy_routes(client: TestClient) -> None:
    headers, _ = register_and_login_patient(client, "bob@example.com", "Bob Patient")

    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/analytics", headers=headers).status_code == 403
    assert client.get("/api/v1/doctors/me/profile", headers=headers).status_code == 403
    assert client.get("/api/v1/pharmacies/staff/orders", headers=headers).status_code == 403
    assert client.get("/api/v1/hospital-connect/appointments/lookup", headers=headers).status_code == 403
    assert client.get("/api/v1/auth/me").status_code == 401
