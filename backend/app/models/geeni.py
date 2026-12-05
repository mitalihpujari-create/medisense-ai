"""Geeni AI assistant conversation session and message persistence models."""

from datetime import datetime, timezone
import uuid

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class GeeniSession(Base, TimestampMixin):
    """Stores multi-turn Geeni conversation state and extracted booking/query context."""

    __tablename__ = "geeni_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    patient_id: Mapped[str | None] = mapped_column(
        ForeignKey("patient_profiles.id", ondelete="SET NULL"), index=True, nullable=True
    )
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    workflow_state: Mapped[str] = mapped_column(String(40), default="IDLE", nullable=False)
    last_intent: Mapped[str | None] = mapped_column(String(64), nullable=True)
    context_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    messages = relationship(
        "GeeniChatMessage",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="GeeniChatMessage.created_at",
    )


class GeeniChatMessage(Base):
    """Individual user or assistant turn in a Geeni session."""

    __tablename__ = "geeni_chat_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id: Mapped[str] = mapped_column(
        ForeignKey("geeni_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    intent: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    session = relationship("GeeniSession", back_populates="messages")
