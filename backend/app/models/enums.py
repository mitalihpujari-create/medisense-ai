```python
"""Domain enums shared across ORM models and Pydantic schemas."""

from enum import StrEnum


class UserRole(StrEnum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    RECEPTIONIST = "receptionist"
    PHARMACY_STAFF = "pharmacy_staff"
    ADMIN = "admin"


class AppointmentStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"


class PaymentMode(StrEnum):
    ONLINE = "online"
    PAY_AT_HOSPITAL = "pay_at_hospital"


class PaymentStatus(StrEnum):
    CREATED = "created"
    PENDING = "pending"
    VERIFIED = "verified"
    FAILED = "failed"
    REFUNDED = "refunded"
    PAY_AT_HOSPITAL_PENDING = "pay_at_hospital_pending"
    PAID_AT_HOSPITAL = "paid_at_hospital"


class QRPurpose(StrEnum):
    APPOINTMENT = "appointment"
    PAYMENT = "payment"


class PharmacyOrderStatus(StrEnum):
    REQUESTED = "REQUESTED"
    AWAITING_PHARMACIST_REVIEW = "AWAITING_PHARMACIST_REVIEW"
    CONFIRMED = "CONFIRMED"
    PREPARING = "PREPARING"
    READY_FOR_PICKUP = "READY_FOR_PICKUP"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class FulfillmentType(StrEnum):
    PICKUP = "pickup"
    DELIVERY = "delivery"


class ConsentStatus(StrEnum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"


class EnquiryStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    HANDOFF_REQUESTED = "handoff_requested"
    RESOLVED = "resolved"
    CLOSED = "closed"


class QueueStatus(StrEnum):
    WAITING = "waiting"
    CALLED = "called"
    IN_CONSULTATION = "in_consultation"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class NotificationType(StrEnum):
    APPOINTMENT_CONFIRMATION = "appointment_confirmation"
    APPOINTMENT_REMINDER = "appointment_reminder"
    PAYMENT_STATUS = "payment_status"
    PHARMACY_ORDER_UPDATE = "pharmacy_order_update"
    FOLLOW_UP_REMINDER = "follow_up_reminder"
    ACCOUNT_NOTICE = "account_notice"
```