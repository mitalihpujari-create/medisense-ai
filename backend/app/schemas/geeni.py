"""Geeni AI assistant intents, booking workflow states, and chat API schemas."""

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from app.schemas.common import BaseSchema

SupportedLanguage = Literal["en", "hi", "kn"]


class GeeniIntent(StrEnum):
    FIND_DOCTOR = "FIND_DOCTOR"
    CHECK_DOCTOR_AVAILABILITY = "CHECK_DOCTOR_AVAILABILITY"
    CHECK_APPOINTMENT_AVAILABILITY = "CHECK_APPOINTMENT_AVAILABILITY"
    BOOK_APPOINTMENT = "BOOK_APPOINTMENT"
    LIST_MY_APPOINTMENTS = "LIST_MY_APPOINTMENTS"
    GET_NEXT_APPOINTMENT = "GET_NEXT_APPOINTMENT"
    CHECK_APPOINTMENT_STATUS = "CHECK_APPOINTMENT_STATUS"
    CANCEL_APPOINTMENT = "CANCEL_APPOINTMENT"
    RESCHEDULE_APPOINTMENT = "RESCHEDULE_APPOINTMENT"
    CANCEL_WORKFLOW = "CANCEL_WORKFLOW"
    GENERAL_GUIDANCE = "GENERAL_GUIDANCE"
    UNKNOWN = "UNKNOWN"


class BookingWorkflowState(StrEnum):
    IDLE = "IDLE"
    COLLECTING_SPECIALTY = "COLLECTING_SPECIALTY"
    COLLECTING_DOCTOR = "COLLECTING_DOCTOR"
    COLLECTING_DATE = "COLLECTING_DATE"
    COLLECTING_TIME = "COLLECTING_TIME"
    CHECKING_AVAILABILITY = "CHECKING_AVAILABILITY"
    SELECTING_SLOT = "SELECTING_SLOT"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    BOOKING = "BOOKING"
    BOOKED = "BOOKED"
    BOOKING_FAILED = "BOOKING_FAILED"
    CANCELLING_APPOINTMENT = "CANCELLING_APPOINTMENT"
    RESCHEDULING_APPOINTMENT = "RESCHEDULING_APPOINTMENT"


class GeeniSuggestedAction(BaseSchema):
    label: str
    route: str | None = None
    prompt: str | None = None


class GeeniChatRequest(BaseSchema):
    message: str = Field(min_length=1, max_length=2000)
    language: SupportedLanguage = "en"
    session_id: str | None = None
    context: dict[str, Any] | None = None


class GeeniChatResponse(BaseSchema):
    session_id: str
    reply: str
    language: SupportedLanguage
    intent: GeeniIntent
    workflow_state: BookingWorkflowState
    extracted_entities: dict[str, Any] = Field(default_factory=dict)
    data: dict[str, Any] = Field(default_factory=dict)
    suggested_actions: list[GeeniSuggestedAction] = Field(default_factory=list)
    audio_url: str | None = None
    disclaimer: str | None = None


class GeeniMessageOut(BaseSchema):
    id: str
    role: Literal["user", "assistant", "system"]
    content: str
    language: SupportedLanguage
    timestamp: datetime
    intent: GeeniIntent | None = None
    suggested_actions: list[GeeniSuggestedAction] = Field(default_factory=list)
    disclaimer: str | None = None
