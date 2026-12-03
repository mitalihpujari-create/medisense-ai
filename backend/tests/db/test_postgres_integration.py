"""Live PostgreSQL integration tests for migrations, relationships, constraints, and seed."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.db.seed import seed_demo_data
from app.db.session import check_database_connection
from app.models import (
    Appointment,
    ConsentGrant,
    Hospital,
    PatientProfile,
    PaymentTransaction,
    Pharmacy,
    PharmacyOrder,
    User,
)
from app.models.enums import ConsentScope, FulfillmentType


def _alembic_config(db_url: str) -> Config:
    backend_dir = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


@pytest.fixture(scope="module")
def migrated_pg_url(pg_engine, pg_database_url: str) -> str:
    """Apply Alembic migrations cleanly to the test PostgreSQL database."""
    cfg = _alembic_config(pg_database_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    return pg_database_url


def test_postgres_connection_healthcheck(pg_engine) -> None:
    assert check_database_connection(pg_engine) is True


def test_alembic_upgrade_downgrade_roundtrip(pg_database_url: str, pg_engine) -> None:
    cfg = _alembic_config(pg_database_url)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


def test_demo_seed_is_idempotent_and_populates_relationships(
    migrated_pg_url: str, pg_session
) -> None:
    first = seed_demo_data(pg_session)
    second = seed_demo_data(pg_session)
    assert first == second

    patient_user = pg_session.scalar(
        select(User).where(User.email == "patient.aarav.demo@medisense.example")
    )
    assert patient_user is not None
    assert patient_user.patient_profile is not None
    assert patient_user.patient_profile.is_demo is True
    assert len(patient_user.patient_profile.appointments) >= 1
    assert len(patient_user.patient_profile.consent_grants) >= 1


def test_payment_and_consent_integrity_constraints(migrated_pg_url: str, pg_session) -> None:
    seed_demo_data(pg_session)
    patient = pg_session.scalar(
        select(PatientProfile).where(PatientProfile.is_demo.is_(True))
    )
    appt = pg_session.scalar(select(Appointment))
    pharmacy = pg_session.scalar(select(Pharmacy))
    assert patient is not None and appt is not None and pharmacy is not None

    order = PharmacyOrder(
        order_number=f"TEST-ORD-{uuid.uuid4().hex[:8]}",
        patient_id=patient.id,
        pharmacy_id=pharmacy.id,
        fulfillment_type=FulfillmentType.PICKUP,
        subtotal_minor=1000,
        delivery_fee_minor=0,
        total_minor=1000,
    )
    pg_session.add(order)
    pg_session.flush()

    # Payment cannot target both appointment and pharmacy_order simultaneously
    invalid_payment = PaymentTransaction(
        transaction_reference=f"TXN-INVALID-{uuid.uuid4().hex[:8]}",
        user_id=patient.user_id,
        appointment_id=appt.id,
        pharmacy_order_id=order.id,
        provider="demo_gateway",
        amount_minor=5000,
        currency="INR",
    )
    pg_session.add(invalid_payment)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()

    # Consent must specify exactly one grantee
    invalid_consent = ConsentGrant(
        patient_id=patient.id,
        scope=ConsentScope.MEDICAL_REPORTS,
        purpose="Missing grantee test",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    pg_session.add(invalid_consent)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()
