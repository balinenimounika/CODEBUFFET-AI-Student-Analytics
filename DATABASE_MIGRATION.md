# CODEBUFFET — SQLite to Neon Serverless PostgreSQL Migration Guide

This document describes the architecture, environment configuration, schema migration, data transfer, and Render deployment setup for migrating **CODEBUFFET — AI-Powered Student Analytics Platform** from local SQLite to **Neon Serverless PostgreSQL**.

---

## 1. Architecture Overview (Before vs. After)

| Component | Before (SQLite) | After (Neon PostgreSQL) |
|---|---|---|
| Database Engine | Local file (`backend/codebuffet.db`) | Neon Serverless PostgreSQL (`sslmode=require`) |
| Driver & ORM | Python stdlib `sqlite3` | SQLAlchemy 2.x (`QueuePool`) + `psycopg` v3 (`psycopg[binary,pool]`) |
| Schema Management | Ad-hoc `CREATE TABLE IF NOT EXISTS` + `PRAGMA` alters | SQLAlchemy ORM models ([backend/models.py](backend/models.py)) + **Alembic** (`alembic/`) |
| Connection Handling | Per-request file connections | Pooled connections (`pool_pre_ping=True`, `pool_recycle=300`, `pool_size=5`, `max_overflow=10`) |
| Identity / IDs | `INTEGER PRIMARY KEY AUTOINCREMENT`, `cursor.lastrowid` | PostgreSQL `SERIAL` / `INTEGER` sequences + `INSERT ... RETURNING id` |
| Health Verification | Static `/api/health` | Live DB probe in `/api/health` and `/api/health/db` |

### Migrated Relational Tables (10 Tables)
1. `users`
2. `students` (FK `user_id -> users.id`)
3. `interventions`
4. `student_history` (FK `student_roll_no -> students.roll_no`)
5. `placement_jobs`
6. `placement_applications` (FKs `job_id -> placement_jobs.id`, `student_roll_no -> students.roll_no`)
7. `pipeline_stage_history` (FK `application_id -> placement_applications.id`)
8. `mock_interviews`
9. `placement_settings`
10. `audit_logs`

---

## 2. Configure Neon PostgreSQL

1. Create a project and database in the [Neon Console](https://console.neon.tech/).
2. Copy the **Pooled connection string** (`-pooler` hostname) with SSL enabled (`?sslmode=require&channel_binding=require`).
3. Create a local `.env` from `.env.example` (never commit `.env` to version control):

```env
HOST=127.0.0.1
PORT=8000
ENVIRONMENT=development
SECRET_KEY=<64-char-hex-secret>
ACCESS_TOKEN_EXPIRE_MINUTES=1440
DATABASE_URL=postgresql://USER:PASSWORD@EP-HOST-pooler.REGION.aws.neon.tech/neondb?sslmode=require&channel_binding=require
SEED_DEMO_DATA=false
```

> **Security Note:** `.env` is listed in `.gitignore`. Never commit real database passwords or JWT secrets to GitHub.

---

## 3. Install Dependencies & Run Locally

```powershell
# Activate your Python virtual environment
.\backend\.venv\Scripts\Activate.ps1

# Install backend dependencies (includes SQLAlchemy, psycopg[binary,pool], Alembic)
python -m pip install -r requirements.txt

# Apply Alembic schema migrations to Neon
alembic upgrade head

# Start the FastAPI backend
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify connectivity locally:
- `GET http://127.0.0.1:8000/api/health`
- `GET http://127.0.0.1:8000/api/health/db`
- `GET http://127.0.0.1:8000/docs`

---

## 4. Database Migrations with Alembic

- **Apply all pending migrations:**
  ```powershell
  alembic upgrade head
  ```
- **Check current revision:**
  ```powershell
  alembic current
  ```
- **Create a new migration after updating `backend/models.py`:**
  ```powershell
  alembic revision --autogenerate -m "describe_change"
  alembic upgrade head
  ```

`alembic/env.py` loads `DATABASE_URL` dynamically via `backend.database` so no credentials are stored in `alembic.ini`.

---

## 5. Migrate Existing SQLite Data to Neon

The script [backend/migrate_sqlite_to_neon.py](backend/migrate_sqlite_to_neon.py):
- Leaves `backend/codebuffet.db` intact and writes a pre-migration backup (`backend/codebuffet.db.pre_neon_backup`).
- Migrates all 10 tables in parent-first dependency order.
- Preserves primary keys and foreign-key relationships, and resets PostgreSQL `SERIAL` sequences.
- Uses `ON CONFLICT DO NOTHING` so it can be re-run safely without creating duplicates.
- Verifies source vs. destination row counts and foreign-key integrity, and outputs `backend/migration_report.json`.

Run the migration:
```powershell
python -m backend.migrate_sqlite_to_neon
```

---

## 6. Render Deployment

A ready-to-use Blueprint is provided in [render.yaml](render.yaml).

### Render Web Service Configuration
- **Build Command:**
  ```bash
  pip install -r requirements.txt
  ```
- **Start Command:**
  ```bash
  alembic upgrade head && uvicorn backend.main:app --host 0.0.0.0 --port $PORT
  ```
- **Health Check Path:** `/api/health`

### Required Render Environment Variables
| Variable | Value / Source |
|---|---|
| `DATABASE_URL` | Neon pooled connection string (`postgresql://...?sslmode=require`) |
| `SECRET_KEY` | Strong 64-char random hex secret |
| `ENVIRONMENT` | `production` |
| `SEED_DEMO_DATA` | `false` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| `FRONTEND_URL` | Deployed Vercel/Render frontend origin (for CORS) |

---

## 7. Verification Commands

```powershell
# Compile-check all Python sources
python -m compileall backend alembic tests ml_service.py

# Verify dependency integrity
python -m pip check

# Run Neon PostgreSQL migration & API test suite
python -m pytest tests/test_neon_migration.py -v
```
