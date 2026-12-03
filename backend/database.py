"""
CODEBUFFET — Neon Serverless PostgreSQL Database & Persistence Module
Manages SQLAlchemy 2.x connection pooling, psycopg3 drivers, schema initialization,
transaction lifecycle, and optional demo seed synchronization.
"""

import os
from contextlib import contextmanager
from typing import Any, Dict, Generator, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from dotenv import load_dotenv
from psycopg.rows import dict_row
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from backend.auth import hash_password
from backend.models import Base

# Load environment variables from repository .env
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _build_sqlalchemy_url(raw_url: Optional[str]) -> str:
    """
    Normalizes a PostgreSQL connection string for SQLAlchemy 2.x + psycopg3
    and ensures SSL (sslmode=require) is enabled for Neon Serverless PostgreSQL.
    Never logs or exposes credentials.
    """
    if not raw_url or not raw_url.strip():
        raise RuntimeError(
            "DATABASE_URL is not configured. Set DATABASE_URL in .env or Render environment variables."
        )

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://") and not url.startswith("postgresql+psycopg://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    parsed = urlparse(url)
    query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if "sslmode" not in query_params:
        query_params["sslmode"] = "require"
    new_query = urlencode(query_params)
    return urlunparse(parsed._replace(query=new_query))


DATABASE_URL = _build_sqlalchemy_url(os.getenv("DATABASE_URL"))

engine: Engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a pooled SQLAlchemy Session with automatic rollback/close."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class PgRow(dict):
    """
    Dictionary row supporting both column-name lookup (row['col'], dict(row))
    and positional tuple indexing (row[0]) for seamless SQLite-to-PostgreSQL compatibility.
    """

    def __init__(self, data: Dict[str, Any]):
        super().__init__(data)
        self._values = tuple(data.values())

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


def _adapt_sql_placeholders(sql: str, has_params: bool) -> str:
    """
    Safely translates legacy '?' positional placeholders outside single-quoted string
    literals into psycopg '%s' placeholders if present.
    """
    if "?" not in sql:
        return sql

    out: List[str] = []
    in_single_quote = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            if in_single_quote and i + 1 < n and sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_single_quote = not in_single_quote
            out.append(ch)
        elif ch == "?" and not in_single_quote:
            out.append("%s")
        elif ch == "%" and has_params and not in_single_quote:
            if i + 1 < n and sql[i + 1] in ("s", "%", "("):
                out.append(ch)
            else:
                out.append("%%")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class PgCursorAdapter:
    """Pooled psycopg3 cursor wrapper returning PgRow instances."""

    def __init__(self, raw_cursor):
        self._cursor = raw_cursor
        self._lastrowid: Optional[int] = None

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    @property
    def lastrowid(self) -> Optional[int]:
        return self._lastrowid

    @property
    def description(self):
        return self._cursor.description

    def execute(self, sql: str, params: Optional[Sequence[Any]] = None):
        has_params = params is not None and len(params) > 0 if isinstance(params, (list, tuple)) else params is not None
        adapted_sql = _adapt_sql_placeholders(sql, has_params)
        if params is None:
            self._cursor.execute(adapted_sql)
        else:
            self._cursor.execute(adapted_sql, tuple(params) if not isinstance(params, tuple) else params)
        return self

    def executemany(self, sql: str, seq_of_params: Iterable[Sequence[Any]]):
        adapted_sql = _adapt_sql_placeholders(sql, True)
        self._cursor.executemany(adapted_sql, seq_of_params)
        return self

    def fetchone(self) -> Optional[PgRow]:
        row = self._cursor.fetchone()
        if row is None:
            return None
        pg_row = PgRow(row)
        if "id" in pg_row and isinstance(pg_row["id"], int):
            self._lastrowid = pg_row["id"]
        return pg_row

    def fetchall(self) -> List[PgRow]:
        rows = self._cursor.fetchall()
        return [PgRow(r) for r in rows]

    def close(self):
        self._cursor.close()


