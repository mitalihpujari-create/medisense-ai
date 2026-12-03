"""Pharmacy, pharmacy staff, and pharmacy order lifecycle models."""

from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import FulfillmentType, PharmacyOrderStatus


class Pharmacy(Base, TimestampMixin):
    __tablename__ = "pharmacies"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    hospital_id: Mapped[str | None] = mapped_column(
        ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True
    )
    address: Mapped[str | None] = mapped_column(String(300), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    service_areas: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    supports_pickup: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_delivery: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    operating_hours: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PharmacyStaff(Base, TimestampMixin):
    __tablename__ = "pharmacy_staff"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    pharmacy_id: Mapped[str] = mapped_column(
        ForeignKey("pharmacies.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    license_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    role_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="pharmacy_staff_profile")


class PharmacyOrder(Base, TimestampMixin):
    __tablename__ = "pharmacy_orders"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    reference_code: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    patient_id: Mapped[str] = mapped_column(
        ForeignKey("patient_profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    pharmacy_id: Mapped[str] = mapped_column(
        ForeignKey("pharmacies.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    prescription_report_id: Mapped[str | None] = mapped_column(
        ForeignKey("medical_reports.id", ondelete="SET NULL"), nullable=True
    )
    consultation_id: Mapped[str | None] = mapped_column(
        ForeignKey("consultation_records.id", ondelete="SET NULL"), nullable=True
    )
    fulfillment_type: Mapped[str] = mapped_column(
        String(20), default=FulfillmentType.PICKUP.value, nullable=False
    )
    delivery_address: Mapped[str | None] = mapped_column(String(300), nullable=True)
    delivery_postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    requires_pharmacist_review: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(40),
        default=PharmacyOrderStatus.REQUESTED.value,
        index=True,
        nullable=False,
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status_history: Mapped[list[dict]] = mapped_column(
        JSON, default=list, nullable=False
    )

    items = relationship(
        "PharmacyOrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )


class PharmacyOrderItem(Base):
    __tablename__ = "pharmacy_order_items"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    order_id: Mapped[str] = mapped_column(
        ForeignKey("pharmacy_orders.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    medicine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str | None] = mapped_column(String(80), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    order = relationship("PharmacyOrder", back_populates="items")