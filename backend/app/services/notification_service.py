"""Notification adapter layer supporting in-app persistence and future email/SMS hooks."""

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.enums import NotificationType
from app.models.system import Notification


class NotificationAdapter(ABC):
    """Abstract notification transport adapter."""

    @abstractmethod
    def send(
        self,
        db: Session,
        *,
        user_id: str,
        notification_type: NotificationType,
        title: str,
        message: str,
        related_entity_type: str | None = None,
        related_entity_id: str | None = None,
    ) -> Notification:
        """Deliver and/or persist a notification."""


class InAppNotificationAdapter(NotificationAdapter):
    """Persists notifications in PostgreSQL for API/UI delivery."""

    def __init__(self, channel: str = "in_app") -> None:
        self.channel = channel

    def send(
        self,
        db: Session,
        *,
        user_id: str,
        notification_type: NotificationType,
        title: str,
        message: str,
        related_entity_type: str | None = None,
        related_entity_id: str | None = None,
    ) -> Notification:
        notification = Notification(
            user_id=user_id,
            notification_type=notification_type.value,
            title=title,
            message=message,
            channel=self.channel,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )
        db.add(notification)
        return notification


def get_notification_adapter() -> NotificationAdapter:
    """Resolve the configured notification adapter (always persists in-app)."""
    return InAppNotificationAdapter(channel=settings.NOTIFICATION_PROVIDER)


def dispatch_notification(
    db: Session,
    *,
    user_id: str,
    notification_type: NotificationType,
    title: str,
    message: str,
    related_entity_type: str | None = None,
    related_entity_id: str | None = None,
) -> Notification:
    """Convenience helper to dispatch a notification via the active adapter."""
    adapter = get_notification_adapter()
    return adapter.send(
        db,
        user_id=user_id,
        notification_type=notification_type,
        title=title,
        message=message,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
    )
