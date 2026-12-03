"""Notifications, feedback, audit logs, system config, and admin provisioning schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import EmailStr, Field

from app.models.enums import NotificationType, UserRole
from app.schemas.common import BaseSchema


class NotificationOut(BaseSchema):
    id: str
    user_id: str
    notification_type: NotificationType
    title: str
    message: str
    channel: str
    is_read: bool
    read_at: datetime | None = None
    related_entity_type: str | None = None
    related_entity_id: str | None = None
    created_at: datetime


class FeedbackCreate(BaseSchema):
    hospital_id: str | None = None
    doctor_id: str | None = None
    rating: int = Field(ge=1, le=5)
    category: str = Field(default="general", max_length=60)
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackRespond(BaseSchema):
    status: str = Field(default="reviewed", max_length=32)
    admin_response: str = Field(min_length=2, max_length=2000)


class FeedbackOut(BaseSchema):
    id: str
    user_id: str
    hospital_id: str | None = None
    doctor_id: str | None = None
    rating: int
    category: str
    comment: str | None = None
    status: str
    admin_response: str | None = None
    created_at: datetime


class AuditLogOut(BaseSchema):
    id: str
    actor_user_id: str | None = None
    actor_role: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    outcome: str
    ip_address: str | None = None
    details: dict[str, Any]
    created_at: datetime


class SystemConfigUpsert(BaseSchema):
    value: dict[str, Any]
    description: str | None = Field(default=None, max_length=500)


class SystemConfigOut(BaseSchema):
    id: str
    key: str
    value: dict[str, Any]
    description: str | None = None
    updated_by_user_id: str | None = None
    updated_at: datetime


class AdminUserCreate(BaseSchema):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=32)
    role: UserRole
    is_verified: bool = True


class AdminUserUpdate(BaseSchema):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=32)
    role: UserRole | None = None
    is_active: bool | None = None
    is_verified: bool | None = None


class AdminDoctorProvision(BaseSchema):
    user_id: str
    hospital_id: str
    department_id: str | None = None
    specialization: str = Field(min_length=2, max_length=120)
    registration_number: str = Field(min_length=3, max_length=80)
    qualification: str | None = Field(default=None, max_length=200)
    experience_years: int | None = Field(default=None, ge=0, le=80)
    consultation_fee: Decimal = Field(default=Decimal("0.00"), ge=0)
    bio: str | None = Field(default=None, max_length=2000)
    is_verified: bool = True


class AdminStaffProvision(BaseSchema):
    user_id: str
    hospital_id: str
    department_id: str | None = None
    staff_code: str = Field(min_length=2, max_length=60)
    title: str | None = Field(default=None, max_length=120)
    is_active: bool = True


class AdminPharmacyStaffProvision(BaseSchema):
    user_id: str
    pharmacy_id: str
    license_number: str | None = Field(default=None, max_length=80)
    role_title: str | None = Field(default=None, max_length=100)
    is_active: bool = True


class PlatformAnalyticsOut(BaseSchema):
    total_users: int
    users_by_role: dict[str, int]
    total_hospitals: int
    total_doctors: int
    total_pharmacies: int
    total_appointments: int
    appointments_by_status: dict[str, int]
    total_pharmacy_orders: int
    verified_payments_count: int
    open_enquiries_count: int
