"""Pharmacy discovery and prescription order lifecycle schemas."""

from datetime import datetime
from typing import Any

from pydantic import Field

from app.models.enums import FulfillmentType, PharmacyOrderStatus
from app.schemas.common import BaseSchema


class PharmacyCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=40)
    hospital_id: str | None = None
    address: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    service_areas: list[str] = Field(default_factory=list)
    supports_pickup: bool = True
    supports_delivery: bool = False
    operating_hours: dict[str, Any] | None = None


class PharmacyOut(BaseSchema):
    id: str
    name: str
    code: str
    hospital_id: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    phone: str | None = None
    service_areas: list[str]
    supports_pickup: bool
    supports_delivery: bool
    operating_hours: dict[str, Any] | None = None
    is_active: bool


class PharmacyOrderItemIn(BaseSchema):
    medicine_name: str = Field(min_length=1, max_length=200)
    dosage: str | None = Field(default=None, max_length=80)
    quantity: int = Field(default=1, ge=1, le=100)
    instructions: str | None = Field(default=None, max_length=500)


class PharmacyOrderItemOut(BaseSchema):
    id: str
    medicine_name: str
    dosage: str | None = None
    quantity: int
    instructions: str | None = None


class PharmacyOrderCreate(BaseSchema):
    pharmacy_id: str
    prescription_report_id: str | None = None
    consultation_id: str | None = None
    fulfillment_type: FulfillmentType = FulfillmentType.PICKUP
    delivery_address: str | None = Field(default=None, max_length=300)
    delivery_postal_code: str | None = Field(default=None, max_length=20)
    requires_pharmacist_review: bool = True
    items: list[PharmacyOrderItemIn] = Field(min_length=1)


class PharmacyReviewRequest(BaseSchema):
    approved: bool
    notes: str | None = Field(default=None, max_length=1000)
    rejection_reason: str | None = Field(default=None, max_length=1000)


class PharmacyStatusUpdateRequest(BaseSchema):
    status: PharmacyOrderStatus
    notes: str | None = Field(default=None, max_length=1000)


class PharmacyCancelRequest(BaseSchema):
    reason: str | None = Field(default=None, max_length=500)


class PharmacyOrderOut(BaseSchema):
    id: str
    reference_code: str
    patient_id: str
    pharmacy_id: str
    prescription_report_id: str | None = None
    consultation_id: str | None = None
    fulfillment_type: FulfillmentType
    delivery_address: str | None = None
    delivery_postal_code: str | None = None
    requires_pharmacist_review: bool
    status: PharmacyOrderStatus
    reviewed_by_user_id: str | None = None
    reviewed_at: datetime | None = None
    review_notes: str | None = None
    rejection_reason: str | None = None
    cancellation_reason: str | None = None
    status_history: list[dict[str, Any]]
    items: list[PharmacyOrderItemOut]
    created_at: datetime
    updated_at: datetime
