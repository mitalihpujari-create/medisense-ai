"""Pydantic schemas for tokenized payment methods, transactions, and webhooks."""

from datetime import datetime
import uuid

from pydantic import Field

from app.models.enums import (
    PaymentMethodType,
    PaymentStatus,
    WebhookProcessingStatus,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class PaymentMethodCreate(ORMBaseSchema):
    """Stores gateway-issued token references only; never raw card numbers or CVV."""

    provider: str = Field(max_length=40)
    provider_customer_id: str | None = Field(default=None, max_length=128)
    provider_payment_method_id: str = Field(max_length=128)
    method_type: PaymentMethodType
    brand_label: str | None = Field(default=None, max_length=40)
    last4: str | None = Field(default=None, min_length=4, max_length=4)
    expiry_month: int | None = Field(default=None, ge=1, le=12)
    expiry_year: int | None = Field(default=None, ge=2020, le=2100)
    is_default: bool = False


class PaymentMethodRead(TimestampedSchema):
    user_id: uuid.UUID
    provider: str
    provider_payment_method_id: str
    method_type: PaymentMethodType
    brand_label: str | None = None
    last4: str | None = None
    expiry_month: int | None = None
    expiry_year: int | None = None
    is_default: bool
    is_active: bool


class PaymentTransactionRead(TimestampedSchema):
    transaction_reference: str
    user_id: uuid.UUID
    appointment_id: uuid.UUID | None = None
    pharmacy_order_id: uuid.UUID | None = None
    payment_method_id: uuid.UUID | None = None
    provider: str
    provider_payment_intent_id: str | None = None
    amount_minor: int
    currency: str
    status: PaymentStatus
    failure_reason: str | None = None
    paid_at: datetime | None = None


class PaymentWebhookRead(ORMBaseSchema):
    id: uuid.UUID
    provider: str
    provider_event_id: str
    event_type: str
    transaction_id: uuid.UUID | None = None
    signature_verified: bool
    processing_status: WebhookProcessingStatus
    received_at: datetime
    processed_at: datetime | None = None