class PgConnectionAdapter:
    """
    Pooled DB-API connection wrapper backed by SQLAlchemy's QueuePool.
    Ensures pooled connections are cleanly rolled back on error and returned to the pool on close().
    """

    def __init__(self):
        self._raw_conn = engine.raw_connection()
        self._closed = False

    def cursor(self) -> PgCursorAdapter:
        raw_cur = self._raw_conn.cursor(row_factory=dict_row)
        return PgCursorAdapter(raw_cur)

    def commit(self):
        if not self._closed:
            self._raw_conn.commit()

    def rollback(self):
        if not self._closed:
            self._raw_conn.rollback()

    def close(self):
        if not self._closed:
            self._closed = True
            try:
                self._raw_conn.close()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        self.close()
        return False


def get_db_connection() -> PgConnectionAdapter:
    """Returns a pooled Neon PostgreSQL connection wrapped with dict/index row access."""
    return PgConnectionAdapter()


@contextmanager
def db_session_scope() -> Generator[Session, None, None]:
    """Context manager for scripts/scheduler jobs using SQLAlchemy ORM Session."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_db_connection() -> Dict[str, Any]:
    """
    Verifies live Neon PostgreSQL connectivity via SQLAlchemy pool without
    exposing connection strings or credentials.
    """
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT current_database() AS db_name, version() AS pg_version, 1 AS ok")
        ).mappings().first()
        table_count = conn.execute(
            text(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            )
        ).scalar_one()
    return {
        "connected": True,
        "engine": "Neon Serverless PostgreSQL (SQLAlchemy + psycopg3)",
        "database": row["db_name"] if row else "neondb",
        "tables_count": int(table_count or 0),
        "ssl_required": True,
    }


def init_db():
    """
    Creates tables and indexes idempotently via SQLAlchemy metadata (`CREATE TABLE IF NOT EXISTS`),
    normalizes legacy user fields, and ensures default placement_settings row exists.
    """
    Base.metadata.create_all(bind=engine)

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE users
            SET status = 'ACTIVE'
            WHERE status IS NULL OR status = ''
        """)
        cursor.execute("""
            UPDATE users
            SET phone_number = '+91 9876543210'
            WHERE phone_number IS NULL OR phone_number = ''
        """)
        cursor.execute("""
            UPDATE users
            SET updated_at = CURRENT_TIMESTAMP
            WHERE updated_at IS NULL
        """)
        cursor.execute("""
            UPDATE users
            SET first_name = split_part(full_name, ' ', 1),
                last_name = NULLIF(
                    ltrim(substring(full_name from length(split_part(full_name, ' ', 1)) + 1)),
                    ''
                )
            WHERE first_name IS NULL OR first_name = ''
        """)

        cursor.execute("SELECT id FROM placement_settings WHERE officer_email = %s", ("tpo@codebuffet.edu",))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO placement_settings (
                    officer_email, officer_name, designation, department, phone,
                    academic_year, placement_season, email_notifications, sms_notifications,
                    auto_shortlist_threshold, allow_multi_offers, max_offers_per_student
                ) VALUES (
                    'tpo@codebuffet.edu', 'Vikram Malhotra', 'Director & Chief Placement Officer',
                    'Corporate Relations & Placement Cell', '+91 98765 43210',
                    '2025-2026', 'Phase-1 (Autumn / Winter 2026)', 1, 1, 75.0, 1, 2
                )
            """)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def seed_benchmark_kaggle_dataset(cursor, conn):
    """
    Safely loads benchmark rows from kaggle.csv into the PostgreSQL students table
    when SEED_DEMO_DATA=true.
    """
    kaggle_csv_path = os.path.join(BASE_DIR, "kaggle.csv")
    if not os.path.exists(kaggle_csv_path):
        print(f"[BENCHMARK SEED NOTICE] {kaggle_csv_path} not found. Skipping bulk benchmark import.")
        return

    try:
        import pandas as pd
        df = pd.read_csv(kaggle_csv_path)
        branch_map = {
            "CSE": "Computer Science & Engineering",
            "IT": "Information Technology",
            "ECE": "Electronics & Communication",
            "EE": "Electrical & Electronics",
            "ME": "Mechanical Engineering",
            "CE": "Civil Engineering",
            "Chemical": "Chemical Engineering",
        }

        from backend.identity_service import get_deterministic_student_name, get_deterministic_avatar_url
        records = []
        for row in df.iloc[42:].itertuples():
            idx = row.Index
            roll_no = f"STU-{idx + 1:05d}"
            raw_b = str(getattr(row, "branch", "CSE")).strip()
            dept = branch_map.get(raw_b, raw_b)
            cgpa = float(row.cgpa) if pd.notnull(row.cgpa) else 7.0
            backlogs = int(row.backlogs) if pd.notnull(row.backlogs) else 0
            coding = float(row.coding_skills) if pd.notnull(row.coding_skills) else 5.0
            dsa = float(row.dsa_score) if pd.notnull(row.dsa_score) else 5.0
            apt = float(row.aptitude_score) if pd.notnull(row.aptitude_score) else 60.0
            comm = float(row.communication_skills) if pd.notnull(row.communication_skills) else 6.0
            att = round(max(55.0, min(97.8, 65.0 + (cgpa - 5.5) * 6.0 - (backlogs * 5.5))), 1)

            score = round(max(10.0, min(99.0, (cgpa * 4.0) + (coding * 2.5) + (dsa * 2.0) + (apt * 0.15) + (att * 0.15) - (backlogs * 3.5))), 1)

            if backlogs >= 2 or (backlogs >= 1 and att < 75.0) or (att < 65.0 and cgpa < 6.5):
                acad_band, acad_prob = "HIGH", 0.75
            elif backlogs == 1 or att < 75.0 or cgpa < 6.5:
                acad_band, acad_prob = "MEDIUM", 0.45
            else:
                acad_band, acad_prob = "LOW", 0.15

            plac_prob = min(0.95, max(0.05, 0.10 + (max(0, 6.0 - coding) * 0.12) + (max(0, 6.5 - cgpa) * 0.10)))
            plac_band = "HIGH" if plac_prob >= 0.6 else ("MEDIUM" if plac_prob >= 0.3 else "LOW")

            mentor = (
                "Prof. Vihaan Singh"
                if ("computer" in dept.lower() or "information" in dept.lower())
                else ("Dr. Sunita Sharma" if "elec" in dept.lower() else "Prof. K. Murthy")
            )
            full_name = get_deterministic_student_name(roll_no)
            avatar_url = get_deterministic_avatar_url(roll_no)

            records.append((
                roll_no, None, full_name, dept, "3rd Year", 6, cgpa, backlogs,
                att, coding, dsa, apt, comm, 80.0, score, acad_prob, acad_band, round(plac_prob, 2), plac_band,
                avatar_url, mentor, "anonymous_cohort", "Kaggle Benchmark Dataset (kaggle.csv - 50,000 Records)", 94.1,
            ))

        cursor.executemany("""
            INSERT INTO students (
                roll_no, user_id, full_name, department, year, semester, cgpa, backlogs,
                overall_attendance_pct, coding_skills, dsa_score, aptitude_score,
                communication_skills, lms_assignment_completion_pct, success_score,
                academic_risk_prob, academic_risk_band, placement_risk_prob, placement_risk_band,
                avatar_url, assigned_mentor, record_type, source_provenance, data_completeness
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (roll_no) DO NOTHING
        """, records)
        conn.commit()
    except Exception as e:
        print(f"[BENCHMARK SEED ERROR] Failed to load kaggle.csv: {e}")


def seed_initial_data():
    """
    Seeds initial login user accounts if missing.
    Demo student/placement/intervention seeding is disabled by default (SEED_DEMO_DATA=false).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) AS cnt FROM users")
        user_count = cursor.fetchone()["cnt"]
        if user_count < 6:
            admin_pass = os.getenv("DEFAULT_ADMIN_PASSWORD", "CodeBuffet@2026!")
            student_pass = os.getenv("DEFAULT_STUDENT_PASSWORD", "Student@2026!")
            mentor_pass = os.getenv("DEFAULT_MENTOR_PASSWORD", "Mentor@2026!")
            tpo_pass = os.getenv("DEFAULT_TPO_PASSWORD", "TPO@2026!")

            users_to_seed = [
                (
                    os.getenv("DEFAULT_ADMIN_EMAIL", "admin@codebuffet.edu"),
                    "EMP-ADMIN-01",
                    hash_password(admin_pass),
                    "Dr. R. Kumar",
                    "admin",
                    "Institution Admin",
                    "Institutional Planning & Academics",
                    "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=100&auto=format&fit=crop&q=80",
                ),
                (
                    os.getenv("DEFAULT_MENTOR_EMAIL", "rajesh.kumar@codebuffet.edu"),
                    "FAC-CSE-104",
                    hash_password(mentor_pass),
                    "Prof. Rajesh Kumar",
                    "mentor",
                    "Senior Faculty Mentor (CSE)",
                    "Computer Science & Engineering",
                    "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&auto=format&fit=crop&q=80",
                ),
                (
                    "sunita.sharma@codebuffet.edu",
                    "FAC-ECE-201",
                    hash_password(mentor_pass),
                    "Dr. Sunita Sharma",
                    "mentor",
                    "Faculty Mentor (ECE & IT)",
                    "Electronics & Communication",
                    "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=100&auto=format&fit=crop&q=80",
                ),
                (
                    "k.murthy@codebuffet.edu",
                    "FAC-ME-305",
                    hash_password(mentor_pass),
                    "Prof. K. Murthy",
                    "mentor",
                    "Faculty Mentor (Mech & Civil)",
                    "Mechanical Engineering",
                    "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=100&auto=format&fit=crop&q=80",
                ),
                (
                    os.getenv("DEFAULT_TPO_EMAIL", "vikram.tpo@codebuffet.edu"),
                    "TPO-OFFICER-02",
                    hash_password(tpo_pass),
                    "Vikram Malhotra",
                    "tpo",
                    "Placement Director",
                    "Career & Corporate Relations",
                    "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=100&auto=format&fit=crop&q=80",
                ),
                (
                    os.getenv("DEFAULT_STUDENT_EMAIL", "stu-2024-042@codebuffet.edu"),
                    "STU-2024-042",
                    hash_password(student_pass),
                    "Aarav Sharma",
                    "student",
                    "Student (B.Tech)",
                    "Computer Science & Engineering",
                    "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?w=100&auto=format&fit=crop&q=80",
                ),
            ]

            for u in users_to_seed:
                seed_email, seed_roll_no = u[0], u[1]
                cursor.execute(
                    "SELECT id FROM users WHERE LOWER(email) = LOWER(%s) OR (roll_no IS NOT NULL AND LOWER(roll_no) = LOWER(%s))",
                    (seed_email, seed_roll_no or ""),
                )
                if cursor.fetchone():
                    continue
                cursor.execute("""
                    INSERT INTO users (email, roll_no, password_hash, full_name, role, role_label, department, avatar_url)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, u)

        if os.getenv("SEED_DEMO_DATA", "false").lower() == "true":
            cursor.execute("SELECT COUNT(*) AS cnt FROM students")
            total_student_count = cursor.fetchone()["cnt"]
            if total_student_count < 50008:
                seed_benchmark_kaggle_dataset(cursor, conn)

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def record_audit_log(
    conn_or_cursor,
    user_email: Optional[str],
    user_role: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None,
):
    """Appends a security and workflow audit event to the audit_logs table."""
    try:
        sql = """
            INSERT INTO audit_logs (user_email, user_role, action, resource_type, resource_id, details, ip_address)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            user_email,
            user_role,
            action,
            resource_type,
            str(resource_id) if resource_id else None,
            details,
            ip_address,
        )
        if isinstance(conn_or_cursor, Session):
            conn_or_cursor.execute(
                text(
                    "INSERT INTO audit_logs (user_email, user_role, action, resource_type, resource_id, details, ip_address) "
                    "VALUES (:user_email, :user_role, :action, :resource_type, :resource_id, :details, :ip_address)"
                ),
                {
                    "user_email": user_email,
                    "user_role": user_role,
                    "action": action,
                    "resource_type": resource_type,
                    "resource_id": str(resource_id) if resource_id else None,
                    "details": details,
                    "ip_address": ip_address,
                },
            )
            conn_or_cursor.commit()
        elif isinstance(conn_or_cursor, PgConnectionAdapter):
            c = conn_or_cursor.cursor()
            c.execute(sql, params)
            conn_or_cursor.commit()
        else:
            conn_or_cursor.execute(sql, params)
    except Exception as e:
        print(f"[AUDIT LOG WARNING] Failed to record audit log: {e}")
