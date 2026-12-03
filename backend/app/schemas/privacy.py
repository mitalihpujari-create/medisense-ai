"""Pydantic schemas for consent grants, consent history, and audit logs."""

from datetime import datetime
import uuid

from app.models.enums import (
    AuditAction,
    AuditOutcome,
    ConsentAction,
    ConsentScope,
    ConsentStatus,
)
from app.schemas.common import ORMBaseSchema


class ConsentGrantCreate(ORMBaseSchema):
    patient_id: uuid.UUID
    grantee_user_id: uuid.UUID | None = None
    grantee_hospital_id: uuid.UUID | None = None
    grantee_pharmacy_id: uuid.UUID | None = None
    scope: ConsentScope
    purpose: str
    expires_at: datetime | None = None


class ConsentGrantRead(ORMBaseSchema):
    id: uuid.UUID
    patient_id: uuid.UUID
    grantee_user_id: uuid.UUID | None = None
    grantee_hospital_id: uuid.UUID | None = None
    grantee_pharmacy_id: uuid.UUID | None = None
    scope: ConsentScope
    purpose: str
    status: ConsentStatus
    granted_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    revoked_reason: str | None = None


class ConsentHistoryRead(ORMBaseSchema):
    id: uuid.UUID
    consent_grant_id: uuid.UUID
    patient_id: uuid.UUID
    action: ConsentAction
    actor_user_id: uuid.UUID
    previous_state_json: dict | None = None
    new_state_json: dict | None = None
    occurred_at: datetime


class AccessAuditLogRead(ORMBaseSchema):
    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    actor_role: str | None = None
    patient_id: uuid.UUID | None = None
    resource_type: str
    resource_id: uuid.UUID | None = None
    action: AuditAction
    consent_grant_id: uuid.UUID | None = None
    outcome: AuditOutcome
    request_id: str | None = None
    accessed_at: datetime
