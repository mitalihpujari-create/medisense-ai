"""Payment order, verification, sandbox fallback, and transaction schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import Field

from app.models.enums import PaymentStatus
from app.schemas.common import BaseSchema


class PaymentOrderCreateRequest(BaseSchema):
    appointment_id: str


class PaymentTransactionOut(BaseSchema):
    id: str
    reference_code: str
    appointment_id: str
    patient_id: str
    amount: Decimal
    currency: str
    provider: str
    is_sandbox: bool
    provider_order_id: str | None = None
    provider_payment_id: str | None = None
    status: PaymentStatus
    verified_at: datetime | None = None
    created_at: datetime


class PaymentOrderOut(BaseSchema):
    transaction: PaymentTransactionOut
    checkout_payload: dict[str, Any]


class PaymentVerifyRequest(BaseSchema):
    payment_transaction_id: str
    provider_order_id: str = Field(min_length=3, max_length=120)
    provider_payment_id: str = Field(min_length=3, max_length=120)
    provider_signature: str = Field(min_length=8, max_length=255)


class SandboxPaymentConfirmRequest(BaseSchema):
    payment_transaction_id: str
    sandbox_token: str = Field(min_length=8, max_length=255)
    simulate_failure: bool = False
