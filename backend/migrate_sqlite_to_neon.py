"""
CODEBUFFET — Idempotent SQLite to Neon Serverless PostgreSQL Migration Script

Features:
- Preserves original SQLite database untouched and creates a pre-migration backup.
- Migrates all 10 tables in dependency order, preserving primary keys and relationships.
- Resets PostgreSQL SERIAL sequences after explicit-ID inserts.
- Handles NULLs and duplicate records safely via ON CONFLICT DO NOTHING (safe to re-run).
- Never silently skips failures: tracks every failed record explicitly.
- Validates row counts and foreign-key integrity, and writes a migration report.

Usage:
    python -m backend.migrate_sqlite_to_neon
"""

import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))

from backend.database import get_db_connection, init_db  # noqa: E402

# Parent-first table migration order to satisfy all foreign key constraints
MIGRATION_TABLES: List[Dict[str, Any]] = [
    {"name": "users", "conflict_target": "(id)"},
    {"name": "students", "conflict_target": "(id)"},
    {"name": "interventions", "conflict_target": "(id)"},
    {"name": "student_history", "conflict_target": "(id)"},
    {"name": "placement_jobs", "conflict_target": "(id)"},
    {"name": "placement_applications", "conflict_target": "(id)"},
    {"name": "pipeline_stage_history", "conflict_target": "(id)"},
    {"name": "mock_interviews", "conflict_target": "(id)"},
    {"name": "placement_settings", "conflict_target": "(id)"},
    {"name": "audit_logs", "conflict_target": "(id)"},
]


def backup_sqlite_db(sqlite_path: str) -> str:
    """Creates a timestamp-free deterministic backup of the original SQLite database."""
    backup_path = f"{sqlite_path}.pre_neon_backup"
    shutil.copy2(sqlite_path, backup_path)
    return backup_path


def _clean_row_value(val: Any) -> Any:
    if val == "":
        return None
    return val


