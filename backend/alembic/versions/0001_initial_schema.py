"""Initial MediSense AI PostgreSQL schema.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-03 17:25:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enum(name: str, *values: str) -> postgresql.ENUM:
    return postgresql.ENUM(*values, name=name, create_type=False)


ENUM_TYPES: tuple[postgresql.ENUM, ...] = (
    _enum(
        "account_status_enum",
        "pending_verification",
        "active",
        "suspended",
        "deactivated",
    ),
    _enum("doctor_verification_status_enum", "pending", "verified", "rejected", "suspended"),
    _enum(
        "hospital_staff_role_enum",
        "receptionist",
        "nurse",
        "coordinator",
        "hospital_admin",
    ),
    _enum("pharmacy_staff_role_enum", "pharmacist", "technician", "pharmacy_admin"),
    _enum("facility_type_enum", "hospital", "clinic", "diagnostic_center", "urgent_care"),
    _enum("facility_status_enum", "active", "inactive", "maintenance"),
    _enum("affiliation_status_enum", "active", "on_leave", "inactive"),
    _enum("consultation_mode_enum", "in_person", "telehealth", "both"),
    _enum(
        "report_type_enum",
        "lab",
        "imaging",
        "prescription",
        "discharge_summary",
        "other",
    ),
    _enum("extraction_status_enum", "pending", "processing", "completed", "failed"),
    _enum("assessment_status_enum", "in_progress", "completed", "abandoned"),
    _enum("triage_urgency_enum", "self_care", "routine", "urgent", "emergency"),
    _enum("consultation_status_enum", "scheduled", "in_progress", "completed", "cancelled"),
    _enum("clinical_note_type_enum", "soap", "progress", "prescription_note", "referral"),
    _enum("prescription_status_enum", "draft", "issued", "dispensed", "expired", "cancelled"),
    _enum(
        "timeline_event_type_enum",
        "report_uploaded",
        "symptom_assessment",
        "triage",
        "appointment",
        "consultation",
        "prescription",
        "pharmacy_order",
        "emergency_update",
    ),
    _enum("emergency_card_visibility_enum", "private", "qr_emergency_only"),
    _enum("slot_status_enum", "open", "held", "booked", "blocked", "cancelled"),
    _enum(
        "appointment_status_enum",
        "pending",
        "confirmed",
        "checked_in",
        "in_consultation",
        "completed",
        "cancelled",
        "no_show",
        "rescheduled",
    ),
    _enum("check_in_method_enum", "kiosk", "reception_desk", "mobile_self"),
    _enum("queue_priority_enum", "emergency", "urgent", "standard"),
    _enum("queue_status_enum", "waiting", "called", "in_service", "completed", "skipped"),
    _enum("payment_method_type_enum", "card", "upi", "netbanking", "wallet"),
    _enum(
        "payment_status_enum",
        "initiated",
        "pending",
        "authorized",
        "captured",
        "failed",
        "refunded",
        "partially_refunded",
    ),
    _enum("webhook_processing_status_enum", "received", "processed", "ignored", "failed"),
    _enum("fulfillment_type_enum", "pickup", "delivery"),
    _enum(
        "pharmacy_order_status_enum",
        "draft",
        "submitted",
        "prescription_review",
        "approved",
        "rejected",
        "preparing",
        "ready_for_pickup",
        "out_for_delivery",
        "delivered",
        "picked_up",
        "cancelled",
    ),
    _enum(
        "prescription_review_status_enum",
        "pending",
        "approved",
        "clarification_needed",
        "rejected",
    ),
    _enum(
        "consent_scope_enum",
        "medical_reports",
        "clinical_notes",
        "prescriptions",
        "triage_history",
        "emergency_card",
        "full_record",
    ),
    _enum("consent_status_enum", "active", "expired", "revoked"),
    _enum("consent_action_enum", "granted", "updated", "renewed", "expired", "revoked"),
    _enum(
        "audit_action_enum",
        "view",
        "download",
        "create",
        "update",
        "delete",
        "export",
        "consent_check",
    ),
    _enum("audit_outcome_enum", "allowed", "denied"),
    _enum("assistant_persona_enum", "geeni", "triage_assistant", "receptionist_bot"),
    _enum("communication_channel_enum", "web", "mobile", "voice"),
    _enum("chat_session_status_enum", "active", "closed", "escalated"),
    _enum("chat_sender_type_enum", "user", "assistant", "system", "staff"),
    _enum("assistant_action_status_enum", "proposed", "executed", "failed", "rejected"),
    _enum("call_direction_enum", "inbound", "outbound"),
    _enum("call_status_enum", "ringing", "in_progress", "completed", "missed", "transferred"),
    _enum(
        "enquiry_type_enum",
        "appointment",
        "billing",
        "directions",
        "emergency_routing",
        "pharmacy",
        "general",
    ),
    _enum("enquiry_status_enum", "open", "in_progress", "resolved", "closed"),
    _enum("handoff_actor_type_enum", "ai_receptionist", "staff"),
    _enum("handoff_priority_enum", "low", "normal", "high", "urgent"),
    _enum("handoff_status_enum", "pending", "accepted", "completed"),
    _enum("notification_channel_enum", "in_app", "email", "sms", "push"),
    _enum("notification_status_enum", "unread", "read", "archived", "failed"),
    _enum("reminder_type_enum", "appointment", "medication_refill", "follow_up", "check_in"),
    _enum("reminder_status_enum", "pending", "sent", "cancelled", "failed"),
    _enum(
        "feedback_target_type_enum",
        "doctor",
        "hospital",
        "pharmacy",
        "consultation",
        "ai_assistant",
        "platform",
    ),
    _enum("feedback_moderation_status_enum", "published", "flagged", "hidden"),
)


def _uuid_pk() -> sa.Column:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False)


def _created_at() -> sa.Column:
    return sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    )


def _updated_at() -> sa.Column:
    return sa.Column(
        "updated_at",
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("now()"),
    )


def upgrade() -> None:
    bind = op.get_bind()
    for enum_type in ENUM_TYPES:
        enum_type.create(bind, checkfirst=True)

    # 1. users
    op.create_table(
        "users",
        _uuid_pk(),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("phone", sa.String(32), nullable=True, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column(
            "account_status",
            _enum("account_status_enum", "pending_verification", "active", "suspended", "deactivated"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_phone", "users", ["phone"])
    op.create_index("ix_users_account_status", "users", ["account_status"])
    op.create_index("ix_users_created_at", "users", ["created_at"])

    # 2. roles
    op.create_table(
        "roles",
        _uuid_pk(),
        sa.Column("code", sa.String(50), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index("ix_roles_code", "roles", ["code"])

    # 3. user_roles
    op.create_table(
        "user_roles",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "assigned_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_role"),
    )
    op.create_index("ix_user_roles_user_id", "user_roles", ["user_id"])
    op.create_index("ix_user_roles_role_id", "user_roles", ["role_id"])

    # 4. patient_profiles
    op.create_table(
        "patient_profiles",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("sex_at_birth", sa.String(32), nullable=True),
        sa.Column("blood_group", sa.String(8), nullable=True),
        sa.Column("height_cm", sa.Numeric(5, 2), nullable=True),
        sa.Column("weight_kg", sa.Numeric(5, 2), nullable=True),
        sa.Column("preferred_language", sa.String(16), nullable=False, server_default="en"),
        sa.Column("address_line", sa.String(255), nullable=True),
        sa.Column("city", sa.String(100), nullable=True),
        sa.Column("state", sa.String(100), nullable=True),
        sa.Column("postal_code", sa.String(20), nullable=True),
        sa.Column("country", sa.String(80), nullable=True),
        sa.Column("emergency_contact_name", sa.String(150), nullable=True),
        sa.Column("emergency_contact_phone", sa.String(32), nullable=True),
        sa.Column("allergies_summary", sa.Text(), nullable=True),
        sa.Column("chronic_conditions_summary", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "height_cm IS NULL OR (height_cm > 0 AND height_cm < 300)",
            name="ck_patient_profiles_valid_height_cm",
        ),
        sa.CheckConstraint(
            "weight_kg IS NULL OR (weight_kg > 0 AND weight_kg < 500)",
            name="ck_patient_profiles_valid_weight_kg",
        ),
    )
    op.create_index("ix_patient_profiles_city", "patient_profiles", ["city"])
    op.create_index("ix_patient_profiles_is_demo", "patient_profiles", ["is_demo"])

    # 5. doctor_profiles
    op.create_table(
        "doctor_profiles",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("medical_license_number", sa.String(80), nullable=False, unique=True),
        sa.Column("specialization", sa.String(120), nullable=False),
        sa.Column("sub_specialization", sa.String(120), nullable=True),
        sa.Column("qualifications", sa.String(255), nullable=True),
        sa.Column("years_of_experience", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("consultation_fee_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column(
            "verification_status",
            _enum("doctor_verification_status_enum", "pending", "verified", "rejected", "suspended"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "years_of_experience >= 0", name="ck_doctor_profiles_non_negative_experience"
        ),
        sa.CheckConstraint(
            "consultation_fee_minor >= 0",
            name="ck_doctor_profiles_non_negative_consultation_fee",
        ),
    )
    op.create_index("ix_doctor_profiles_specialization", "doctor_profiles", ["specialization"])
    op.create_index(
        "ix_doctor_profiles_verification_status", "doctor_profiles", ["verification_status"]
    )

    # 6. hospitals
    op.create_table(
        "hospitals",
        _uuid_pk(),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("facility_code", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "facility_type",
            _enum("facility_type_enum", "hospital", "clinic", "diagnostic_center", "urgent_care"),
            nullable=False,
            server_default="hospital",
        ),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("website", sa.String(255), nullable=True),
        sa.Column("address_line1", sa.String(255), nullable=False),
        sa.Column("address_line2", sa.String(255), nullable=True),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("postal_code", sa.String(20), nullable=False),
        sa.Column("country", sa.String(80), nullable=False, server_default="India"),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("emergency_available", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("operating_hours_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "status",
            _enum("facility_status_enum", "active", "inactive", "maintenance"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="ck_hospitals_valid_hospital_latitude",
        ),
        sa.CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="ck_hospitals_valid_hospital_longitude",
        ),
    )
    op.create_index("ix_hospitals_city_status", "hospitals", ["city", "status"])
    op.create_index("ix_hospitals_geo", "hospitals", ["latitude", "longitude"])
    op.create_index("ix_hospitals_is_demo", "hospitals", ["is_demo"])

    # 7. hospital_departments
    op.create_table(
        "hospital_departments",
        _uuid_pk(),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("floor_or_wing", sa.String(64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("phone_extension", sa.String(20), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        _created_at(),
        _updated_at(),
        sa.UniqueConstraint("hospital_id", "code", name="uq_hospital_departments_hospital_code"),
    )
    op.create_index("ix_hospital_departments_hospital_id", "hospital_departments", ["hospital_id"])

    # 8. hospital_staff_profiles
    op.create_table(
        "hospital_staff_profiles",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "staff_role",
            _enum(
                "hospital_staff_role_enum",
                "receptionist",
                "nurse",
                "coordinator",
                "hospital_admin",
            ),
            nullable=False,
        ),
        sa.Column("employee_code", sa.String(64), nullable=True),
        sa.Column("shift_notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
    )
    op.create_index("ix_hospital_staff_hospital_id", "hospital_staff_profiles", ["hospital_id"])
    op.create_index("ix_hospital_staff_role", "hospital_staff_profiles", ["staff_role"])

    # 9. hospital_doctors
    op.create_table(
        "hospital_doctors",
        _uuid_pk(),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("consultation_room", sa.String(64), nullable=True),
        sa.Column("is_primary_facility", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "status",
            _enum("affiliation_status_enum", "active", "on_leave", "inactive"),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        _created_at(),
        _updated_at(),
        sa.UniqueConstraint("hospital_id", "doctor_id", name="uq_hospital_doctors_hospital_doctor"),
    )
    op.create_index("ix_hospital_doctors_doctor_id", "hospital_doctors", ["doctor_id"])
    op.create_index("ix_hospital_doctors_department_id", "hospital_doctors", ["department_id"])

    # 10. doctor_availability
    op.create_table(
        "doctor_availability",
        _uuid_pk(),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day_of_week", sa.SmallInteger(), nullable=True),
        sa.Column("specific_date", sa.Date(), nullable=True),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("slot_duration_minutes", sa.Integer(), nullable=False, server_default="15"),
        sa.Column(
            "consultation_mode",
            _enum("consultation_mode_enum", "in_person", "telehealth", "both"),
            nullable=False,
            server_default="in_person",
        ),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default="true"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "(day_of_week IS NOT NULL AND specific_date IS NULL) "
            "OR (day_of_week IS NULL AND specific_date IS NOT NULL)",
            name="ck_doctor_availability_schedule_day_or_date",
        ),
        sa.CheckConstraint(
            "day_of_week IS NULL OR (day_of_week >= 0 AND day_of_week <= 6)",
            name="ck_doctor_availability_valid_day_of_week",
        ),
        sa.CheckConstraint(
            "end_time > start_time", name="ck_doctor_availability_valid_availability_time_range"
        ),
        sa.CheckConstraint(
            "slot_duration_minutes > 0", name="ck_doctor_availability_positive_slot_duration"
        ),
    )
    op.create_index(
        "ix_doctor_availability_doctor_hospital",
        "doctor_availability",
        ["doctor_id", "hospital_id"],
    )
    op.create_index(
        "ix_doctor_availability_specific_date", "doctor_availability", ["specific_date"]
    )

    # 11. pharmacies
    op.create_table(
        "pharmacies",
        _uuid_pk(),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("license_number", sa.String(80), nullable=False, unique=True),
        sa.Column("phone", sa.String(32), nullable=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("address_line1", sa.String(255), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("postal_code", sa.String(20), nullable=False),
        sa.Column("country", sa.String(80), nullable=False, server_default="India"),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("delivery_supported", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("pickup_supported", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("operating_hours_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "status",
            _enum("facility_status_enum", "active", "inactive", "maintenance"),
            nullable=False,
            server_default="active",
        ),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)",
            name="ck_pharmacies_valid_pharmacy_latitude",
        ),
        sa.CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)",
            name="ck_pharmacies_valid_pharmacy_longitude",
        ),
    )
    op.create_index("ix_pharmacies_city_status", "pharmacies", ["city", "status"])
    op.create_index("ix_pharmacies_geo", "pharmacies", ["latitude", "longitude"])
    op.create_index("ix_pharmacies_is_demo", "pharmacies", ["is_demo"])

    # 12. pharmacy_service_areas
    op.create_table(
        "pharmacy_service_areas",
        _uuid_pk(),
        sa.Column(
            "pharmacy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacies.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("postal_code", sa.String(20), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("delivery_radius_km", sa.Numeric(6, 2), nullable=True),
        sa.Column("delivery_fee_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("estimated_delivery_minutes", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        _created_at(),
        _updated_at(),
        sa.UniqueConstraint("pharmacy_id", "postal_code", name="uq_pharmacy_service_areas_zip"),
        sa.CheckConstraint(
            "delivery_fee_minor >= 0", name="ck_pharmacy_service_areas_non_negative_delivery_fee"
        ),
    )
    op.create_index(
        "ix_pharmacy_service_areas_postal_active",
        "pharmacy_service_areas",
        ["postal_code", "is_active"],
    )

    # 13. pharmacy_staff_profiles
    op.create_table(
        "pharmacy_staff_profiles",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "pharmacy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacies.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("license_number", sa.String(80), nullable=True),
        sa.Column(
            "staff_role",
            _enum("pharmacy_staff_role_enum", "pharmacist", "technician", "pharmacy_admin"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false"),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_pharmacy_staff_pharmacy_id", "pharmacy_staff_profiles", ["pharmacy_id"]
    )

    # 14. chat_sessions
    op.create_table(
        "chat_sessions",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "assistant_persona",
            _enum("assistant_persona_enum", "geeni", "triage_assistant", "receptionist_bot"),
            nullable=False,
            server_default="geeni",
        ),
        sa.Column(
            "channel",
            _enum("communication_channel_enum", "web", "mobile", "voice"),
            nullable=False,
            server_default="web",
        ),
        sa.Column("title", sa.String(200), nullable=True),
        sa.Column(
            "status",
            _enum("chat_session_status_enum", "active", "closed", "escalated"),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index("ix_chat_sessions_user_status", "chat_sessions", ["user_id", "status"])
    op.create_index("ix_chat_sessions_patient_id", "chat_sessions", ["patient_id"])

    # 15. chat_messages
    op.create_table(
        "chat_messages",
        _uuid_pk(),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "sender_type",
            _enum("chat_sender_type_enum", "user", "assistant", "system", "staff"),
            nullable=False,
        ),
        sa.Column(
            "sender_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("structured_metadata_json", postgresql.JSONB(), nullable=True),
        sa.Column("token_count", sa.Integer(), nullable=True),
        _created_at(),
        sa.CheckConstraint(
            "token_count IS NULL OR token_count >= 0",
            name="ck_chat_messages_non_negative_token_count",
        ),
    )
    op.create_index(
        "ix_chat_messages_session_created", "chat_messages", ["session_id", "created_at"]
    )

    # 16. assistant_action_logs
    op.create_table(
        "assistant_action_logs",
        _uuid_pk(),
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_messages.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_type", sa.String(80), nullable=False),
        sa.Column("target_entity_type", sa.String(64), nullable=True),
        sa.Column("target_entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "action_status",
            _enum("assistant_action_status_enum", "proposed", "executed", "failed", "rejected"),
            nullable=False,
            server_default="proposed",
        ),
        sa.Column("summary_json", postgresql.JSONB(), nullable=True),
        _created_at(),
    )
    op.create_index("ix_assistant_action_logs_session_id", "assistant_action_logs", ["session_id"])
    op.create_index(
        "ix_assistant_action_logs_user_created", "assistant_action_logs", ["user_id", "created_at"]
    )

    # 17. medical_reports
    op.create_table(
        "medical_reports",
        _uuid_pk(),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "uploaded_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "report_type",
            _enum(
                "report_type_enum",
                "lab",
                "imaging",
                "prescription",
                "discharge_summary",
                "other",
            ),
            nullable=False,
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("report_date", sa.Date(), nullable=True),
        sa.Column("issuer_name", sa.String(200), nullable=True),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("mime_type", sa.String(120), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("sha256_checksum", sa.String(64), nullable=True),
        sa.Column(
            "extraction_status",
            _enum("extraction_status_enum", "pending", "processing", "completed", "failed"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default="true"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "file_size_bytes IS NULL OR file_size_bytes >= 0",
            name="ck_medical_reports_non_negative_file_size",
        ),
    )
    op.create_index(
        "ix_medical_reports_patient_created", "medical_reports", ["patient_id", "created_at"]
    )
    op.create_index(
        "ix_medical_reports_extraction_status", "medical_reports", ["extraction_status"]
    )

    # 18. extracted_report_data
    op.create_table(
        "extracted_report_data",
        _uuid_pk(),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("medical_reports.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("structured_payload", postgresql.JSONB(), nullable=False),
        sa.Column("biomarkers_json", postgresql.JSONB(), nullable=True),
        sa.Column("summary_text", sa.Text(), nullable=True),
        sa.Column("model_version", sa.String(64), nullable=True),
        sa.Column("confidence_score", sa.Numeric(4, 3), nullable=True),
        sa.Column(
            "verified_by_doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="ck_extracted_report_data_valid_confidence_score",
        ),
    )

    # 19. symptom_assessments
    op.create_table(
        "symptom_assessments",
        _uuid_pk(),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "chat_session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("chief_complaint", sa.String(255), nullable=False),
        sa.Column("symptoms_json", postgresql.JSONB(), nullable=False),
        sa.Column("duration_text", sa.String(120), nullable=True),
        sa.Column("severity_self_reported", sa.SmallInteger(), nullable=True),
        sa.Column("vitals_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "status",
            _enum("assessment_status_enum", "in_progress", "completed", "abandoned"),
            nullable=False,
            server_default="in_progress",
        ),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "severity_self_reported IS NULL OR "
            "(severity_self_reported >= 1 AND severity_self_reported <= 10)",
            name="ck_symptom_assessments_valid_severity_scale",
        ),
    )
    op.create_index(
        "ix_symptom_assessments_patient_created",
        "symptom_assessments",
        ["patient_id", "created_at"],
    )

    # 20. triage_results
    op.create_table(
        "triage_results",
        _uuid_pk(),
        sa.Column(
            "assessment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("symptom_assessments.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "urgency_level",
            _enum("triage_urgency_enum", "self_care", "routine", "urgent", "emergency"),
            nullable=False,
        ),
        sa.Column("recommended_specialty", sa.String(120), nullable=True),
        sa.Column("red_flags_json", postgresql.JSONB(), nullable=True),
        sa.Column("rationale_summary", sa.Text(), nullable=False),
        sa.Column("recommended_actions_json", postgresql.JSONB(), nullable=True),
        sa.Column("disclaimer_acknowledged", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("model_version", sa.String(64), nullable=True),
        _created_at(),
    )
    op.create_index(
        "ix_triage_results_patient_created", "triage_results", ["patient_id", "created_at"]
    )
    op.create_index("ix_triage_results_urgency", "triage_results", ["urgency_level"])

    # 21. appointment_slots
    op.create_table(
        "appointment_slots",
        _uuid_pk(),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "availability_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_availability.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("slot_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("slot_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "consultation_mode",
            _enum("consultation_mode_enum", "in_person", "telehealth", "both"),
            nullable=False,
            server_default="in_person",
        ),
        sa.Column(
            "status",
            _enum("slot_status_enum", "open", "held", "booked", "blocked", "cancelled"),
            nullable=False,
            server_default="open",
        ),
        _created_at(),
        _updated_at(),
        sa.UniqueConstraint(
            "doctor_id",
            "hospital_id",
            "slot_start",
            name="uq_appointment_slots_doctor_hospital_start",
        ),
        sa.CheckConstraint("slot_end > slot_start", name="ck_appointment_slots_valid_slot_time_range"),
    )
    op.create_index(
        "ix_appointment_slots_open_lookup",
        "appointment_slots",
        ["doctor_id", "hospital_id", "slot_start"],
        postgresql_where=sa.text("status = 'open'"),
    )
    op.create_index("ix_appointment_slots_status", "appointment_slots", ["status"])

    # 22. appointments
    op.create_table(
        "appointments",
        _uuid_pk(),
        sa.Column("booking_reference", sa.String(40), nullable=False, unique=True),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "slot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointment_slots.id", ondelete="SET NULL"),
            nullable=True,
            unique=True,
        ),
        sa.Column(
            "triage_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("triage_results.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("scheduled_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("scheduled_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "consultation_mode",
            _enum("consultation_mode_enum", "in_person", "telehealth", "both"),
            nullable=False,
            server_default="in_person",
        ),
        sa.Column("reason_for_visit", sa.Text(), nullable=True),
        sa.Column(
            "status",
            _enum(
                "appointment_status_enum",
                "pending",
                "confirmed",
                "checked_in",
                "in_consultation",
                "completed",
                "cancelled",
                "no_show",
                "rescheduled",
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "rescheduled_from_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "cancelled_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "scheduled_end > scheduled_start",
            name="ck_appointments_valid_appointment_time_range",
        ),
    )
    op.create_index(
        "ix_appointments_patient_start", "appointments", ["patient_id", "scheduled_start"]
    )
    op.create_index(
        "ix_appointments_doctor_start", "appointments", ["doctor_id", "scheduled_start"]
    )
    op.create_index(
        "ix_appointments_hospital_status_start",
        "appointments",
        ["hospital_id", "status", "scheduled_start"],
    )

    # 23. appointment_status_history
    op.create_table(
        "appointment_status_history",
        _uuid_pk(),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", sa.String(40), nullable=True),
        sa.Column("to_status", sa.String(40), nullable=False),
        sa.Column(
            "changed_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_appointment_status_history_appt_changed",
        "appointment_status_history",
        ["appointment_id", "changed_at"],
    )

    # 24. check_in_records
    op.create_table(
        "check_in_records",
        _uuid_pk(),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "checked_in_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "check_in_method",
            _enum("check_in_method_enum", "kiosk", "reception_desk", "mobile_self"),
            nullable=False,
        ),
        sa.Column(
            "checked_in_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("vitals_snapshot_json", postgresql.JSONB(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_check_in_records_hospital_time", "check_in_records", ["hospital_id", "checked_in_at"]
    )

    # 25. queue_entries
    op.create_table(
        "queue_entries",
        _uuid_pk(),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="SET NULL"),
            nullable=True,
            unique=True,
        ),
        sa.Column(
            "check_in_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("check_in_records.id", ondelete="SET NULL"),
            nullable=True,
            unique=True,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("queue_date", sa.Date(), nullable=False),
        sa.Column("token_number", sa.Integer(), nullable=False),
        sa.Column(
            "priority_level",
            _enum("queue_priority_enum", "emergency", "urgent", "standard"),
            nullable=False,
            server_default="standard",
        ),
        sa.Column(
            "status",
            _enum("queue_status_enum", "waiting", "called", "in_service", "completed", "skipped"),
            nullable=False,
            server_default="waiting",
        ),
        sa.Column("called_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
        sa.UniqueConstraint(
            "hospital_id",
            "queue_date",
            "token_number",
            name="uq_queue_entries_hospital_date_token",
        ),
        sa.CheckConstraint("token_number > 0", name="ck_queue_entries_positive_token_number"),
    )
    op.create_index(
        "ix_queue_entries_hospital_date_status",
        "queue_entries",
        ["hospital_id", "queue_date", "status"],
    )

    # 26. consultations
    op.create_table(
        "consultations",
        _uuid_pk(),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="SET NULL"),
            nullable=True,
            unique=True,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "consultation_mode",
            _enum("consultation_mode_enum", "in_person", "telehealth", "both"),
            nullable=False,
            server_default="in_person",
        ),
        sa.Column(
            "status",
            _enum("consultation_status_enum", "scheduled", "in_progress", "completed", "cancelled"),
            nullable=False,
            server_default="scheduled",
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diagnosis_summary", sa.Text(), nullable=True),
        sa.Column("follow_up_instructions", sa.Text(), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_consultations_patient_created", "consultations", ["patient_id", "created_at"]
    )
    op.create_index(
        "ix_consultations_doctor_created", "consultations", ["doctor_id", "created_at"]
    )

    # 27. clinical_notes
    op.create_table(
        "clinical_notes",
        _uuid_pk(),
        sa.Column(
            "consultation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consultations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "author_doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "note_type",
            _enum("clinical_note_type_enum", "soap", "progress", "prescription_note", "referral"),
            nullable=False,
            server_default="soap",
        ),
        sa.Column("subjective", sa.Text(), nullable=True),
        sa.Column("objective", sa.Text(), nullable=True),
        sa.Column("assessment", sa.Text(), nullable=True),
        sa.Column("plan", sa.Text(), nullable=True),
        sa.Column("is_finalized", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_clinical_notes_patient_created", "clinical_notes", ["patient_id", "created_at"]
    )
    op.create_index(
        "ix_clinical_notes_consultation_id", "clinical_notes", ["consultation_id"]
    )

    # 28. prescriptions
    op.create_table(
        "prescriptions",
        _uuid_pk(),
        sa.Column("prescription_number", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "doctor_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("doctor_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "consultation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consultations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "status",
            _enum("prescription_status_enum", "draft", "issued", "dispensed", "expired", "cancelled"),
            nullable=False,
            server_default="issued",
        ),
        sa.Column(
            "issued_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("diagnosis_notes", sa.Text(), nullable=True),
        sa.Column("general_instructions", sa.Text(), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_prescriptions_patient_created", "prescriptions", ["patient_id", "created_at"]
    )
    op.create_index("ix_prescriptions_doctor_id", "prescriptions", ["doctor_id"])

    # 29. prescription_items
    op.create_table(
        "prescription_items",
        _uuid_pk(),
        sa.Column(
            "prescription_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prescriptions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("medication_name", sa.String(200), nullable=False),
        sa.Column("dosage_strength", sa.String(80), nullable=False),
        sa.Column("dosage_form", sa.String(64), nullable=True),
        sa.Column("frequency", sa.String(120), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_prescription_items_positive_prescription_quantity"),
    )
    op.create_index(
        "ix_prescription_items_prescription_id", "prescription_items", ["prescription_id"]
    )

    # 30. health_timeline
    op.create_table(
        "health_timeline",
        _uuid_pk(),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "event_type",
            _enum(
                "timeline_event_type_enum",
                "report_uploaded",
                "symptom_assessment",
                "triage",
                "appointment",
                "consultation",
                "prescription",
                "pharmacy_order",
                "emergency_update",
            ),
            nullable=False,
        ),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_table", sa.String(64), nullable=False),
        sa.Column("source_record_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        _created_at(),
    )
    op.create_index(
        "ix_health_timeline_patient_event_time",
        "health_timeline",
        ["patient_id", "event_time"],
    )
    op.create_index(
        "ix_health_timeline_source", "health_timeline", ["source_table", "source_record_id"]
    )

    # 31. emergency_health_cards
    op.create_table(
        "emergency_health_cards",
        _uuid_pk(),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("card_token", sa.String(96), nullable=False, unique=True),
        sa.Column("blood_group", sa.String(8), nullable=True),
        sa.Column("critical_allergies", sa.Text(), nullable=True),
        sa.Column("chronic_conditions", sa.Text(), nullable=True),
        sa.Column("current_medications_summary", sa.Text(), nullable=True),
        sa.Column("emergency_contact_name", sa.String(150), nullable=True),
        sa.Column("emergency_contact_phone", sa.String(32), nullable=True),
        sa.Column("organ_donor", sa.Boolean(), nullable=True),
        sa.Column(
            "visibility_scope",
            _enum("emergency_card_visibility_enum", "private", "qr_emergency_only"),
            nullable=False,
            server_default="private",
        ),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_emergency_health_cards_card_token", "emergency_health_cards", ["card_token"]
    )

    # 32. pharmacy_orders
    op.create_table(
        "pharmacy_orders",
        _uuid_pk(),
        sa.Column("order_number", sa.String(48), nullable=False, unique=True),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "pharmacy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacies.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "consultation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consultations.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "prescription_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prescriptions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "medical_report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("medical_reports.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "fulfillment_type",
            _enum("fulfillment_type_enum", "pickup", "delivery"),
            nullable=False,
        ),
        sa.Column("delivery_address_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "status",
            _enum(
                "pharmacy_order_status_enum",
                "draft",
                "submitted",
                "prescription_review",
                "approved",
                "rejected",
                "preparing",
                "ready_for_pickup",
                "out_for_delivery",
                "delivered",
                "picked_up",
                "cancelled",
            ),
            nullable=False,
            server_default="draft",
        ),
        sa.Column("subtotal_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("delivery_fee_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("notes", sa.Text(), nullable=True),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint("subtotal_minor >= 0", name="ck_pharmacy_orders_non_negative_subtotal"),
        sa.CheckConstraint(
            "delivery_fee_minor >= 0", name="ck_pharmacy_orders_non_negative_order_delivery_fee"
        ),
        sa.CheckConstraint("total_minor >= 0", name="ck_pharmacy_orders_non_negative_total"),
    )
    op.create_index(
        "ix_pharmacy_orders_patient_created", "pharmacy_orders", ["patient_id", "created_at"]
    )
    op.create_index(
        "ix_pharmacy_orders_pharmacy_status", "pharmacy_orders", ["pharmacy_id", "status"]
    )

    # 33. pharmacy_order_items
    op.create_table(
        "pharmacy_order_items",
        _uuid_pk(),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("medication_name", sa.String(200), nullable=False),
        sa.Column("dosage_strength", sa.String(80), nullable=True),
        sa.Column("form", sa.String(64), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("unit_price_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("line_total_minor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("requires_prescription", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("substitution_allowed", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.CheckConstraint("quantity > 0", name="ck_pharmacy_order_items_positive_order_item_quantity"),
        sa.CheckConstraint(
            "unit_price_minor >= 0", name="ck_pharmacy_order_items_non_negative_unit_price"
        ),
        sa.CheckConstraint(
            "line_total_minor >= 0", name="ck_pharmacy_order_items_non_negative_line_total"
        ),
    )
    op.create_index(
        "ix_pharmacy_order_items_order_id", "pharmacy_order_items", ["order_id"]
    )

    # 34. prescription_review_records
    op.create_table(
        "prescription_review_records",
        _uuid_pk(),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "reviewer_staff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_staff_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "prescription_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prescriptions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "medical_report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("medical_reports.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "review_status",
            _enum(
                "prescription_review_status_enum",
                "pending",
                "approved",
                "clarification_needed",
                "rejected",
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
    )
    op.create_index(
        "ix_prescription_reviews_order_id", "prescription_review_records", ["order_id"]
    )
    op.create_index(
        "ix_prescription_reviews_reviewer_id",
        "prescription_review_records",
        ["reviewer_staff_id"],
    )

    # 35. order_status_history
    op.create_table(
        "order_status_history",
        _uuid_pk(),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("from_status", sa.String(40), nullable=True),
        sa.Column("to_status", sa.String(40), nullable=False),
        sa.Column(
            "changed_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_order_status_history_order_changed",
        "order_status_history",
        ["order_id", "changed_at"],
    )

    # 36. payment_methods
    op.create_table(
        "payment_methods",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_customer_id", sa.String(128), nullable=True),
        sa.Column("provider_payment_method_id", sa.String(128), nullable=False, unique=True),
        sa.Column(
            "method_type",
            _enum("payment_method_type_enum", "card", "upi", "netbanking", "wallet"),
            nullable=False,
        ),
        sa.Column("brand_label", sa.String(40), nullable=True),
        sa.Column("last4", sa.String(4), nullable=True),
        sa.Column("expiry_month", sa.SmallInteger(), nullable=True),
        sa.Column("expiry_year", sa.SmallInteger(), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint(
            "expiry_month IS NULL OR (expiry_month >= 1 AND expiry_month <= 12)",
            name="ck_payment_methods_valid_expiry_month",
        ),
        sa.CheckConstraint(
            "expiry_year IS NULL OR (expiry_year >= 2020 AND expiry_year <= 2100)",
            name="ck_payment_methods_valid_expiry_year",
        ),
    )
    op.create_index("ix_payment_methods_user_active", "payment_methods", ["user_id", "is_active"])

    # 37. payment_transactions
    op.create_table(
        "payment_transactions",
        _uuid_pk(),
        sa.Column("transaction_reference", sa.String(80), nullable=False, unique=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "pharmacy_order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "payment_method_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("payment_methods.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_payment_intent_id", sa.String(128), nullable=True, unique=True),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column(
            "status",
            _enum(
                "payment_status_enum",
                "initiated",
                "pending",
                "authorized",
                "captured",
                "failed",
                "refunded",
                "partially_refunded",
            ),
            nullable=False,
            server_default="initiated",
        ),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        _updated_at(),
        sa.CheckConstraint("amount_minor > 0", name="ck_payment_transactions_positive_payment_amount"),
        sa.CheckConstraint(
            "((CASE WHEN appointment_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN pharmacy_order_id IS NOT NULL THEN 1 ELSE 0 END)) = 1",
            name="ck_payment_transactions_exactly_one_payable_target",
        ),
    )
    op.create_index(
        "ix_payment_transactions_transaction_reference",
        "payment_transactions",
        ["transaction_reference"],
    )
    op.create_index(
        "ix_payment_transactions_user_created",
        "payment_transactions",
        ["user_id", "created_at"],
    )
    op.create_index("ix_payment_transactions_status", "payment_transactions", ["status"])
    op.create_index(
        "ix_payment_transactions_appointment_id", "payment_transactions", ["appointment_id"]
    )
    op.create_index(
        "ix_payment_transactions_pharmacy_order_id",
        "payment_transactions",
        ["pharmacy_order_id"],
    )

    # 38. payment_webhooks
    op.create_table(
        "payment_webhooks",
        _uuid_pk(),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("provider_event_id", sa.String(128), nullable=False, unique=True),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column(
            "transaction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("payment_transactions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("signature_verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "processing_status",
            _enum("webhook_processing_status_enum", "received", "processed", "ignored", "failed"),
            nullable=False,
            server_default="received",
        ),
        sa.Column("payload_json", postgresql.JSONB(), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_payment_webhooks_transaction_id", "payment_webhooks", ["transaction_id"])
    op.create_index(
        "ix_payment_webhooks_processing_status", "payment_webhooks", ["processing_status"]
    )

    # 39. consent_grants
    op.create_table(
        "consent_grants",
        _uuid_pk(),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "grantee_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "grantee_hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "grantee_pharmacy_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacies.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "scope",
            _enum(
                "consent_scope_enum",
                "medical_reports",
                "clinical_notes",
                "prescriptions",
                "triage_history",
                "emergency_card",
                "full_record",
            ),
            nullable=False,
        ),
        sa.Column("purpose", sa.String(255), nullable=False),
        sa.Column(
            "status",
            _enum("consent_status_enum", "active", "expired", "revoked"),
            nullable=False,
            server_default="active",
        ),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "((CASE WHEN grantee_user_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN grantee_hospital_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN grantee_pharmacy_id IS NOT NULL THEN 1 ELSE 0 END)) = 1",
            name="ck_consent_grants_exactly_one_grantee",
        ),
    )
    op.create_index(
        "ix_consent_grants_patient_status",
        "consent_grants",
        ["patient_id", "status", "expires_at"],
    )
    op.create_index("ix_consent_grants_grantee_user", "consent_grants", ["grantee_user_id"])

    # 40. consent_history
    op.create_table(
        "consent_history",
        _uuid_pk(),
        sa.Column(
            "consent_grant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consent_grants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "action",
            _enum("consent_action_enum", "granted", "updated", "renewed", "expired", "revoked"),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("previous_state_json", postgresql.JSONB(), nullable=True),
        sa.Column("new_state_json", postgresql.JSONB(), nullable=True),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_consent_history_grant_occurred",
        "consent_history",
        ["consent_grant_id", "occurred_at"],
    )
    op.create_index("ix_consent_history_patient_id", "consent_history", ["patient_id"])

    # 41. access_audit_logs
    op.create_table(
        "access_audit_logs",
        _uuid_pk(),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_role", sa.String(50), nullable=True),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patient_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "action",
            _enum(
                "audit_action_enum",
                "view",
                "download",
                "create",
                "update",
                "delete",
                "export",
                "consent_check",
            ),
            nullable=False,
        ),
        sa.Column(
            "consent_grant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consent_grants.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("outcome", _enum("audit_outcome_enum", "allowed", "denied"), nullable=False),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("user_agent", sa.String(512), nullable=True),
        sa.Column("request_id", sa.String(128), nullable=True),
        sa.Column(
            "accessed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_access_audit_logs_patient_accessed",
        "access_audit_logs",
        ["patient_id", "accessed_at"],
    )
    op.create_index(
        "ix_access_audit_logs_actor_accessed",
        "access_audit_logs",
        ["actor_user_id", "accessed_at"],
    )
    op.create_index(
        "ix_access_audit_logs_resource", "access_audit_logs", ["resource_type", "resource_id"]
    )

    # 42. receptionist_calls
    op.create_table(
        "receptionist_calls",
        _uuid_pk(),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "caller_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("caller_phone", sa.String(32), nullable=True),
        sa.Column(
            "handled_by_staff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "call_direction",
            _enum("call_direction_enum", "inbound", "outbound"),
            nullable=False,
        ),
        sa.Column(
            "call_status",
            _enum("call_status_enum", "ringing", "in_progress", "completed", "missed", "transferred"),
            nullable=False,
        ),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
        sa.CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds >= 0",
            name="ck_receptionist_calls_non_negative_call_duration",
        ),
    )
    op.create_index(
        "ix_receptionist_calls_hospital_started",
        "receptionist_calls",
        ["hospital_id", "started_at"],
    )
    op.create_index("ix_receptionist_calls_status", "receptionist_calls", ["call_status"])

    # 43. receptionist_enquiries
    op.create_table(
        "receptionist_enquiries",
        _uuid_pk(),
        sa.Column(
            "hospital_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospitals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "call_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("receptionist_calls.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "chat_session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "enquiry_type",
            _enum(
                "enquiry_type_enum",
                "appointment",
                "billing",
                "directions",
                "emergency_routing",
                "pharmacy",
                "general",
            ),
            nullable=False,
            server_default="general",
        ),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column(
            "status",
            _enum("enquiry_status_enum", "open", "in_progress", "resolved", "closed"),
            nullable=False,
            server_default="open",
        ),
        sa.Column(
            "assigned_staff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        _created_at(),
        _updated_at(),
    )
    op.create_index(
        "ix_receptionist_enquiries_hospital_status",
        "receptionist_enquiries",
        ["hospital_id", "status"],
    )

    # 44. receptionist_handoffs
    op.create_table(
        "receptionist_handoffs",
        _uuid_pk(),
        sa.Column(
            "enquiry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("receptionist_enquiries.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "chat_session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "call_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("receptionist_calls.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "from_actor_type",
            _enum("handoff_actor_type_enum", "ai_receptionist", "staff"),
            nullable=False,
        ),
        sa.Column(
            "to_staff_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hospital_departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "priority",
            _enum("handoff_priority_enum", "low", "normal", "high", "urgent"),
            nullable=False,
            server_default="normal",
        ),
        sa.Column(
            "status",
            _enum("handoff_status_enum", "pending", "accepted", "completed"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "handed_off_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_receptionist_handoffs_status_priority",
        "receptionist_handoffs",
        ["status", "priority"],
    )

    # 45. notifications
    op.create_table(
        "notifications",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("notification_type", sa.String(80), nullable=False),
        sa.Column(
            "channel",
            _enum("notification_channel_enum", "in_app", "email", "sms", "push"),
            nullable=False,
            server_default="in_app",
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("action_url", sa.String(512), nullable=True),
        sa.Column("related_entity_type", sa.String(64), nullable=True),
        sa.Column("related_entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "status",
            _enum("notification_status_enum", "unread", "read", "archived", "failed"),
            nullable=False,
            server_default="unread",
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
    )
    op.create_index(
        "ix_notifications_user_status_created",
        "notifications",
        ["user_id", "status", "created_at"],
    )

    # 46. notification_preferences
    op.create_table(
        "notification_preferences",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("sms_enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("push_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("appointment_reminders", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("pharmacy_updates", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("security_alerts", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("quiet_hours_start", sa.Time(), nullable=True),
        sa.Column("quiet_hours_end", sa.Time(), nullable=True),
        _updated_at(),
    )

    # 47. reminders
    op.create_table(
        "reminders",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "pharmacy_order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "reminder_type",
            _enum("reminder_type_enum", "appointment", "medication_refill", "follow_up", "check_in"),
            nullable=False,
        ),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "channel",
            _enum("notification_channel_enum", "in_app", "email", "sms", "push"),
            nullable=False,
            server_default="in_app",
        ),
        sa.Column(
            "status",
            _enum("reminder_status_enum", "pending", "sent", "cancelled", "failed"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        _created_at(),
    )
    op.create_index("ix_reminders_status_scheduled", "reminders", ["status", "scheduled_for"])
    op.create_index("ix_reminders_user_id", "reminders", ["user_id"])

    # 48. feedback
    op.create_table(
        "feedback",
        _uuid_pk(),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_type",
            _enum(
                "feedback_target_type_enum",
                "doctor",
                "hospital",
                "pharmacy",
                "consultation",
                "ai_assistant",
                "platform",
            ),
            nullable=False,
        ),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "appointment_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("appointments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "pharmacy_order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("pharmacy_orders.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("rating", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("is_anonymous", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "moderation_status",
            _enum("feedback_moderation_status_enum", "published", "flagged", "hidden"),
            nullable=False,
            server_default="published",
        ),
        _created_at(),
        sa.CheckConstraint(
            "rating >= 1 AND rating <= 5", name="ck_feedback_valid_feedback_rating"
        ),
    )
    op.create_index("ix_feedback_target", "feedback", ["target_type", "target_id"])
    op.create_index("ix_feedback_user_id", "feedback", ["user_id"])


def downgrade() -> None:
    tables = [
        "feedback",
        "reminders",
        "notification_preferences",
        "notifications",
        "receptionist_handoffs",
        "receptionist_enquiries",
        "receptionist_calls",
        "access_audit_logs",
        "consent_history",
        "consent_grants",
        "payment_webhooks",
        "payment_transactions",
        "payment_methods",
        "order_status_history",
        "prescription_review_records",
        "pharmacy_order_items",
        "pharmacy_orders",
        "emergency_health_cards",
        "health_timeline",
        "prescription_items",
        "prescriptions",
        "clinical_notes",
        "consultations",
        "queue_entries",
        "check_in_records",
        "appointment_status_history",
        "appointments",
        "appointment_slots",
        "triage_results",
        "symptom_assessments",
        "extracted_report_data",
        "medical_reports",
        "assistant_action_logs",
        "chat_messages",
        "chat_sessions",
        "pharmacy_staff_profiles",
        "pharmacy_service_areas",
        "pharmacies",
        "doctor_availability",
        "hospital_doctors",
        "hospital_staff_profiles",
        "hospital_departments",
        "hospitals",
        "doctor_profiles",
        "patient_profiles",
        "user_roles",
        "roles",
        "users",
    ]
    for table_name in tables:
        op.drop_table(table_name)

    bind = op.get_bind()
    for enum_type in reversed(ENUM_TYPES):
        enum_type.drop(bind, checkfirst=True)
