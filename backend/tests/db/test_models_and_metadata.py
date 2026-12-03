"""Offline tests for SQLAlchemy models, mappers, schemas, security, and migrations."""

from __future__ import annotations

import ast
from pathlib import Path

from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable

from app.core.security import hash_password, verify_password
from app.db.base import Base
import app.models  # noqa: F401
from app.schemas import PaymentMethodCreate, PaymentMethodRead, UserRead

EXPECTED_TABLES = {
    "users",
    "roles",
    "user_roles",
    "patient_profiles",
    "doctor_profiles",
    "hospital_staff_profiles",
    "pharmacy_staff_profiles",
    "hospitals",
    "hospital_departments",
    "hospital_doctors",
    "doctor_availability",
    "pharmacies",
    "pharmacy_service_areas",
    "medical_reports",
    "extracted_report_data",
    "symptom_assessments",
    "triage_results",
    "consultations",
    "clinical_notes",
    "prescriptions",
    "prescription_items",
    "health_timeline",
    "emergency_health_cards",
    "appointment_slots",
    "appointments",
    "appointment_status_history",
    "check_in_records",
    "queue_entries",
    "payment_methods",
    "payment_transactions",
    "payment_webhooks",
    "pharmacy_orders",
    "pharmacy_order_items",
    "prescription_review_records",
    "order_status_history",
    "consent_grants",
    "consent_history",
    "access_audit_logs",
    "chat_sessions",
    "chat_messages",
    "assistant_action_logs",
    "receptionist_calls",
    "receptionist_enquiries",
    "receptionist_handoffs",
    "notifications",
    "notification_preferences",
    "reminders",
    "feedback",
}


def test_all_expected_tables_registered() -> None:
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_all_mappers_and_relationships_configure_cleanly() -> None:
    configure_mappers()


def test_every_table_has_pk_and_compiles_for_postgresql() -> None:
    pg_dialect = postgresql.dialect()
    for table_name, table in Base.metadata.tables.items():
        assert len(table.primary_key.columns) >= 1, f"{table_name} missing primary key"
        ddl = str(CreateTable(table).compile(dialect=pg_dialect))
        assert f"CREATE TABLE {table_name}" in ddl


def test_security_invariants_in_models_and_schemas() -> None:
    # Password hashing never stores plaintext
    hashed = hash_password("TestSecret!123")
    assert "TestSecret!123" not in hashed
    assert verify_password("TestSecret!123", hashed)
    assert not verify_password("WrongPassword", hashed)

    # UserRead schema never exposes password_hash
    assert "password_hash" not in UserRead.model_fields

    # PaymentMethod schemas & table never include raw card PAN or CVV
    forbidden_card_fields = {"card_number", "pan", "raw_card_number", "cvv", "cvc"}
    pm_table_cols = set(Base.metadata.tables["payment_methods"].columns.keys())
    assert forbidden_card_fields.isdisjoint(pm_table_cols)
    assert forbidden_card_fields.isdisjoint(set(PaymentMethodCreate.model_fields.keys()))
    assert forbidden_card_fields.isdisjoint(set(PaymentMethodRead.model_fields.keys()))


def test_initial_migration_covers_all_tables() -> None:
    migration_path = (
        Path(__file__).resolve().parents[2]
        / "alembic"
        / "versions"
        / "0001_initial_schema.py"
    )
    source = migration_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    func_names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert {"upgrade", "downgrade"}.issubset(func_names)

    for table_name in EXPECTED_TABLES:
        assert f'"{table_name}"' in source, f"Missing {table_name} in 0001_initial_schema.py"
