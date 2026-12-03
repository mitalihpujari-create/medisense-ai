# MediSense AI — Demo Seed Data Guide

The seed module [backend/app/db/seed.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/db/seed.py) populates **idempotent, clearly labelled fictional development records** for local development and demo mode.

## Safety Rules

- All demo hospitals and pharmacies are prefixed with `[DEMO]` and marked with `is_demo = True`.
- All demo patient and doctor profiles use fictional `.example` addresses (`@medisense.example`) and `is_demo = True`.
- **Never** treat seeded facilities as real nearby hospitals and **never** commit or seed real patient medical records.
- Set `ALLOW_DEMO_SEED=false` in production environments to prevent accidental execution.

## Running the Seed Script

From `backend/` (after running `alembic upgrade head`):

```powershell
python -m app.db.seed
```

The script is **idempotent**: running it multiple times checks existing unique keys/deterministic UUIDs and inserts missing demo records without creating duplicates.

## Seeded Demo Entities

- **Roles**: `patient`, `doctor`, `receptionist`, `pharmacy_staff`, `hospital_admin`, `admin`
- **Hospitals & Departments**:
  - `[DEMO] Nexora Care General Hospital` (`DEMO-HOSP-001`) — `Cardiology`, `General Medicine`, `Emergency & Triage`
  - `[DEMO] Horizon Wellness Clinic` (`DEMO-CLINIC-002`) — `Pediatrics`
- **Pharmacies & Service Areas**:
  - `[DEMO] Nexora Community Pharmacy` (`DEMO-PHARM-LIC-001`) serving demo postal codes `560001`, `560034`
- **Demo Accounts** (all active, verified, PBKDF2-SHA256 hashed password `DemoUser!2026` in dev only):
  - Patients: `patient.aarav.demo@medisense.example`, `patient.ananya.demo@medisense.example`
  - Doctors: `dr.meera.demo@medisense.example`, `dr.rohan.demo@medisense.example`
  - Receptionist: `reception.demo@medisense.example`
  - Pharmacist: `pharmacist.demo@medisense.example`
  - Admin: `admin.demo@medisense.example`
- **Sample Workflows**:
  - Weekly `DoctorAvailability` + 3 `AppointmentSlot` rows (1 booked, 2 open)
  - 1 fictional `SymptomAssessment` + `TriageResult` + confirmed `Appointment` (`DEMO-APT-0001`) + `AppointmentStatusHistory`
  - 1 `EmergencyHealthCard` (`DEMO-EMC-0001`)
  - 1 `ConsentGrant` + `ConsentHistory` + `AccessAuditLog` + `Notification`
