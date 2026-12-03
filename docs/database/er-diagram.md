# MediSense AI — Entity-Relationship Diagrams

This document illustrates the PostgreSQL relational architecture for **MediSense AI** across all 48 tables and 9 functional domains.

## 1. Core Platform Overview (Primary Entities)

```mermaid
erDiagram
    users ||--o{ user_roles : has
    roles ||--o{ user_roles : assigned_in
    users ||--o| patient_profiles : owns
    users ||--o| doctor_profiles : owns
    users ||--o| hospital_staff_profiles : owns
    users ||--o| pharmacy_staff_profiles : owns

    hospitals ||--o{ hospital_departments : contains
    hospitals ||--o{ hospital_doctors : affiliates
    hospital_departments ||--o{ hospital_doctors : groups
    doctor_profiles ||--o{ hospital_doctors : works_at
    doctor_profiles ||--o{ doctor_availability : defines
    hospitals ||--o{ doctor_availability : hosts

    doctor_availability ||--o{ appointment_slots : generates
    appointment_slots ||--o| appointments : books
    patient_profiles ||--o{ appointments : books
    doctor_profiles ||--o{ appointments : attends
    hospitals ||--o{ appointments : hosts
    appointments ||--o| consultations : leads_to

    patient_profiles ||--o{ medical_reports : owns
    medical_reports ||--o| extracted_report_data : extracts
    patient_profiles ||--o{ symptom_assessments : submits
    symptom_assessments ||--o| triage_results : produces
    consultations ||--o{ clinical_notes : records
    consultations ||--o{ prescriptions : issues
    prescriptions ||--o{ prescription_items : contains

    patient_profiles ||--o{ pharmacy_orders : places
    pharmacies ||--o{ pharmacy_orders : fulfills
    prescriptions ||--o{ pharmacy_orders : backs
    pharmacy_orders ||--o{ pharmacy_order_items : contains

    users ||--o{ payment_transactions : initiates
    appointments ||--o{ payment_transactions : paid_by
    pharmacy_orders ||--o{ payment_transactions : paid_by
    payment_transactions ||--o{ payment_webhooks : verified_by

    patient_profiles ||--o{ consent_grants : grants
    users ||--o{ notifications : receives
    users ||--o{ chat_sessions : opens
    chat_sessions ||--o{ chat_messages : contains
```

## 2. Clinical, Appointments, Queue & Privacy Detail

```mermaid
erDiagram
    appointments {
        uuid id PK
        string booking_reference UK
        uuid patient_id FK
        uuid doctor_id FK
        uuid hospital_id FK
        uuid slot_id FK
        uuid triage_result_id FK
        timestamptz scheduled_start
        enum status
    }

    appointments ||--o{ appointment_status_history : tracks
    appointments ||--o| check_in_records : checks_in
    check_in_records ||--o| queue_entries : enqueues
    appointments ||--o| queue_entries : assigns

    patient_profiles ||--o{ health_timeline : summarizes
    patient_profiles ||--o| emergency_health_cards : holds

    pharmacy_orders ||--o{ prescription_review_records : reviewed_in
    pharmacy_staff_profiles ||--o{ prescription_review_records : reviews
    pharmacy_orders ||--o{ order_status_history : tracks

    pharmacies ||--o{ pharmacy_service_areas : serves

    consent_grants ||--o{ consent_history : logs
    consent_grants ||--o{ access_audit_logs : authorizes
    patient_profiles ||--o{ access_audit_logs : subject_of
```

## 3. AI Assistant (Geeni), Receptionist & Notifications

```mermaid
erDiagram
    chat_sessions ||--o{ chat_messages : contains
    chat_sessions ||--o{ assistant_action_logs : executes
    chat_sessions ||--o{ symptom_assessments : starts

    hospitals ||--o{ receptionist_calls : receives
    receptionist_calls ||--o{ receptionist_enquiries : creates
    chat_sessions ||--o{ receptionist_enquiries : logs
    receptionist_enquiries ||--o{ receptionist_handoffs : escalates
    hospital_staff_profiles ||--o{ receptionist_handoffs : handles

    users ||--o| notification_preferences : configures
    users ||--o{ reminders : schedules
    users ||--o{ feedback : submits
```
