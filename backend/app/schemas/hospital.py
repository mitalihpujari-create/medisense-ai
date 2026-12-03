"""Hospital, department, doctor discovery, availability, and location schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import EmailStr, Field

from app.schemas.common import BaseSchema


class DepartmentCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=40)
    description: str | None = Field(default=None, max_length=1000)
    floor_or_wing: str | None = Field(default=None, max_length=80)


class DepartmentOut(BaseSchema):
    id: str
    hospital_id: str
    name: str
    code: str
    description: str | None = None
    floor_or_wing: str | None = None
    is_active: bool


class HospitalCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=200)
    code: str = Field(min_length=2, max_length=40)
    address: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    country: str | None = Field(default=None, max_length=80)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    opening_hours: dict[str, Any] | None = None
    bed_capacity: int | None = Field(default=None, ge=0)
    available_beds: int | None = Field(default=None, ge=0)
    emergency_services: bool | None = None


class HospitalUpdate(BaseSchema):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    address: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    country: str | None = Field(default=None, max_length=80)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    phone: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    opening_hours: dict[str, Any] | None = None
    bed_capacity: int | None = Field(default=None, ge=0)
    available_beds: int | None = Field(default=None, ge=0)
    emergency_services: bool | None = None
    is_active: bool | None = None


class HospitalOut(BaseSchema):
    id: str
    name: str
    code: str
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    phone: str | None = None
    email: str | None = None
    opening_hours: dict[str, Any] | None = None
    bed_capacity: int | None = None
    available_beds: int | None = None
    emergency_services: bool | None = None
    source: str
    is_active: bool
    distance_km: float | None = None


class DoctorDiscoveryOut(BaseSchema):
    id: str
    user_id: str
    full_name: str
    hospital_id: str
    hospital_name: str | None = None
    department_id: str | None = None
    department_name: str | None = None
    specialization: str
    registration_number: str
    qualification: str | None = None
    experience_years: int | None = None
    consultation_fee: Decimal
    bio: str | None = None
    is_verified: bool


class DoctorProfileUpdate(BaseSchema):
    department_id: str | None = None
    specialization: str | None = Field(default=None, max_length=120)
    qualification: str | None = Field(default=None, max_length=200)
    experience_years: int | None = Field(default=None, ge=0, le=80)
    consultation_fee: Decimal | None = Field(default=None, ge=0)
    bio: str | None = Field(default=None, max_length=2000)


class DoctorAvailabilityCreate(BaseSchema):
    start_time: datetime
    end_time: datetime


class DoctorAvailabilityOut(BaseSchema):
    id: str
    doctor_id: str
    hospital_id: str
    start_time: datetime
    end_time: datetime
    is_booked: bool
    is_blocked: bool


class ExternalFacilityOut(BaseSchema):
    external_id: str
    name: str
    provider: str
    category: str
    address: str | None = None
    latitude: float
    longitude: float
    distance_km: float | None = None
    phone: str | None = None
    opening_hours_raw: str | None = None
    emergency_tag: str | None = None


class NearbySearchResponse(BaseSchema):
    query_latitude: float
    query_longitude: float
    radius_km: float
    registered_hospitals: list[HospitalOut]
    external_facilities: list[ExternalFacilityOut]
    external_provider: str | None = None
    provider_warnings: list[str] = Field(default_factory=list)


class DirectionsResponse(BaseSchema):
    hospital_id: str
    hospital_name: str
    destination_latitude: float | None = None
    destination_longitude: float | None = None
    origin_latitude: float | None = None
    origin_longitude: float | None = None
    openstreetmap_directions_url: str | None = None
    google_maps_directions_url: str | None = None
    estimated_straight_line_km: float | None = None
