"""Pytest fixtures for isolated database and FastAPI TestClient execution."""

from collections.abc import Generator
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
import app.models  # noqa: F401
from app.models.enums import UserRole
from app.models.user import User


@pytest.fixture(autouse=True)
def _test_settings(tmp_path: Path) -> Generator[None, None, None]:
    prev_upload = settings.UPLOAD_DIR
    settings.UPLOAD_DIR = str(tmp_path / "uploads")
    settings.JWT_SECRET_KEY = "test-jwt-secret-key-for-pytest-only-32bytes"
    settings.QR_SIGNING_SECRET = "test-qr-secret-key-for-pytest-only-32bytes"
    settings.ALLOW_SANDBOX_PAYMENTS = True
    settings.RAZORPAY_KEY_ID = ""
    settings.RAZORPAY_KEY_SECRET = ""
    settings.RAZORPAY_WEBHOOK_SECRET = ""
    yield
    settings.UPLOAD_DIR = prev_upload


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    fastapi_app.dependency_overrides[get_db] = _override_get_db
    with TestClient(fastapi_app) as test_client:
        yield test_client
    fastapi_app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(client: TestClient, db_session: Session) -> dict[str, str]:
    admin = User(
        email="admin@medisense.example.com",
        full_name="Platform Admin",
        password_hash=hash_password("AdminPass123!"),
        role=UserRole.ADMIN.value,
        is_active=True,
        is_verified=True,
    )
    db_session.add(admin)
    db_session.commit()

    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@medisense.example.com", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def register_and_login_patient(client: TestClient, email: str, full_name: str = "Test Patient") -> tuple[dict[str, str], dict]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "PatientPass123!",
            "full_name": full_name,
            "phone": "+919876543210",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]
