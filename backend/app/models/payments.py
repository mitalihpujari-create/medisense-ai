"""Payment methods (tokenized only), transactions, and webhook verification records."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    PaymentMethodType,
    PaymentStatus,
    WebhookProcessingStatus,
)

if TYPE_CHECKING:
    from app.models.appointments import Appointment
    from app.models.auth import User
    from app.models.pharmacy import PharmacyOrder


class PaymentMethod(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tokenized payment instrument reference from a payment gateway.

    Security invariant: never store raw card numbers (PAN), CVV, or magnetic stripe data.
    """

    __tablename__ = "payment_methods"
    __table_args__ = (
        CheckConstraint(
            "expiry_month IS NULL OR (expiry_month >= 1 AND expiry_month <= 12)",
            name="valid_expiry_month",
        ),
        CheckConstraint(
            "expiry_year IS NULL OR (expiry_year >= 2020 AND expiry_year <= 2100)",
            name="valid_expiry_year",
        ),
        Index("ix_payment_methods_user_active", "user_id", "is_active"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_customer_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_payment_method_id: Mapped[str] = mapped_column(
        String(128), nullable=False, unique=True
    )
    method_type: Mapped[PaymentMethodType] = mapped_column(
        pg_enum(PaymentMethodType, "payment_method_type_enum"), nullable=False
    )
    brand_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    expiry_month: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    expiry_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    is_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    user: Mapped[User] = relationship(back_populates="payment_methods")
    transactions: Mapped[list[PaymentTransaction]] = relationship(
        back_populates="payment_method"
    )


class PaymentTransaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Payment transaction linked to either an appointment or a pharmacy order."""

    __tablename__ = "payment_transactions"
    __table_args__ = (
        CheckConstraint("amount_minor > 0", name="positive_payment_amount"),
        CheckConstraint(
            "((CASE WHEN appointment_id IS NOT NULL THEN 1 ELSE 0 END) "
            "+ (CASE WHEN pharmacy_order_id IS NOT NULL THEN 1 ELSE 0 END)) = 1",
            name="exactly_one_payable_target",
        ),
        Index("ix_payment_transactions_user_created", "user_id", "created_at"),
        Index("ix_payment_transactions_status", "status"),
        Index("ix_payment_transactions_appointment_id", "appointment_id"),
        Index("ix_payment_transactions_pharmacy_order_id", "pharmacy_order_id"),
    )

    transaction_reference: Mapped[str] = mapped_column(
        String(80), nullable=False, unique=True, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("appointments.id", ondelete="RESTRICT"), nullable=True
    )
    pharmacy_order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacy_orders.id", ondelete="RESTRICT"), nullable=True
    )
    payment_method_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payment_methods.id", ondelete="SET NULL"), nullable=True
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_payment_intent_id: Mapped[str | None] = mapped_column(
        String(128), nullable=True, unique=True
    )
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )
    status: Mapped[PaymentStatus] = mapped_column(
        pg_enum(PaymentStatus, "payment_status_enum"),
        nullable=False,
        default=PaymentStatus.INITIATED,
        server_default=PaymentStatus.INITIATED.value,
    )
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="payment_transactions")
    appointment: Mapped[Appointment | None] = relationship(back_populates="payment_transactions")
    pharmacy_order: Mapped[PharmacyOrder | None] = relationship(
        back_populates="payment_transactions"
    )
    payment_method: Mapped[PaymentMethod | None] = relationship(back_populates="transactions")
    webhooks: Mapped[list[PaymentWebhook]] = relationship(back_populates="transaction")


class PaymentWebhook(UUIDPrimaryKeyMixin, Base):
    """Idempotent webhook verification log from payment providers."""

    __tablename__ = "payment_webhooks"
    __table_args__ = (
        Index("ix_payment_webhooks_transaction_id", "transaction_id"),
        Index("ix_payment_webhooks_processing_status", "processing_status"),
    )

    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_event_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    transaction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("payment_transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    signature_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    processing_status: Mapped[WebhookProcessingStatus] = mapped_column(
        pg_enum(WebhookProcessingStatus, "webhook_processing_status_enum"),
        nullable=False,
        default=WebhookProcessingStatus.RECEIVED,
        server_default=WebhookProcessingStatus.RECEIVED.value,
    )
    payload_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    transaction: Mapped[PaymentTransaction | None] = relationship(back_populates="webhooks")
