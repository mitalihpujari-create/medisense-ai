"""Consent grants, consent history, and sensitive access audit logs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    AuditAction,
    AuditOutcome,
    ConsentAction,
    ConsentScope,
    ConsentStatus,
)

if TYPE_CHECKING:
    from app.models.auth import PatientProfile, User
    from app.models.facilities import Hospital, Pharmacy


class ConsentGrant(UUIDPrimaryKeyMixin, Base):
    """Explicit patient-controlled permission grant for sensitive medical records."""

    __tablename__ = "consent_grants"
    __table_args__ = (
        CheckConstraint(
            "((CASE WHEN grantee_user_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN grantee_hospital_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN grantee_pharmacy_id IS NOT NULL THEN 1 ELSE 0 END)) = 1",
            name="exactly_one_grantee",
        ),
        Index("ix_consent_grants_patient_status", "patient_id", "status", "expires_at"),
        Index("ix_consent_grants_grantee_user", "grantee_user_id"),
    )

    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    grantee_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    grantee_hospital_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=True
    )
    grantee_pharmacy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacies.id", ondelete="RESTRICT"), nullable=True
    )
    scope: Mapped[ConsentScope] = mapped_column(
        pg_enum(ConsentScope, "consent_scope_enum"), nullable=False
    )
    purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[ConsentStatus] = mapped_column(
        pg_enum(ConsentStatus, "consent_status_enum"),
        nullable=False,
        default=ConsentStatus.ACTIVE,
        server_default=ConsentStatus.ACTIVE.value,
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    patient: Mapped[PatientProfile] = relationship(back_populates="consent_grants")
    grantee_user: Mapped[User | None] = relationship(foreign_keys=[grantee_user_id])
    grantee_hospital: Mapped[Hospital | None] = relationship(foreign_keys=[grantee_hospital_id])
    grantee_pharmacy: Mapped[Pharmacy | None] = relationship(foreign_keys=[grantee_pharmacy_id])
    history_entries: Mapped[list[ConsentHistory]] = relationship(
        back_populates="consent_grant", cascade="all, delete-orphan"
    )


class ConsentHistory(UUIDPrimaryKeyMixin, Base):
    """Immutable history of consent creation, renewal, expiration, and revocation."""

    __tablename__ = "consent_history"
    __table_args__ = (
        Index("ix_consent_history_grant_occurred", "consent_grant_id", "occurred_at"),
        Index("ix_consent_history_patient_id", "patient_id"),
    )

    consent_grant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consent_grants.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[ConsentAction] = mapped_column(
        pg_enum(ConsentAction, "consent_action_enum"), nullable=False
    )
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    previous_state_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    new_state_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    consent_grant: Mapped[ConsentGrant] = relationship(back_populates="history_entries")
    patient: Mapped[PatientProfile] = relationship(foreign_keys=[patient_id])
    actor_user: Mapped[User] = relationship(foreign_keys=[actor_user_id])


class AccessAuditLog(UUIDPrimaryKeyMixin, Base):
    """Append-only audit trail for sensitive medical data access and consent checks."""

    __tablename__ = "access_audit_logs"
    __table_args__ = (
        Index("ix_access_audit_logs_patient_accessed", "patient_id", "accessed_at"),
        Index("ix_access_audit_logs_actor_accessed", "actor_user_id", "accessed_at"),
        Index("ix_access_audit_logs_resource", "resource_type", "resource_id"),
    )

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[str | None] = mapped_column(String(50), nullable=True)
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patient_profiles.id", ondelete="SET NULL"), nullable=True
    )
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action: Mapped[AuditAction] = mapped_column(
        pg_enum(AuditAction, "audit_action_enum"), nullable=False
    )
    consent_grant_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consent_grants.id", ondelete="SET NULL"), nullable=True
    )
    outcome: Mapped[AuditOutcome] = mapped_column(
        pg_enum(AuditOutcome, "audit_outcome_enum"), nullable=False
    )
    ip_address: Mapped[str | None] = mapped_column(INET, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    accessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    actor_user: Mapped[User | None] = relationship(foreign_keys=[actor_user_id])
    patient: Mapped[PatientProfile | None] = relationship(back_populates="audit_logs")
    consent_grant: Mapped[ConsentGrant | None] = relationship(foreign_keys=[consent_grant_id])
