# MediSense AI — Schema Reference & Backend Model Contract

This document is the authoritative schema reference for MediSense AI (48 tables across 9 modules) and serves as the shared contract between the **Database Lead (Tanusha A)** and **Backend Lead (Priyanka)**.

> [!IMPORTANT]
> Do not rename shared SQLAlchemy model classes, table names, or primary/foreign key columns without coordinating with both the Database Lead and Backend Lead, and always accompany schema changes with an Alembic migration.

---

## Shared Model & Module Contract

All ORM models are exported centrally from [backend/app/models/__init__.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/__init__.py) and matching Pydantic v2 schemas from [backend/app/schemas/__init__.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/schemas/__init__.py).

| Domain | Module Path | ORM Models (`__tablename__`) |
| :--- | :--- | :--- |
| **A. Auth & Users** | [auth.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/auth.py) | `User` (`users`), `Role` (`roles`), `UserRole` (`user_roles`), `PatientProfile` (`patient_profiles`), `DoctorProfile` (`doctor_profiles`), `HospitalStaffProfile` (`hospital_staff_profiles`), `PharmacyStaffProfile` (`pharmacy_staff_profiles`) |
| **B. Facilities** | [facilities.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/facilities.py) | `Hospital` (`hospitals`), `HospitalDepartment` (`hospital_departments`), `HospitalDoctor` (`hospital_doctors`), `DoctorAvailability` (`doctor_availability`), `Pharmacy` (`pharmacies`), `PharmacyServiceArea` (`pharmacy_service_areas`) |
| **C. Medical Info** | [medical.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/medical.py) | `MedicalReport` (`medical_reports`), `ExtractedReportData` (`extracted_report_data`), `SymptomAssessment` (`symptom_assessments`), `TriageResult` (`triage_results`), `Consultation` (`consultations`), `ClinicalNote` (`clinical_notes`), `Prescription` (`prescriptions`), `PrescriptionItem` (`prescription_items`), `HealthTimeline` (`health_timeline`), `EmergencyHealthCard` (`emergency_health_cards`) |
| **D. Appointments** | [appointments.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/appointments.py) | `AppointmentSlot` (`appointment_slots`), `Appointment` (`appointments`), `AppointmentStatusHistory` (`appointment_status_history`), `CheckInRecord` (`check_in_records`), `QueueEntry` (`queue_entries`) |
| **E. Payments** | [payments.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/payments.py) | `PaymentMethod` (`payment_methods`), `PaymentTransaction` (`payment_transactions`), `PaymentWebhook` (`payment_webhooks`) |
| **F. Pharmacy Orders** | [pharmacy.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/pharmacy.py) | `PharmacyOrder` (`pharmacy_orders`), `PharmacyOrderItem` (`pharmacy_order_items`), `PrescriptionReviewRecord` (`prescription_review_records`), `OrderStatusHistory` (`order_status_history`) |
| **G. Privacy & Audit** | [privacy.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/privacy.py) | `ConsentGrant` (`consent_grants`), `ConsentHistory` (`consent_history`), `AccessAuditLog` (`access_audit_logs`) |
| **H. AI & Receptionist** | [assistant.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/assistant.py) | `ChatSession` (`chat_sessions`), `ChatMessage` (`chat_messages`), `AssistantActionLog` (`assistant_action_logs`), `ReceptionistCall` (`receptionist_calls`), `ReceptionistEnquiry` (`receptionist_enquiries`), `ReceptionistHandoff` (`receptionist_handoffs`) |
| **I. Notifications** | [notifications.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/notifications.py) | `Notification` (`notifications`), `NotificationPreference` (`notification_preferences`), `Reminder` (`reminders`), `Feedback` (`feedback`) |

---

## Key Design Decisions & Integrity Rules

1. **Primary Keys & Timestamps**: Every table uses a `UUID` primary key (`id`) and UTC timezone-aware `TIMESTAMPTZ` columns (`created_at`, `updated_at` / event timestamps).
2. **Enum Consistency**: All PostgreSQL enums are backed by Python `str, Enum` classes in [enums.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/enums.py) via `pg_enum(...)` in [base.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/db/base.py), ensuring `.value` strings match database enum values and Pydantic schemas identically.
3. **Referential Integrity & Deletion Behavior**:
   - Clinical records (`medical_reports`, `symptom_assessments`, `consultations`, `clinical_notes`, `prescriptions`), bookings (`appointments`), orders (`pharmacy_orders`), and payments (`payment_transactions`) use `ON DELETE RESTRICT` toward `patient_profiles`, `doctor_profiles`, `users`, `hospitals`, or `pharmacies` to prevent accidental loss of medical or financial history.
   - Owned child detail/history rows (`prescription_items`, `pharmacy_order_items`, `appointment_status_history`, `order_status_history`, `consent_history`, `chat_messages`, `extracted_report_data`) use `ON DELETE CASCADE`.
4. **Security & Privacy Invariants**:
   - `users.password_hash` stores hashed credentials only (never plaintext); `UserRead` Pydantic schema omits `password_hash`.
   - `payment_methods` stores gateway-issued tokens (`provider_payment_method_id`), optional `brand_label`, and `last4` only — **never** raw card numbers (PAN) or CVV.
   - `payment_transactions` enforces `amount_minor > 0` and a `CHECK` constraint ensuring each transaction targets exactly one payable entity (`appointment_id` XOR `pharmacy_order_id`).
   - `consent_grants` enforces a `CHECK` constraint ensuring exactly one grantee (`grantee_user_id`, `grantee_hospital_id`, or `grantee_pharmacy_id`) and tracks `granted_at`, `expires_at`, `revoked_at`, and `consent_history`.
   - `access_audit_logs` records actor, role, patient, resource, action, consent grant, outcome (`allowed`/`denied`), and PostgreSQL `INET` client IP.
5. **Performance Indexes**:
   - User lookups (`users.email`, `users.phone`, `users.account_status`), role lookups (`user_roles`).
   - Patient history queries (`(patient_id, created_at)` on medical reports, assessments, clinical notes, prescriptions, pharmacy orders; `(patient_id, event_time)` on `health_timeline`).
   - Appointment scheduling & partial open-slot index (`ix_appointment_slots_open_lookup` where `status = 'open'`), plus `(hospital_id, queue_date, status)` on `queue_entries`.
   - Geo & facility discovery (`(city, status)` and `(latitude, longitude)` on `hospitals` and `pharmacies`; `(postal_code, is_active)` on `pharmacy_service_areas`).
   - Payment references (`transaction_reference`, `provider_payment_intent_id`), consent lookups, audit logs, and unread notification retrieval (`(user_id, status, created_at)`).
