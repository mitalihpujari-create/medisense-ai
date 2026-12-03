"""Pydantic schemas for users, roles, and role-specific profiles."""

from datetime import date, datetime
import uuid

from pydantic import Field

from app.models.enums import (
    AccountStatus,
    DoctorVerificationStatus,
    HospitalStaffRole,
    PharmacyStaffRole,
)
from app.schemas.common import ORMBaseSchema, TimestampedSchema


class RoleRead(TimestampedSchema):
    code: str
    name: str
    description: str | None = None


class UserCreate(ORMBaseSchema):
    email: str = Field(max_length=255)
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=150)


class UserRead(TimestampedSchema):
    """Public/authenticated user view; never exposes password_hash."""

    email: str
    phone: str | None = None
    full_name: str
    account_status: AccountStatus
    is_verified: bool
    last_login_at: datetime | None = None


class PatientProfileCreate(ORMBaseSchema):
    date_of_birth: date | None = None
    sex_at_birth: str | None = Field(default=None, max_length=32)
    blood_group: str | None = Field(default=None, max_length=8)
    height_cm: float | None = Field(default=None, gt=0, lt=300)
    weight_kg: float | None = Field(default=None, gt=0, lt=500)
    preferred_language: str = Field(default="en", max_length=16)
    address_line: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    allergies_summary: str | None = None
    chronic_conditions_summary: str | None = None


class PatientProfileRead(TimestampedSchema):
    user_id: uuid.UUID
    date_of_birth: date | None = None
    sex_at_birth: str | None = None
    blood_group: str | None = None
    height_cm: float | None = None
    weight_kg: float | None = None
    preferred_language: str
    address_line: str | None = None
    city: str | None = None
    state: str | None = None
    postal_code: str | None = None
    country: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    allergies_summary: str | None = None
    chronic_conditions_summary: str | None = None
    is_demo: bool


class DoctorProfileCreate(ORMBaseSchema):
    medical_license_number: str = Field(max_length=80)
    specialization: str = Field(max_length=120)
    sub_specialization: str | None = None
    qualifications: str | None = None
    years_of_experience: int = Field(default=0, ge=0)
    bio: str | None = None
    consultation_fee_minor: int = Field(default=0, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)


class DoctorProfileRead(TimestampedSchema):
    user_id: uuid.UUID
    medical_license_number: str
    specialization: str
    sub_specialization: str | None = None
    qualifications: str | None = None
    years_of_experience: int
    bio: str | None = None
    consultation_fee_minor: int
    currency: str
    verification_status: DoctorVerificationStatus
    is_demo: bool


class HospitalStaffProfileRead(TimestampedSchema):
    user_id: uuid.UUID
    hospital_id: uuid.UUID
    department_id: uuid.UUID | None = None
    staff_role: HospitalStaffRole
    employee_code: str | None = None
    is_active: bool
    is_demo: bool


class PharmacyStaffProfileRead(TimestampedSchema):
    user_id: uuid.UUID
    pharmacy_id: uuid.UUID
    license_number: str | None = None
    staff_role: PharmacyStaffRole
    is_active: bool
    is_demo: bool
