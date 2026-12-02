"""
CODEBUFFET — Neon PostgreSQL Migration, Schema, CRUD, Auth, API & ML Verification Suite
Validates live Neon PostgreSQL connectivity, schema integrity, student CRUD lifecycle
(with complete cleanup), authentication, dashboards, placement APIs, and LightGBM/scoring ML.
"""

import os
import sys

import pytest
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from backend.database import check_db_connection, get_db_connection  # noqa: E402
from backend.main import app  # noqa: E402
from ml_service import analyze_student  # noqa: E402

client = TestClient(app)


def _login(identifier: str, password: str, role: str | None = None) -> dict:
    payload = {"identifier": identifier, "password": password}
    if role:
        payload["role"] = role
    res = client.post("/api/auth/login", json=payload)
    assert res.status_code == 200, f"Login failed for {identifier}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_neon_connection_and_health_endpoints():
    info = check_db_connection()
    assert info["connected"] is True
    assert info["ssl_required"] is True
    assert info["tables_count"] >= 10

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    data = res_health.json()
    assert data["status"] == "healthy"
    assert data["database_connected"] is True
    assert "Neon PostgreSQL" in data["database"]

    res_db = client.get("/api/health/db")
    assert res_db.status_code == 200
    assert res_db.json()["status"] == "ok"


def test_neon_schema_tables_exist():
    expected_tables = {
        "users",
        "students",
        "interventions",
        "student_history",
        "placement_jobs",
        "placement_applications",
        "pipeline_stage_history",
        "mock_interviews",
        "placement_settings",
        "audit_logs",
        "alembic_version",
    }
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
    )
    found_tables = {r["table_name"] for r in cur.fetchall()}
    conn.close()

    missing = expected_tables - found_tables
    assert not missing, f"Missing expected PostgreSQL tables: {missing}"


def test_authentication_and_rbac():
    admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@codebuffet.edu")
    admin_pass = os.getenv("DEFAULT_ADMIN_PASSWORD", "CodeBuffet@2026!")
    mentor_email = os.getenv("DEFAULT_MENTOR_EMAIL", "rajesh.kumar@codebuffet.edu")
    mentor_pass = os.getenv("DEFAULT_MENTOR_PASSWORD", "Mentor@2026!")
    tpo_email = os.getenv("DEFAULT_TPO_EMAIL", "vikram.tpo@codebuffet.edu")
    tpo_pass = os.getenv("DEFAULT_TPO_PASSWORD", "TPO@2026!")
    student_email = os.getenv("DEFAULT_STUDENT_EMAIL", "stu-2024-042@codebuffet.edu")
    student_pass = os.getenv("DEFAULT_STUDENT_PASSWORD", "Student@2026!")

    admin_headers = _login(admin_email, admin_pass, "admin")
    _login(mentor_email, mentor_pass)
    _login(tpo_email, tpo_pass)
    student_headers = _login(student_email, student_pass, "student")

    me_res = client.get("/api/auth/me", headers=admin_headers)
    assert me_res.status_code == 200
    assert me_res.json()["role"] == "admin"

    # RBAC check: student cannot access admin institution summary
    forbidden_res = client.get("/api/institution/summary", headers=student_headers)
    assert forbidden_res.status_code == 403

    # Invalid password rejected
    bad_res = client.post(
        "/api/auth/login",
        json={"identifier": admin_email, "password": "WrongPassword123!"},
    )
    assert bad_res.status_code == 401


