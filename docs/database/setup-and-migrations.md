# MediSense AI — Database Setup & Migration Guide

## 1. Prerequisites

- **Python**: 3.11+
- **PostgreSQL**: 15 or 16+
- **Dependencies**: listed in [backend/requirements.txt](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/requirements.txt) and [backend/pyproject.toml](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/pyproject.toml).

## 2. Create Local PostgreSQL Databases

Connect to PostgreSQL as a superuser (`psql -U postgres`) and create the application and test databases:

```sql
CREATE USER medisense WITH PASSWORD 'medisense_dev';
CREATE DATABASE medisense_ai OWNER medisense;
CREATE DATABASE medisense_ai_test OWNER medisense;
GRANT ALL PRIVILEGES ON DATABASE medisense_ai TO medisense;
GRANT ALL PRIVILEGES ON DATABASE medisense_ai_test TO medisense;
```

## 3. Environment Configuration

Copy [backend/.env.example](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/.env.example) to `backend/.env` and update credentials if needed:

```powershell
cd backend
Copy-Item .env.example .env
```

Install Python packages inside a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Running Alembic Migrations

All commands below run from the `backend/` directory.

- **Apply all migrations (`upgrade`)**:
  ```powershell
  alembic upgrade head
  ```
- **Verify current migration revision**:
  ```powershell
  alembic current
  ```
- **Roll back the latest migration (`downgrade`)**:
  ```powershell
  alembic downgrade -1
  ```
- **Roll back completely to empty schema**:
  ```powershell
  alembic downgrade base
  ```

## 5. Creating New Migrations

> [!IMPORTANT]
> Never alter database tables manually without a corresponding Alembic migration.

When adding or modifying models in `backend/app/models/`:

1. Ensure the model is imported in [backend/app/models/__init__.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/models/__init__.py).
2. Generate a migration with a clear, descriptive message:
   ```powershell
   alembic revision --autogenerate -m "add_example_column_to_table"
   ```
3. Inspect the generated file in `backend/alembic/versions/` to verify both `upgrade()` and `downgrade()` (including any PostgreSQL `ENUM` creations/drops).
4. Test both directions against PostgreSQL:
   ```powershell
   alembic upgrade head
   alembic downgrade -1
   alembic upgrade head
   ```

## 6. FastAPI / Backend Session Usage

- **Request dependency**: import `get_db` from [backend/app/db/session.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/db/session.py).
- **Atomic multi-step transactions**: use `with transaction_scope() as session:` from [backend/app/db/session.py](file:///C:/Users/tanus/OneDrive/Documents/GitHub/medisense-ai/backend/app/db/session.py).
- **Health check**: call `check_database_connection()`.
