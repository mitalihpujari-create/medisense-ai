# medisense-ai

AI-powered connected healthcare platform with Geeni, smart triage, and healthcare discovery — developed by **Team Nexora**.

## Repository Structure

```text
medisense-ai/
├── backend/
│   ├── alembic/                  # Alembic migration environment & initial schema
│   ├── app/
│   │   ├── api/v1/routers/       # Modular FastAPI routers (auth, patients, doctors, hospitals, ...)
│   │   ├── core/                 # Settings, Argon2/JWT/QR security, RBAC & consent dependencies
│   │   ├── db/                   # SQLAlchemy declarative base & session factory
│   │   ├── models/               # ORM models & domain enums
│   │   ├── schemas/              # Pydantic v2 request/response DTOs
│   │   ├── services/             # Business logic & external adapters (OSM/Google, Razorpay/Sandbox, QR, Notifications)
│   │   ├── tests/                # Pytest integration suite
│   │   └── main.py               # FastAPI application entrypoint
│   ├── alembic.ini
│   ├── pytest.ini
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

## Quick Start (Backend)

### 1. Create a Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
```

### 2. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and set your PostgreSQL URL and strong random secrets:

```powershell
Copy-Item backend\.env.example backend\.env
```

Required production/staging settings in `backend/.env`:
- `DATABASE_URL`: PostgreSQL connection string (e.g. `postgresql+psycopg://postgres:postgres@localhost:5432/medisense_ai`)
- `JWT_SECRET_KEY`: Strong random secret for JWT access tokens
- `QR_SIGNING_SECRET`: Separate strong random secret for expiring QR references
- Optional integrations:
  - `LOCATION_PROVIDER=osm` (default, zero-key OpenStreetMap Nominatim + Overpass) or `google` with `GOOGLE_MAPS_API_KEY`
  - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` (when omitted and `ALLOW_SANDBOX_PAYMENTS=true`, server-signed sandbox payment mode is used)

### 3. Run Database Migrations (PostgreSQL)

From the `backend/` directory:

```powershell
cd backend
alembic upgrade head
```

### 4. Start the FastAPI Server

From the `backend/` directory:

```powershell
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive API documentation is served automatically at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Health check: `http://localhost:8000/health`

### 5. Run Automated Tests

```powershell
cd backend
..\.venv\Scripts\pytest.exe
```

For full API module reference details, see [backend/README.md](backend/README.md).