def migrate_sqlite_to_neon(
    sqlite_path: str | None = None,
    report_path: str | None = None,
) -> Dict[str, Any]:
    sqlite_path = sqlite_path or os.path.join(BASE_DIR, os.getenv("SQLITE_DB_PATH", "backend/codebuffet.db"))
    report_path = report_path or os.path.join(BASE_DIR, "backend", "migration_report.json")

    if not os.path.exists(sqlite_path):
        raise FileNotFoundError(f"Source SQLite database not found at: {sqlite_path}")

    backup_path = backup_sqlite_db(sqlite_path)

    # Ensure PostgreSQL tables exist
    init_db()

    sqlite_conn = sqlite3.connect(sqlite_path)
    sqlite_conn.row_factory = sqlite3.Row
    sqlite_cur = sqlite_conn.cursor()

    pg_conn = get_db_connection()
    pg_cur = pg_conn.cursor()

    report: Dict[str, Any] = {
        "migrated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sqlite_path": os.path.relpath(sqlite_path, BASE_DIR),
        "backup_sqlite_path": os.path.relpath(backup_path, BASE_DIR),
        "target_engine": "Neon Serverless PostgreSQL",
        "tables_migrated": [],
        "source_row_counts": {},
        "destination_row_counts": {},
        "successfully_migrated_records": 0,
        "already_present_or_skipped_duplicates": 0,
        "failed_records_count": 0,
        "failed_records": [],
        "validation_results": {},
        "overall_status": "PENDING",
    }

    try:
        # Discover actual columns in destination PostgreSQL tables
        pg_cur.execute("""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
        """)
        pg_columns_map: Dict[str, Dict[str, str]] = {}
        for col_row in pg_cur.fetchall():
            pg_columns_map.setdefault(col_row["table_name"], {})[col_row["column_name"]] = col_row["data_type"]

        for table_spec in MIGRATION_TABLES:
            table = table_spec["name"]

            # Verify table exists in SQLite
            sqlite_cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
            )
            if not sqlite_cur.fetchone():
                report["source_row_counts"][table] = 0
                pg_cur.execute(f"SELECT COUNT(*) AS cnt FROM {table}")
                report["destination_row_counts"][table] = pg_cur.fetchone()["cnt"]
                continue

            sqlite_cur.execute(f"SELECT * FROM {table} ORDER BY id ASC")
            rows = sqlite_cur.fetchall()
            source_count = len(rows)
            report["source_row_counts"][table] = source_count
            report["tables_migrated"].append(table)

            dest_cols = pg_columns_map.get(table, {})
            if rows and dest_cols:
                sqlite_cols = list(rows[0].keys())
                common_cols = [c for c in sqlite_cols if c in dest_cols]
                col_list = ", ".join(common_cols)
                placeholders = ", ".join(["%s"] * len(common_cols))

                # Use ON CONFLICT DO NOTHING so re-runs are 100% idempotent without duplicates
                insert_sql = (
                    f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) "
                    f"ON CONFLICT DO NOTHING"
                )

                for row in rows:
                    values = []
                    for col in common_cols:
                        raw_val = row[col]
                        if dest_cols[col].startswith("timestamp"):
                            raw_val = _clean_row_value(raw_val)
                        values.append(raw_val)

                    try:
                        pg_cur.execute(insert_sql, tuple(values))
                        if pg_cur.rowcount and pg_cur.rowcount > 0:
                            report["successfully_migrated_records"] += pg_cur.rowcount
                        else:
                            report["already_present_or_skipped_duplicates"] += 1
                    except Exception as row_exc:
                        pg_conn.rollback()
                        report["failed_records_count"] += 1
                        report["failed_records"].append({
                            "table": table,
                            "record_id": row["id"] if "id" in common_cols else None,
                            "error": str(row_exc),
                        })

                pg_conn.commit()

            # Reset PostgreSQL sequence to MAX(id)
            pg_cur.execute(f"SELECT COALESCE(MAX(id), 0) AS max_id, COUNT(*) AS cnt FROM {table}")
            seq_info = pg_cur.fetchone()
            max_id = seq_info["max_id"] or 0
            dest_count = seq_info["cnt"] or 0
            if max_id > 0:
                pg_cur.execute(
                    "SELECT setval(pg_get_serial_sequence(%s, 'id'), %s, true)",
                    (table, max_id),
                )
            else:
                pg_cur.execute(
                    "SELECT setval(pg_get_serial_sequence(%s, 'id'), 1, false)",
                    (table,),
                )
            pg_conn.commit()
            report["destination_row_counts"][table] = dest_count

        # Integrity & relationship validations
        validations: Dict[str, Any] = {}
        count_mismatches = []
        for table in report["tables_migrated"]:
            src = report["source_row_counts"][table]
            dst = report["destination_row_counts"][table]
            if dst < src:
                count_mismatches.append({"table": table, "source": src, "destination": dst})
        validations["row_count_parity"] = {
            "passed": len(count_mismatches) == 0,
            "mismatches": count_mismatches,
        }

        # Check orphan foreign keys in PostgreSQL
        fk_checks = {
            "students_user_id_fk": (
                "SELECT COUNT(*) AS cnt FROM students s "
                "LEFT JOIN users u ON s.user_id = u.id "
                "WHERE s.user_id IS NOT NULL AND u.id IS NULL"
            ),
            "student_history_roll_fk": (
                "SELECT COUNT(*) AS cnt FROM student_history h "
                "LEFT JOIN students s ON h.student_roll_no = s.roll_no "
                "WHERE s.roll_no IS NULL"
            ),
            "placement_applications_job_fk": (
                "SELECT COUNT(*) AS cnt FROM placement_applications a "
                "LEFT JOIN placement_jobs j ON a.job_id = j.id "
                "WHERE j.id IS NULL"
            ),
            "pipeline_history_app_fk": (
                "SELECT COUNT(*) AS cnt FROM pipeline_stage_history p "
                "LEFT JOIN placement_applications a ON p.application_id = a.id "
                "WHERE a.id IS NULL"
            ),
        }
        fk_results: Dict[str, int] = {}
        for check_name, sql in fk_checks.items():
            pg_cur.execute(sql)
            fk_results[check_name] = int(pg_cur.fetchone()["cnt"] or 0)
        validations["foreign_key_integrity"] = {
            "passed": all(v == 0 for v in fk_results.values()),
            "orphan_counts": fk_results,
        }

        report["validation_results"] = validations
        all_passed = (
            report["failed_records_count"] == 0
            and validations["row_count_parity"]["passed"]
            and validations["foreign_key_integrity"]["passed"]
        )
        report["overall_status"] = "SUCCESS" if all_passed else "FAILED"

    finally:
        sqlite_conn.close()
        pg_conn.close()

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    result = migrate_sqlite_to_neon()
    print(json.dumps(result, indent=2))
    if result["overall_status"] != "SUCCESS":
        sys.exit(1)
