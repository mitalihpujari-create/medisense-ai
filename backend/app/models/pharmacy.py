"""Pharmacy orders, items, prescription reviews, and order status history."""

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
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin, pg_enum
from app.models.enums import (
    FulfillmentType,
    PharmacyOrderStatus,
    PrescriptionReviewStatus,
)

if TYPE_CHECKING:
    from app.models.auth import PatientProfile, PharmacyStaffProfile, User
    from app.models.facilities import Pharmacy
    from app.models.medical import Consultation, MedicalReport, Prescription
    from app.models.payments import PaymentTransaction


class PharmacyOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Pharmacy medication order supporting pickup and delivery workflows."""

    __tablename__ = "pharmacy_orders"
    __table_args__ = (
        CheckConstraint("subtotal_minor >= 0", name="non_negative_subtotal"),
        CheckConstraint("delivery_fee_minor >= 0", name="non_negative_order_delivery_fee"),
        CheckConstraint("total_minor >= 0", name="non_negative_total"),
        Index("ix_pharmacy_orders_patient_created", "patient_id", "created_at"),
        Index("ix_pharmacy_orders_pharmacy_status", "pharmacy_id", "status"),
    )

    order_number: Mapped[str] = mapped_column(String(48), nullable=False, unique=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    pharmacy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacies.id", ondelete="RESTRICT"), nullable=False
    )
    consultation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultations.id", ondelete="SET NULL"), nullable=True
    )
    prescription_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True
    )
    medical_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("medical_reports.id", ondelete="SET NULL"), nullable=True
    )
    fulfillment_type: Mapped[FulfillmentType] = mapped_column(
        pg_enum(FulfillmentType, "fulfillment_type_enum"), nullable=False
    )
    delivery_address_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[PharmacyOrderStatus] = mapped_column(
        pg_enum(PharmacyOrderStatus, "pharmacy_order_status_enum"),
        nullable=False,
        default=PharmacyOrderStatus.DRAFT,
        server_default=PharmacyOrderStatus.DRAFT.value,
    )
    subtotal_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    delivery_fee_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    total_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    currency: Mapped[str] = mapped_column(
        String(3), nullable=False, default="INR", server_default="INR"
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    patient: Mapped[PatientProfile] = relationship(back_populates="pharmacy_orders")
    pharmacy: Mapped[Pharmacy] = relationship(back_populates="orders")
    consultation: Mapped[Consultation | None] = relationship(foreign_keys=[consultation_id])
    prescription: Mapped[Prescription | None] = relationship(back_populates="pharmacy_orders")
    medical_report: Mapped[MedicalReport | None] = relationship(foreign_keys=[medical_report_id])
    items: Mapped[list[PharmacyOrderItem]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    prescription_reviews: Mapped[list[PrescriptionReviewRecord]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    status_history: Mapped[list[OrderStatusHistory]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    payment_transactions: Mapped[list[PaymentTransaction]] = relationship(
        back_populates="pharmacy_order"
    )


class PharmacyOrderItem(UUIDPrimaryKeyMixin, Base):
    """Line item within a pharmacy order."""

    __tablename__ = "pharmacy_order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="positive_order_item_quantity"),
        CheckConstraint("unit_price_minor >= 0", name="non_negative_unit_price"),
        CheckConstraint("line_total_minor >= 0", name="non_negative_line_total"),
        Index("ix_pharmacy_order_items_order_id", "order_id"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacy_orders.id", ondelete="CASCADE"), nullable=False
    )
    medication_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage_strength: Mapped[str | None] = mapped_column(String(80), nullable=True)
    form: Mapped[str | None] = mapped_column(String(64), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    unit_price_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    line_total_minor: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    requires_prescription: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    substitution_allowed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    order: Mapped[PharmacyOrder] = relationship(back_populates="items")


class PrescriptionReviewRecord(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Pharmacist verification record for prescription-backed pharmacy orders."""

    __tablename__ = "prescription_review_records"
    __table_args__ = (
        Index("ix_prescription_reviews_order_id", "order_id"),
        Index("ix_prescription_reviews_reviewer_id", "reviewer_staff_id"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacy_orders.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_staff_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("pharmacy_staff_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    prescription_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True
    )
    medical_report_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("medical_reports.id", ondelete="SET NULL"), nullable=True
    )
    review_status: Mapped[PrescriptionReviewStatus] = mapped_column(
        pg_enum(PrescriptionReviewStatus, "prescription_review_status_enum"),
        nullable=False,
        default=PrescriptionReviewStatus.PENDING,
        server_default=PrescriptionReviewStatus.PENDING.value,
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    order: Mapped[PharmacyOrder] = relationship(back_populates="prescription_reviews")
    reviewer_staff: Mapped[PharmacyStaffProfile] = relationship(
        back_populates="prescription_reviews"
    )
    prescription: Mapped[Prescription | None] = relationship(foreign_keys=[prescription_id])
    medical_report: Mapped[MedicalReport | None] = relationship(foreign_keys=[medical_report_id])


class OrderStatusHistory(UUIDPrimaryKeyMixin, Base):
    """Immutable audit trail of pharmacy order status changes."""

    __tablename__ = "order_status_history"
    __table_args__ = (
        Index("ix_order_status_history_order_changed", "order_id", "changed_at"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pharmacy_orders.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    order: Mapped[PharmacyOrder] = relationship(back_populates="status_history")
    changed_by_user: Mapped[User | None] = relationship(foreign_keys=[changed_by_user_id])
