"""Pydantic schemas for Geeni assistant chats and receptionist workflows."""

from datetime import datetime
import uuid

from app.models.enums import (
    AssistantActionStatus,
    AssistantPersona,
    CallDirection,
    CallStatus,
    ChatSenderType,
    ChatSessionStatus,
    CommunicationChannel,
    EnquiryStatus,
    EnquiryType,
    HandoffActorType,
    HandoffPriority,
    HandoffStatus,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class ChatSessionRead(TimestampedSchema):
    user_id: uuid.UUID
    patient_id: uuid.UUID | None = None
    assistant_persona: AssistantPersona
    channel: CommunicationChannel
    title: str | None = None
    status: ChatSessionStatus
    started_at: datetime
    ended_at: datetime | None = None


class ChatMessageRead(ORMBaseSchema):
    id: uuid.UUID
    session_id: uuid.UUID
    sender_type: ChatSenderType
    sender_user_id: uuid.UUID | None = None
    content: str
    structured_metadata_json: dict | None = None
    token_count: int | None = None
    created_at: datetime


class AssistantActionLogRead(ORMBaseSchema):
    id: uuid.UUID
    session_id: uuid.UUID
    message_id: uuid.UUID | None = None
    user_id: uuid.UUID
    action_type: str
    target_entity_type: str | None = None
    target_entity_id: uuid.UUID | None = None
    action_status: AssistantActionStatus
    summary_json: dict | None = None
    created_at: datetime


class ReceptionistCallRead(ORMBaseSchema):
    id: uuid.UUID
    hospital_id: uuid.UUID | None = None
    caller_user_id: uuid.UUID | None = None
    caller_phone: str | None = None
    handled_by_staff_id: uuid.UUID | None = None
    call_direction: CallDirection
    call_status: CallStatus
    duration_seconds: int | None = None
    summary: str | None = None
    started_at: datetime
    ended_at: datetime | None = None


class ReceptionistEnquiryRead(TimestampedSchema):
    hospital_id: uuid.UUID | None = None
    call_id: uuid.UUID | None = None
    chat_session_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    enquiry_type: EnquiryType
    subject: str
    details: str | None = None
    status: EnquiryStatus
    assigned_staff_id: uuid.UUID | None = None


class ReceptionistHandoffRead(ORMBaseSchema):
    id: uuid.UUID
    enquiry_id: uuid.UUID | None = None
    chat_session_id: uuid.UUID | None = None
    call_id: uuid.UUID | None = None
    from_actor_type: HandoffActorType
    to_staff_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    reason: str
    priority: HandoffPriority
    status: HandoffStatus
    handed_off_at: datetime
    accepted_at: datetime | None = None
