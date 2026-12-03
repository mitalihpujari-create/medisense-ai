"""Centralized security and operational audit logging service."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.system import AuditLog


def log_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor_user_id: str | None = None,
    actor_role: str | None = None,
    outcome: str = "success",
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an audit log record without storing raw medical payloads."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(entry)
    return entry
