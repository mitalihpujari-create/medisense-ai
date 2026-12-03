"""Pydantic schemas for notifications, preferences, reminders, and feedback."""

from datetime import datetime, time
import uuid

from pydantic import Field

from app.models.enums import (
    FeedbackModerationStatus,
    FeedbackTargetType,
    NotificationChannel,
    NotificationStatus,
    ReminderStatus,
    ReminderType,
)
from app.schemas.common import ORMBaseSchema


class NotificationRead(ORMBaseSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    notification_type: str
    channel: NotificationChannel
    title: str
    body: str
    action_url: str | None = None
    related_entity_type: str | None = None
    related_entity_id: uuid.UUID | None = None
    status: NotificationStatus
    sent_at: datetime | None = None
    read_at: datetime | None = None
    created_at: datetime


class NotificationPreferenceRead(ORMBaseSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    email_enabled: bool
    sms_enabled: bool
    push_enabled: bool
    in_app_enabled: bool
    appointment_reminders: bool
    pharmacy_updates: bool
    security_alerts: bool
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None
    updated_at: datetime


class ReminderRead(ORMBaseSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    appointment_id: uuid.UUID | None = None
    pharmacy_order_id: uuid.UUID | None = None
    reminder_type: ReminderType
    scheduled_for: datetime
    channel: NotificationChannel
    status: ReminderStatus
    sent_at: datetime | None = None
    created_at: datetime


class FeedbackCreate(ORMBaseSchema):
    target_type: FeedbackTargetType
    target_id: uuid.UUID | None = None
    appointment_id: uuid.UUID | None = None
    pharmacy_order_id: uuid.UUID | None = None
    rating: int = Field(ge=1, le=5)
    comment: str | None = None
    is_anonymous: bool = False


class FeedbackRead(ORMBaseSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    target_type: FeedbackTargetType
    target_id: uuid.UUID | None = None
    appointment_id: uuid.UUID | None = None
    pharmacy_order_id: uuid.UUID | None = None
    rating: int
    comment: str | None = None
    is_anonymous: bool
    moderation_status: FeedbackModerationStatus
    created_at: datetime