def test_student_crud_lifecycle_with_cleanup():
    admin_headers = _login(
        os.getenv("DEFAULT_ADMIN_EMAIL", "admin@codebuffet.edu"),
        os.getenv("DEFAULT_ADMIN_PASSWORD", "CodeBuffet@2026!"),
        "admin",
    )
    test_roll = "STU-NEON-TEST-999"

    # Ensure clean start
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM audit_logs WHERE resource_id = %s", (test_roll,))
    cur.execute("DELETE FROM students WHERE roll_no = %s", (test_roll,))
    conn.commit()
    conn.close()

    try:
        # 1. Create (Insert via API)
        create_res = client.post(
            "/api/institution/students",
            headers=admin_headers,
            json={
                "roll_no": test_roll,
                "full_name": "Neon Test Student",
                "department": "Computer Science & Engineering",
                "year": "3rd Year",
                "semester": 6,
                "cgpa": 8.4,
                "backlogs": 0,
                "overall_attendance_pct": 89.0,
                "coding_skills": 8.0,
                "dsa_score": 8.2,
                "aptitude_score": 78.0,
                "communication_skills": 7.5,
                "lms_assignment_completion_pct": 88.0,
                "assigned_mentor": "Prof. Rajesh Kumar",
            },
        )
        assert create_res.status_code == 200, create_res.text

        # 2. Retrieve via API
        get_res = client.get(
            f"/api/institution/students?search={test_roll}&page=1",
            headers=admin_headers,
        )
        assert get_res.status_code == 200
        items = get_res.json()["items"]
        assert any(s["roll_no"] == test_roll for s in items)

        # 3. Update via API (assign mentor)
        upd_res = client.post(
            "/api/institution/students/assign-mentor",
            headers=admin_headers,
            json={"roll_no": test_roll, "mentor_name": "Dr. Sunita Sharma"},
        )
        assert upd_res.status_code == 200, upd_res.text

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT assigned_mentor FROM students WHERE roll_no = %s", (test_roll,))
        row = cur.fetchone()
        assert row is not None and row["assigned_mentor"] == "Dr. Sunita Sharma"
        conn.close()

        # 4. Delete test record & verify deletion
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM students WHERE roll_no = %s", (test_roll,))
        cur.execute("DELETE FROM audit_logs WHERE resource_id = %s", (test_roll,))
        conn.commit()
        cur.execute("SELECT COUNT(*) AS cnt FROM students WHERE roll_no = %s", (test_roll,))
        assert cur.fetchone()["cnt"] == 0
        conn.close()
    finally:
        # Guarantee zero leftover test records
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM students WHERE roll_no = %s", (test_roll,))
        cur.execute("DELETE FROM audit_logs WHERE resource_id = %s", (test_roll,))
        conn.commit()
        conn.close()


def test_dashboards_analytics_and_placement_apis():
    admin_headers = _login(
        os.getenv("DEFAULT_ADMIN_EMAIL", "admin@codebuffet.edu"),
        os.getenv("DEFAULT_ADMIN_PASSWORD", "CodeBuffet@2026!"),
        "admin",
    )

    for path in (
        "/api/institution/summary",
        "/api/institution/departments",
        "/api/institution/trends",
        "/api/institution/students?page=1",
        "/api/institution/students/telemetry",
        "/api/institution/mentors",
        "/api/institution/mentor/summary",
        "/api/institution/model-status",
        "/api/placement/analytics",
        "/api/placement/jobs",
        "/api/placement/pipeline",
        "/api/placement/interviews",
        "/api/placement/benchmarks",
        "/api/placement/reports",
        "/api/placement/settings",
    ):
        res = client.get(path, headers=admin_headers)
        assert res.status_code == 200, f"{path} failed: {res.status_code} {res.text}"


def test_ml_prediction_and_simulation():
    sample = {
        "student_id": "STU-ML-VERIFY",
        "cgpa": 8.4,
        "backlogs": 0,
        "overall_attendance_pct": 88.0,
        "lms_assignment_completion_pct": 85.0,
        "lms_logins_per_week": 8,
        "aptitude_score": 78.0,
        "coding_skills": 8.2,
        "dsa_score": 8.4,
        "system_design": 7.5,
        "communication_skills": 7.8,
        "hackathons": 1,
        "certifications": 2,
    }
    analysis = analyze_student(sample)
    score = analysis["success_score"]["student_success_score"]
    assert 0 <= score <= 100
    assert analysis["risks"]["academic_risk"]["band"] in ("LOW", "MEDIUM", "HIGH")
    assert analysis["risks"]["placement_risk"]["band"] in ("LOW", "MEDIUM", "HIGH")

    student_headers = _login(
        os.getenv("DEFAULT_STUDENT_EMAIL", "stu-2024-042@codebuffet.edu"),
        os.getenv("DEFAULT_STUDENT_PASSWORD", "Student@2026!"),
        "student",
    )
    sim_res = client.post(
        "/api/student/simulate",
        headers=student_headers,
        json={"attendance": 88.0, "coding_skills": 8.2, "lms_velocity": 85.0, "cgpa": 8.4, "backlogs": 0},
    )
    assert sim_res.status_code == 200
    assert 0 <= sim_res.json()["projected_score"] <= 100
