# MediSense AI Backend & API Documentation

FastAPI + SQLAlchemy + PostgreSQL + Alembic backend for **MediSense AI** (Team Nexora).

## Architecture Overview

- `app/core/`: Environment config (`config.py`), Argon2id password hashing + JWT + HMAC/QR utilities (`security.py`), exception handlers (`exceptions.py`), and RBAC/ownership/consent FastAPI dependencies (`dependencies.py`).
- `app/db/`: SQLAlchemy 2.0 `Base` with Alembic naming conventions and `SessionLocal` / `get_db`.
- `app/models/`: Normalized relational models covering users, token revocations, patient profiles, medical histories, reports, symptom assessments, consent grants, emergency cards, hospitals, departments, doctors, availability slots, staff, appointments, consultations, follow-ups, doctor notes, QR references, payment transactions/webhooks, pharmacies, pharmacy orders/items, Hospital Connect enquiries/queue/handoffs, notifications, feedback, audit logs, and system configs.
- `app/schemas/`: Pydantic v2 DTOs with strict input validation.
- `app/services/`: Reusable business logic and adapters:
  - `location_service.py`: OpenStreetMap Nominatim + Overpass (and optional Google Maps) adapter without fabricating facility data.
  - `payment_service.py`: Razorpay test-mode adapter + server-signed sandbox fallback (never trusts bare frontend confirmations).
  - `qr_service.py`: Expiring, purpose-separated (`appointment` vs `payment`) signed QR tokens containing zero PHI.
  - `appointment_service.py`: Slot locking, pending creation, payment/pay-at-hospital confirmation, cancellation, rescheduling, and staff check-in.
  - `pharmacy_service.py`: Strict pharmacy order state machine (`REQUESTED`, `AWAITING_PHARMACIST_REVIEW`, `CONFIRMED`, `PREPARING`, `READY_FOR_PICKUP`, `OUT_FOR_DELIVERY`, `DELIVERED`, `CANCELLED`, `REJECTED`).
  - `notification_service.py`: Notification adapter interface with in-app persistence and extensible email/SMS channel hooks.
  - `audit_service.py`: Security and operational audit trail.

## API Endpoint Groups (`/api/v1`)

| Prefix | Role Access | Capabilities |
| :--- | :--- | :--- |
| `/api/v1/auth` | Public / Authenticated | Patient registration, login, logout (JWT JTI revocation), `/me`, password change |
| `/api/v1/patients` | `patient` (self-only) | Profile, dashboard, medical history, reports + protected downloads, timeline, emergency card, consent grant/revoke, symptom assessments, notifications, feedback |
| `/api/v1/doctors` | `doctor` | Profile, availability slots, appointments, authorized patient list, consent verification, consent-gated medical records & report downloads, consultations, follow-ups, clinical notes |
| `/api/v1/hospitals` | Public / Authenticated | Hospital discovery, geolocation/manual nearby search (OSM/Google), emergency discovery, departments, doctor discovery, slot availability, directions |
| `/api/v1/appointments` | `patient`, `receptionist`, `admin` | Book pending slot, confirm, cancel, reschedule, appointment QR generation & staff QR check-in |
| `/api/v1/payments` | `patient`, `receptionist`, `admin` | Server-side Razorpay/sandbox order creation, signature verification, sandbox confirmation, Razorpay webhook, payment QR generation & verification, counter payment collection |
| `/api/v1/pharmacies` | Public / `patient`, `pharmacy_staff` | Pharmacy & service-area discovery, pickup/delivery order creation, pharmacist review, state-machine status updates, order tracking & history |
| `/api/v1/hospital-connect` | `patient`, `receptionist`, `admin` | Operational info, appointment lookup, booking requests, check-in + queue tickets, enquiries, billing/report/follow-up status summary, AI-to-human staff handoffs |
| `/api/v1/admin` | `admin` | User/role management, hospital/department/pharmacy/doctor/staff provisioning, feedback responses, aggregate analytics, audit logs, system config (no unrestricted patient medical record access) |

## Database Migrations

```powershell
cd backend
alembic upgrade head
```

To create a new migration after updating ORM models:

```powershell
cd backend
alembic revision --autogenerate -m "describe_change"
```
