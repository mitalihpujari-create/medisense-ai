"""Central export of all MediSense AI SQLAlchemy ORM models.

Import this package (or `app.models`) before running `Base.metadata` operations
or Alembic autogenerate so all tables are registered on `Base.metadata`.
"""

from app.models.appointments import (
    Appointment,
    AppointmentSlot,
    AppointmentStatusHistory,
    CheckInRecord,
    QueueEntry,
)
from app.models.assistant import (
    AssistantActionLog,
    ChatMessage,
    ChatSession,
    ReceptionistCall,
    ReceptionistEnquiry,
    ReceptionistHandoff,
)
from app.models.auth import (
    DoctorProfile,
    HospitalStaffProfile,
    PatientProfile,
    PharmacyStaffProfile,
    Role,
    User,
    UserRole,
)
from app.models.facilities import (
    DoctorAvailability,
    Hospital,
    HospitalDepartment,
    HospitalDoctor,
    Pharmacy,
    PharmacyServiceArea,
)
from app.models.medical import (
    ClinicalNote,
    Consultation,
    EmergencyHealthCard,
    ExtractedReportData,
    HealthTimeline,
    MedicalReport,
    Prescription,
    PrescriptionItem,
    SymptomAssessment,
    TriageResult,
)
from app.models.notifications import (
    Feedback,
    Notification,
    NotificationPreference,
    Reminder,
)
from app.models.payments import (
    PaymentMethod,
    PaymentTransaction,
    PaymentWebhook,
)
from app.models.pharmacy import (
    OrderStatusHistory,
    PharmacyOrder,
    PharmacyOrderItem,
    PrescriptionReviewRecord,
)
from app.models.privacy import (
    AccessAuditLog,
    ConsentGrant,
    ConsentHistory,
)

__all__ = [
    "AccessAuditLog",
    "Appointment",
    "AppointmentSlot",
    "AppointmentStatusHistory",
    "AssistantActionLog",
    "ChatMessage",
    "ChatSession",
    "CheckInRecord",
    "ClinicalNote",
    "ConsentGrant",
    "ConsentHistory",
    "Consultation",
    "DoctorAvailability",
    "DoctorProfile",
    "EmergencyHealthCard",
    "ExtractedReportData",
    "Feedback",
    "HealthTimeline",
    "Hospital",
    "HospitalDepartment",
    "HospitalDoctor",
    "HospitalStaffProfile",
    "MedicalReport",
    "Notification",
    "NotificationPreference",
    "OrderStatusHistory",
    "PatientProfile",
    "PaymentMethod",
    "PaymentTransaction",
    "PaymentWebhook",
    "Pharmacy",
    "PharmacyOrder",
    "PharmacyOrderItem",
    "PharmacyServiceArea",
    "PharmacyStaffProfile",
    "Prescription",
    "PrescriptionItem",
    "PrescriptionReviewRecord",
    "QueueEntry",
    "ReceptionistCall",
    "ReceptionistEnquiry",
    "ReceptionistHandoff",
    "Reminder",
    "Role",
    "SymptomAssessment",
    "TriageResult",
    "User",
    "UserRole",
]
