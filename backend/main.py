"""
CODEBUFFET — FastAPI Main Application Entrypoint
Student Success Intelligence Platform Backend Service
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from backend.cache import invalidate_all_data_caches
from backend.database import check_db_connection, engine, init_db, seed_initial_data
from backend.routes.auth_routes import router as auth_router
from backend.routes.institution_routes import router as institution_router
from backend.routes.student_routes import router as student_router
from backend.routes.placement_routes import router as placement_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_initial_data()
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="CODEBUFFET — Student Success Intelligence API",
    description=(
        "Backend service providing authentication, student telemetry, "
        "ML risk predictions, institution analytics, and placement pipeline.\n\n"
        "### How to Authenticate in Swagger UI:\n"
        "1. Open **POST /api/auth/login** below and click **Try it out**.\n"
        "2. Provide your credentials (e.g. `admin@codebuffet.edu` / `CodeBuffet@2026!` or `rajesh.kumar@codebuffet.edu` / `Mentor@2026!`).\n"
        "3. Copy the returned `access_token`.\n"
        "4. Click the green **Authorize** button at the top right of this page.\n"
        "5. Enter the token into the **Value** field and click **Authorize**.\n"
        "6. All protected endpoints will automatically include the `Authorization: Bearer <token>` header."
    ),
    version="2.0.0",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

# Allowed Origins for CORS

# Allowed Origins for CORS
ALLOWED_ORIGINS = [
    # Render production frontend
    "https://codebuffet-ai-student-analytics-frontend.onrender.com",
    "https://ai-powered-student-analytics-frontend.onrender.com",

    # Local development
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:3002",
    "http://127.0.0.1:3002",
    "http://localhost:5173",
    "http://127.0.0.1:5173",

    # Production Vercel domains
    "https://ai-powered-student-analytics.vercel.app",
    "https://ai-powered-student-analytics-srikeerthiyaganti-hue.vercel.app",
    "https://ai-powered-student-analytics-three.vercel.app",
    "https://ai-powered-student-analytics-g5yyvnry9-srikeerthiyaganti-hue.vercel.app",
    "https://ai-powered-student-analytics-qcqmmkbec-srikeerthiyaganti-hue.vercel.app",

    # Render Deployments
    "https://ai-powered-student-analytics-frontend.onrender.com",
    "https://ai-powered-student-analytics.onrender.com",
]

# Optional environment override from Render
_env_frontend = os.getenv("FRONTEND_URL", "").strip()
if _env_frontend and _env_frontend not in ALLOWED_ORIGINS:
    ALLOWED_ORIGINS.append(_env_frontend)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r"^(https?://(localhost|127\.0\.0\.1)(:\d+)?|https://ai-powered-student-analytics(-[a-zA-Z0-9_-]+)?\.vercel\.app|https://.*\.onrender\.com)$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)

_READONLY_POST_PATHS = {
    "/api/auth/login",
    "/api/auth/logout",
    "/api/institution/simulate-cohort",
    "/api/institution/mentor/ai-copilot",
    "/api/placement/match",
    "/api/student/simulate",
}


@app.middleware("http")
async def cache_invalidation_middleware(request: Request, call_next):
    response = await call_next(request)
    if (
        request.method in ("POST", "PUT", "PATCH", "DELETE")
        and response.status_code < 400
        and request.url.path not in _READONLY_POST_PATHS
    ):
        include_users = any(
            seg in request.url.path
            for seg in ("/approvals", "/auth/register", "/mentors", "/placement-officers", "/password")
        )
        invalidate_all_data_caches(include_users=include_users)
    return response


app.include_router(auth_router)
app.include_router(institution_router)
app.include_router(student_router)
app.include_router(placement_router)


@app.get("/api/health")
def health_check():
    db_status = "Neon PostgreSQL Operational"
    db_connected = False
    try:
        info = check_db_connection()
        db_connected = bool(info.get("connected"))
    except Exception:
        db_status = "Neon PostgreSQL Unavailable"
    return {
        "status": "healthy" if db_connected else "degraded",
        "platform": "CODEBUFFET Student Success Intelligence Platform",
        "version": "2.0.0",
        "engine": "FastAPI + LightGBM ML Pipeline",
        "database": db_status,
        "database_connected": db_connected,
    }


@app.get("/api/health/db")
def database_health_check():
    """Verifies live Neon PostgreSQL connectivity without exposing credentials."""
    try:
        info = check_db_connection()
        return {"status": "ok", **info}
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connectivity check failed: {type(exc).__name__}",
        )


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("backend.main:app", host=host, port=port)
