"""Shared Python enums used across SQLAlchemy models and Pydantic schemas."""

from enum import Enum


class AccountStatus(str, Enum):
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class RoleCode(str, Enum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    RECEPTIONIST = "receptionist"
    PHARMACY_STAFF = "pharmacy_staff"
    HOSPITAL_ADMIN = "hospital_admin"
    ADMIN = "admin"


class DoctorVerificationStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class HospitalStaffRole(str, Enum):
    RECEPTIONIST = "receptionist"
    NURSE = "nurse"
    COORDINATOR = "coordinator"
    HOSPITAL_ADMIN = "hospital_admin"


class PharmacyStaffRole(str, Enum):
    PHARMACIST = "pharmacist"
    TECHNICIAN = "technician"
    PHARMACY_ADMIN = "pharmacy_admin"


class FacilityType(str, Enum):
    HOSPITAL = "hospital"
    CLINIC = "clinic"
    DIAGNOSTIC_CENTER = "diagnostic_center"
    URGENT_CARE = "urgent_care"


class FacilityStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"


class AffiliationStatus(str, Enum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    INACTIVE = "inactive"


class ConsultationMode(str, Enum):
    IN_PERSON = "in_person"
    TELEHEALTH = "telehealth"
    BOTH = "both"


class ReportType(str, Enum):
    LAB = "lab"
    IMAGING = "imaging"
    PRESCRIPTION = "prescription"
    DISCHARGE_SUMMARY = "discharge_summary"
    OTHER = "other"


class ExtractionStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AssessmentStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class TriageUrgency(str, Enum):
    SELF_CARE = "self_care"
    ROUTINE = "routine"
    URGENT = "urgent"
    EMERGENCY = "emergency"


class ConsultationStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ClinicalNoteType(str, Enum):
    SOAP = "soap"
    PROGRESS = "progress"
    PRESCRIPTION_NOTE = "prescription_note"
    REFERRAL = "referral"


class PrescriptionStatus(str, Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    DISPENSED = "dispensed"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class TimelineEventType(str, Enum):
    REPORT_UPLOADED = "report_uploaded"
    SYMPTOM_ASSESSMENT = "symptom_assessment"
    TRIAGE = "triage"
    APPOINTMENT = "appointment"
    CONSULTATION = "consultation"
    PRESCRIPTION = "prescription"
    PHARMACY_ORDER = "pharmacy_order"
    EMERGENCY_UPDATE = "emergency_update"


class EmergencyCardVisibility(str, Enum):
    PRIVATE = "private"
    QR_EMERGENCY_ONLY = "qr_emergency_only"


class SlotStatus(str, Enum):
    OPEN = "open"
    HELD = "held"
    BOOKED = "booked"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class AppointmentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    IN_CONSULTATION = "in_consultation"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"
    RESCHEDULED = "rescheduled"


class CheckInMethod(str, Enum):
    KIOSK = "kiosk"
    RECEPTION_DESK = "reception_desk"
    MOBILE_SELF = "mobile_self"


class QueuePriority(str, Enum):
    EMERGENCY = "emergency"
    URGENT = "urgent"
    STANDARD = "standard"


class QueueStatus(str, Enum):
    WAITING = "waiting"
    CALLED = "called"
    IN_SERVICE = "in_service"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class PaymentMethodType(str, Enum):
    CARD = "card"
    UPI = "upi"
    NETBANKING = "netbanking"
    WALLET = "wallet"


class PaymentStatus(str, Enum):
    INITIATED = "initiated"
    PENDING = "pending"
    AUTHORIZED = "authorized"
    CAPTURED = "captured"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class WebhookProcessingStatus(str, Enum):
    RECEIVED = "received"
    PROCESSED = "processed"
    IGNORED = "ignored"
    FAILED = "failed"


class FulfillmentType(str, Enum):
    PICKUP = "pickup"
    DELIVERY = "delivery"


class PharmacyOrderStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    PRESCRIPTION_REVIEW = "prescription_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PREPARING = "preparing"
    READY_FOR_PICKUP = "ready_for_pickup"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    PICKED_UP = "picked_up"
    CANCELLED = "cancelled"


class PrescriptionReviewStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    CLARIFICATION_NEEDED = "clarification_needed"
    REJECTED = "rejected"


class ConsentScope(str, Enum):
    MEDICAL_REPORTS = "medical_reports"
    CLINICAL_NOTES = "clinical_notes"
    PRESCRIPTIONS = "prescriptions"
    TRIAGE_HISTORY = "triage_history"
    EMERGENCY_CARD = "emergency_card"
    FULL_RECORD = "full_record"


class ConsentStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


class ConsentAction(str, Enum):
    GRANTED = "granted"
    UPDATED = "updated"
    RENEWED = "renewed"
    EXPIRED = "expired"
    REVOKED = "revoked"


class AuditAction(str, Enum):
    VIEW = "view"
    DOWNLOAD = "download"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    EXPORT = "export"
    CONSENT_CHECK = "consent_check"


class AuditOutcome(str, Enum):
    ALLOWED = "allowed"
    DENIED = "denied"


class AssistantPersona(str, Enum):
    GEENI = "geeni"
    TRIAGE_ASSISTANT = "triage_assistant"
    RECEPTIONIST_BOT = "receptionist_bot"


class CommunicationChannel(str, Enum):
    WEB = "web"
    MOBILE = "mobile"
    VOICE = "voice"


class ChatSessionStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    ESCALATED = "escalated"


class ChatSenderType(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    STAFF = "staff"


class AssistantActionStatus(str, Enum):
    PROPOSED = "proposed"
    EXECUTED = "executed"
    FAILED = "failed"
    REJECTED = "rejected"


class CallDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallStatus(str, Enum):
    RINGING = "ringing"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    MISSED = "missed"
    TRANSFERRED = "transferred"


class EnquiryType(str, Enum):
    APPOINTMENT = "appointment"
    BILLING = "billing"
    DIRECTIONS = "directions"
    EMERGENCY_ROUTING = "emergency_routing"
    PHARMACY = "pharmacy"
    GENERAL = "general"


class EnquiryStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class HandoffActorType(str, Enum):
    AI_RECEPTIONIST = "ai_receptionist"
    STAFF = "staff"


class HandoffPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class HandoffStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    COMPLETED = "completed"


class NotificationChannel(str, Enum):
    IN_APP = "in_app"
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"


class NotificationStatus(str, Enum):
    UNREAD = "unread"
    READ = "read"
    ARCHIVED = "archived"
    FAILED = "failed"


class ReminderType(str, Enum):
    APPOINTMENT = "appointment"
    MEDICATION_REFILL = "medication_refill"
    FOLLOW_UP = "follow_up"
    CHECK_IN = "check_in"


class ReminderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    CANCELLED = "cancelled"
    FAILED = "failed"


class FeedbackTargetType(str, Enum):
    DOCTOR = "doctor"
    HOSPITAL = "hospital"
    PHARMACY = "pharmacy"
    CONSULTATION = "consultation"
    AI_ASSISTANT = "ai_assistant"
    PLATFORM = "platform"


class FeedbackModerationStatus(str, Enum):
    PUBLISHED = "published"
    FLAGGED = "flagged"
    HIDDEN = "hidden"
