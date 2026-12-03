"""AI assistant (Geeni) chat sessions, action logs, and receptionist workflows."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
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

if TYPE_CHECKING:
    from app.models.auth import HospitalStaffProfile, PatientProfile, User
    from app.models.facilities import Hospital, HospitalDepartment


class ChatSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """AI assistant or receptionist chat conversation session."""

    __tablename__ = "chat_sessions"
    __table_args__ = (
        Index("ix_chat_sessions_user_status", "user_id", "status"),
        Index("ix_chat_sessions_patient_id", "patient_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    patient_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("patient_profiles.id", ondelete="SET NULL"), nullable=True
    )
    assistant_persona: Mapped[AssistantPersona] = mapped_column(
        pg_enum(AssistantPersona, "assistant_persona_enum"),
        nullable=False,
        default=AssistantPersona.GEENI,
        server_default=AssistantPersona.GEENI.value,
    )
    channel: Mapped[CommunicationChannel] = mapped_column(
        pg_enum(CommunicationChannel, "communication_channel_enum"),
        nullable=False,
        default=CommunicationChannel.WEB,
        server_default=CommunicationChannel.WEB.value,
    )
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[ChatSessionStatus] = mapped_column(
        pg_enum(ChatSessionStatus, "chat_session_status_enum"),
        nullable=False,
        default=ChatSessionStatus.ACTIVE,
        server_default=ChatSessionStatus.ACTIVE.value,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="chat_sessions")
    patient: Mapped[PatientProfile | None] = relationship(foreign_keys=[patient_id])
    messages: Mapped[list[ChatMessage]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )
    action_logs: Mapped[list[AssistantActionLog]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Individual message within a chat session."""

    __tablename__ = "chat_messages"
    __table_args__ = (
        CheckConstraint(
            "token_count IS NULL OR token_count >= 0", name="non_negative_token_count"
        ),
        Index("ix_chat_messages_session_created", "session_id", "created_at"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )
    sender_type: Mapped[ChatSenderType] = mapped_column(
        pg_enum(ChatSenderType, "chat_sender_type_enum"), nullable=False
    )
    sender_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_metadata_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    session: Mapped[ChatSession] = relationship(back_populates="messages")
    sender_user: Mapped[User | None] = relationship(foreign_keys=[sender_user_id])


class AssistantActionLog(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Audit trail of actions proposed or executed by the AI assistant."""

    __tablename__ = "assistant_action_logs"
    __table_args__ = (
        Index("ix_assistant_action_logs_session_id", "session_id"),
        Index("ix_assistant_action_logs_user_created", "user_id", "created_at"),
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_messages.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    target_entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action_status: Mapped[AssistantActionStatus] = mapped_column(
        pg_enum(AssistantActionStatus, "assistant_action_status_enum"),
        nullable=False,
        default=AssistantActionStatus.PROPOSED,
        server_default=AssistantActionStatus.PROPOSED.value,
    )
    summary_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    session: Mapped[ChatSession] = relationship(back_populates="action_logs")
    message: Mapped[ChatMessage | None] = relationship(foreign_keys=[message_id])
    user: Mapped[User] = relationship(foreign_keys=[user_id])


class ReceptionistCall(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Inbound or outbound call handled by hospital receptionist or voice bot."""

    __tablename__ = "receptionist_calls"
    __table_args__ = (
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds >= 0",
            name="non_negative_call_duration",
        ),
        Index("ix_receptionist_calls_hospital_started", "hospital_id", "started_at"),
        Index("ix_receptionist_calls_status", "call_status"),
    )

    hospital_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True
    )
    caller_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    caller_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    handled_by_staff_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    call_direction: Mapped[CallDirection] = mapped_column(
        pg_enum(CallDirection, "call_direction_enum"), nullable=False
    )
    call_status: Mapped[CallStatus] = mapped_column(
        pg_enum(CallStatus, "call_status_enum"), nullable=False
    )
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    hospital: Mapped[Hospital | None] = relationship(foreign_keys=[hospital_id])
    caller_user: Mapped[User | None] = relationship(foreign_keys=[caller_user_id])
    handled_by_staff: Mapped[HospitalStaffProfile | None] = relationship(
        foreign_keys=[handled_by_staff_id]
    )


class ReceptionistEnquiry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Structured front-desk enquiry logged from calls, chat, or walk-ins."""

    __tablename__ = "receptionist_enquiries"
    __table_args__ = (
        Index("ix_receptionist_enquiries_hospital_status", "hospital_id", "status"),
    )

    hospital_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True
    )
    call_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("receptionist_calls.id", ondelete="SET NULL"), nullable=True
    )
    chat_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    enquiry_type: Mapped[EnquiryType] = mapped_column(
        pg_enum(EnquiryType, "enquiry_type_enum"),
        nullable=False,
        default=EnquiryType.GENERAL,
        server_default=EnquiryType.GENERAL.value,
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[EnquiryStatus] = mapped_column(
        pg_enum(EnquiryStatus, "enquiry_status_enum"),
        nullable=False,
        default=EnquiryStatus.OPEN,
        server_default=EnquiryStatus.OPEN.value,
    )
    assigned_staff_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )

    hospital: Mapped[Hospital | None] = relationship(foreign_keys=[hospital_id])
    call: Mapped[ReceptionistCall | None] = relationship(foreign_keys=[call_id])
    chat_session: Mapped[ChatSession | None] = relationship(foreign_keys=[chat_session_id])
    user: Mapped[User | None] = relationship(foreign_keys=[user_id])
    assigned_staff: Mapped[HospitalStaffProfile | None] = relationship(
        foreign_keys=[assigned_staff_id]
    )


class ReceptionistHandoff(UUIDPrimaryKeyMixin, Base):
    """Escalation / handoff from AI receptionist or staff to another staff member or department."""

    __tablename__ = "receptionist_handoffs"
    __table_args__ = (
        Index("ix_receptionist_handoffs_status_priority", "status", "priority"),
    )

    enquiry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("receptionist_enquiries.id", ondelete="SET NULL"),
        nullable=True,
    )
    chat_session_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True
    )
    call_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("receptionist_calls.id", ondelete="SET NULL"), nullable=True
    )
    from_actor_type: Mapped[HandoffActorType] = mapped_column(
        pg_enum(HandoffActorType, "handoff_actor_type_enum"), nullable=False
    )
    to_staff_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_staff_profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_departments.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[HandoffPriority] = mapped_column(
        pg_enum(HandoffPriority, "handoff_priority_enum"),
        nullable=False,
        default=HandoffPriority.NORMAL,
        server_default=HandoffPriority.NORMAL.value,
    )
    status: Mapped[HandoffStatus] = mapped_column(
        pg_enum(HandoffStatus, "handoff_status_enum"),
        nullable=False,
        default=HandoffStatus.PENDING,
        server_default=HandoffStatus.PENDING.value,
    )
    handed_off_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    enquiry: Mapped[ReceptionistEnquiry | None] = relationship(foreign_keys=[enquiry_id])
    chat_session: Mapped[ChatSession | None] = relationship(foreign_keys=[chat_session_id])
    call: Mapped[ReceptionistCall | None] = relationship(foreign_keys=[call_id])
    to_staff: Mapped[HospitalStaffProfile | None] = relationship(foreign_keys=[to_staff_id])
    department: Mapped[HospitalDepartment | None] = relationship(foreign_keys=[department_id])
