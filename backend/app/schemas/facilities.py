"""Pydantic schemas for hospitals, departments, doctor availability, and pharmacies."""

from datetime import date, time
import uuid

from pydantic import Field

from app.models.enums import (
    AffiliationStatus,
    ConsultationMode,
    FacilityStatus,
    FacilityType,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class HospitalRead(TimestampedSchema):
    name: str
    facility_code: str
    facility_type: FacilityType
    phone: str | None = None
    email: str | None = None
    website: str | None = None
    address_line1: str
    address_line2: str | None = None
    city: str
    state: str
    postal_code: str
    country: str
    latitude: float | None = None
    longitude: float | None = None
    emergency_available: bool
    operating_hours_json: dict | None = None
    status: FacilityStatus
    is_demo: bool


class HospitalDepartmentRead(TimestampedSchema):
    hospital_id: uuid.UUID
    name: str
    code: str
    floor_or_wing: str | None = None
    description: str | None = None
    phone_extension: str | None = None
    is_active: bool


class HospitalDoctorRead(TimestampedSchema):
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    doctor_id: uuid.UUID
    consultation_room: str | None = None
    is_primary_facility: bool
    status: AffiliationStatus


class DoctorAvailabilityCreate(ORMBaseSchema):
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    specific_date: date | None = None
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(default=15, gt=0)
    consultation_mode: ConsultationMode = ConsultationMode.IN_PERSON
    is_available: bool = True


class DoctorAvailabilityRead(TimestampedSchema):
    doctor_id: uuid.UUID
    hospital_id: uuid.UUID
    day_of_week: int | None = None
    specific_date: date | None = None
    start_time: time
    end_time: time
    slot_duration_minutes: int
    consultation_mode: ConsultationMode
    is_available: bool


class PharmacyRead(TimestampedSchema):
    name: str
    license_number: str
    phone: str | None = None
    email: str | None = None
    address_line1: str
    city: str
    state: str
    postal_code: str
    country: str
    latitude: float | None = None
    longitude: float | None = None
    delivery_supported: bool
    pickup_supported: bool
    operating_hours_json: dict | None = None
    status: FacilityStatus
    is_demo: bool


class PharmacyServiceAreaRead(TimestampedSchema):
    pharmacy_id: uuid.UUID
    postal_code: str
    city: str
    state: str
    delivery_radius_km: float | None = None
    delivery_fee_minor: int
    estimated_delivery_minutes: int | None = None
    is_active: bool
