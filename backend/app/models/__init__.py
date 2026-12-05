"""ORM model exports for Alembic metadata discovery."""

from app.models.appointment import Appointment, ConsultationRecord, DoctorNote, FollowUp, QRReference
from app.models.geeni import GeeniChatMessage, GeeniSession
from app.models.hospital import (
    Department,
    DoctorAvailabilitySlot,
    DoctorProfile,
    Hospital,
    HospitalStaff,
)
from app.models.hospital_connect import (
    Enquiry,
    QueueTicket,
    StaffHandoff,
)
from app.models.patient import (
    ConsentGrant,
    EmergencyCard,
    MedicalHistory,
    MedicalReport,
    PatientProfile,
    SymptomAssessment,
)
from app.models.payment import (
    PaymentTransaction,
    PaymentWebhookEvent,
)
from app.models.pharmacy import (
    Pharmacy,
    PharmacyOrder,
    PharmacyOrderItem,
    PharmacyStaff,
)
from app.models.system import (
    AuditLog,
    Feedback,
    Notification,
    SystemConfig,
)
from app.models.user import (
    RevokedToken,
    User,
)

__all__ = [
    "Appointment",
    "AuditLog",
    "ConsentGrant",
    "ConsultationRecord",
    "Department",
    "DoctorAvailabilitySlot",
    "DoctorNote",
    "DoctorProfile",
    "EmergencyCard",
    "Enquiry",
    "Feedback",
    "FollowUp",
    "GeeniChatMessage",
    "GeeniSession",
    "Hospital",
    "HospitalStaff",
    "MedicalHistory",
    "MedicalReport",
    "Notification",
    "PatientProfile",
    "PaymentTransaction",
    "PaymentWebhookEvent",
    "Pharmacy",
    "PharmacyOrder",
    "PharmacyOrderItem",
    "PharmacyStaff",
    "QRReference",
    "QueueTicket",
    "RevokedToken",
    "StaffHandoff",
    "SymptomAssessment",
    "SystemConfig",
    "User",
]