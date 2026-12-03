"""Pydantic schemas for pharmacy orders, items, and prescription reviews."""

from datetime import datetime
import uuid

from pydantic import Field

from app.models.enums import (
    FulfillmentType,
    PharmacyOrderStatus,
    PrescriptionReviewStatus,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class PharmacyOrderItemRead(ORMBaseSchema):
    id: uuid.UUID
    order_id: uuid.UUID
    medication_name: str
    dosage_strength: str | None = None
    form: str | None = None
    quantity: int
    unit_price_minor: int
    line_total_minor: int
    requires_prescription: bool
    substitution_allowed: bool
    instructions: str | None = None


class PharmacyOrderRead(TimestampedSchema):
    order_number: str
    patient_id: uuid.UUID
    pharmacy_id: uuid.UUID
    consultation_id: uuid.UUID | None = None
    prescription_id: uuid.UUID | None = None
    medical_report_id: uuid.UUID | None = None
    fulfillment_type: FulfillmentType
    delivery_address_json: dict | None = None
    status: PharmacyOrderStatus
    subtotal_minor: int
    delivery_fee_minor: int
    total_minor: int
    currency: str
    notes: str | None = None
    items: list[PharmacyOrderItemRead] = Field(default_factory=list)


class PrescriptionReviewRecordRead(ORMBaseSchema):
    id: uuid.UUID
    order_id: uuid.UUID
    reviewer_staff_id: uuid.UUID
    prescription_id: uuid.UUID | None = None
    medical_report_id: uuid.UUID | None = None
    review_status: PrescriptionReviewStatus
    review_notes: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime
