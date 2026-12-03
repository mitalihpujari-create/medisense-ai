# MediSense AI — Frontend ↔ FastAPI API Contract

Base URL: `VITE_API_BASE_URL` (default `http://localhost:8000/api/v1`).
All authenticated requests send `Authorization: Bearer <access_token>`.

## Authentication
- `POST /auth/login` -> `{ user, tokens }`
- `POST /auth/register` -> `{ user, tokens }`
- `GET /auth/me` -> `User`
- `POST /auth/logout`

## Patient & Geeni AI
- `GET /patient/profile` / `PUT /patient/profile`
- `GET /patient/records` -> `HealthRecord[]`
- `GET /patient/timeline` -> `TimelineEvent[]`
- `GET /patient/reminders` / `POST /patient/reminders` / `PATCH /patient/reminders/{id}`
- `GET /patient/pharmacy-orders` / `POST /patient/pharmacy-orders`
- `POST /ai/geeni/chat` -> `{ session_id, reply, language, suggested_actions?, audio_url?, disclaimer? }`
- `GET /ai/geeni/history?session_id=...` -> `GeeniMessage[]`

## Symptom Checker & Smart Triage
- `POST /triage/evaluate` -> `TriageResult` (`status: 'needs_followup' | 'completed'`, `urgency: 'GREEN' | 'YELLOW' | 'RED'`)
- `GET /triage/history` -> `TriageResult[]`
- `POST /triage/{id}/share` (`{ doctor_id, consent_confirmed }`) -> `TriageResult`

## Medical Reports & OCR
- `POST /reports/upload` (`multipart/form-data`: `file`, `report_date?`, `facility_name?`) -> `MedicalReport`
- `GET /reports` -> `MedicalReport[]`
- `GET /reports/{id}` -> `MedicalReport`
- `POST /reports/{id}/retry` -> `MedicalReport`
- `POST /reports/compare` (`{ report_a_id, report_b_id }`) -> `ReportComparisonResult`

## Discovery, Appointments & Payments
- `GET /discovery/facilities?q=&lat=&lon=&type=&radius_km=` -> `{ center, facilities, provider }`
- `GET /appointments/doctors?department=` -> `DoctorSummary[]`
- `GET /appointments/doctors/{id}/slots?date=YYYY-MM-DD` -> `AppointmentSlot[]`
- `POST /appointments` -> `Appointment`
- `GET /appointments/me` -> `Appointment[]`
- `POST /payments/sandbox/initiate` -> `{ payment_reference, payment_qr_payload, amount, sandbox_mode: true }`
- `POST /payments/sandbox/confirm` -> `Appointment`

## Doctor, Staff, Pharmacy & Admin Portals
- Doctor: `GET /doctor/schedule`, `GET /doctor/queue`, `GET /doctor/patients/{id}/records`, `POST /doctor/notes`
- Staff: `GET /staff/queue?search=`, `POST /staff/appointments/{id}/check-in`, `PATCH /staff/appointments/{id}/billing`, `GET /staff/ai-handoffs`, `PATCH /staff/ai-handoffs/{id}`
- Pharmacy: `GET /pharmacy/orders`, `PATCH /pharmacy/orders/{id}/status`
- Admin: `GET /admin/analytics`, `GET /admin/users`, `PATCH /admin/users/{id}/status`, `GET /admin/facilities`, `POST /admin/facilities`, `GET /admin/feedback`, `GET /admin/audit-logs`
- Notifications & Public: `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all`, `POST /public/contact`
