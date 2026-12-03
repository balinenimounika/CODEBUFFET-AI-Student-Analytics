"""
CODEBUFFET — Import 22-Section Student Roster into Neon PostgreSQL

Reads backend/data/sections_22_roster.csv, cleans and deduplicates records,
creates student login accounts (email: <regno>@gmail.com, password: <regno>),
and upserts student profiles (section, roll_no, full_name, cgpa) into Neon.

Usage:
    python -m backend.scripts.import_sections_roster
"""

import csv
import os
import re
import sys
from typing import Dict, List, Tuple

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))

from backend.auth import hash_password  # noqa: E402
from backend.database import get_db_connection, init_db  # noqa: E402
from backend.identity_service import get_deterministic_avatar_url  # noqa: E402


def _clean_reg_no(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9.]", "", (raw or "").strip())
    return cleaned.upper()


def _clean_section(raw: str) -> str:
    digits = re.sub(r"[^0-9]", "", (raw or "").strip())
    return digits or "1"


def _mentor_for_section(sec_str: str) -> str:
    try:
        sec = int(sec_str)
    except ValueError:
        sec = 1
    if sec <= 8:
        return "Prof. Rajesh Kumar"
    if sec <= 15:
        return "Dr. Sunita Sharma"
    return "Prof. K. Murthy"


def _compute_cgpa_metrics(
    cgpa: float,
    dsa_rating: float | None = None,
    coding_skills: float | None = None,
    aptitude_score: float | None = None,
) -> Tuple[int, float, float, str, float, str]:
    backlogs = 2 if cgpa < 7.0 else 0
    dsa_10 = round(dsa_rating * 2.0, 1) if dsa_rating is not None else round(min(9.5, max(4.0, cgpa)), 1)
    code_10 = coding_skills if coding_skills is not None else round(min(9.5, max(4.0, cgpa)), 1)
    apt_100 = aptitude_score if aptitude_score is not None else round(min(95.0, max(40.0, cgpa * 10.0)), 1)

    success_score = round(
        min(99.0, max(15.0, (cgpa * 10.0) * 0.45 + (dsa_10 * 10.0) * 0.25 + (code_10 * 10.0) * 0.15 + apt_100 * 0.15 - backlogs * 3.5)),
        1,
    )

    if cgpa < 6.0 or backlogs >= 2 and cgpa < 6.5:
        acad_band, acad_prob = "HIGH", 0.72
    elif cgpa < 7.0 or backlogs > 0:
        acad_band, acad_prob = "MEDIUM", 0.46
    else:
        acad_band, acad_prob = "LOW", 0.14

    if cgpa < 6.0 or backlogs > 0 or (dsa_rating is not None and dsa_rating < 2.0):
        plac_band, plac_prob = ("HIGH", 0.74) if cgpa < 6.5 else ("MEDIUM", 0.48)
    elif (dsa_rating is not None and dsa_rating < 3.0) or cgpa < 7.3:
        plac_band, plac_prob = "MEDIUM", 0.34
    else:
        plac_band, plac_prob = "LOW", 0.12

    return backlogs, success_score, acad_prob, acad_band, plac_prob, plac_band


def _parse_rating(raw: str) -> float | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        v = float(s)
        if 1.0 <= v <= 5.0:
            return round(v, 1)
    except ValueError:
        pass
    return None


def _clean_other_langs(raw: str) -> str | None:
    s = (raw or "").strip()
    if not s:
        return None
    low = s.lower().strip(" .-_")
    noise = {
        "no", "noo", "na", "n/a", "ntg", "nothing", "none", "nill", "nil",
        "option 1", "optional", "optinal", "good", "still have to learn",
        "there is no other", "nothing more", "n9", "intermediate", "basic",
    }
    if low in noise or re.fullmatch(r"[0-9.\-_,]+", low):
        return None
    return s.rstrip(",")


def _load_full_skills_map(raw_path: str) -> Tuple[Dict[str, Dict[str, object]], List[Dict[str, object]]]:
    skills_by_roll: Dict[str, Dict[str, object]] = {}
    extra_records: List[Dict[str, object]] = []
    if not os.path.exists(raw_path):
        return skills_by_roll, extra_records

    is_sec1 = False
    with open(raw_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for idx, row in enumerate(reader):
            if not row:
                continue
            first = (row[0] or "").strip()
            if first == "# SECTION_1_HEADER":
                is_sec1 = True
                continue
            if first == "# SECTION_2_HEADER":
                is_sec1 = False
                continue
            if idx == 0 or first.lower().startswith("old section"):
                continue
            if len(row) < 4:
                continue

            sec = _clean_section(row[0])
            reg_no = _clean_reg_no(row[1])
            name = (row[2] or "").strip()
            cgpa_raw = (row[3] or "").strip()
            # Handle dirty CSV CGPA values ("7=23", "6.75 or 6.78", "06:00:00")
            if cgpa_raw == "7=23":
                cgpa_raw = "7.23"
            elif "or" in cgpa_raw.lower():
                cgpa_raw = cgpa_raw.lower().split("or")[-1].strip()
            elif ":" in cgpa_raw:
                cgpa_raw = cgpa_raw.split(":")[0].lstrip("0") or "6.0"

            try:
                cgpa = round(float(cgpa_raw), 3)
            except ValueError:
                continue
            if not reg_no or not name or cgpa < 0 or cgpa > 10.0:
                continue

            c_val = _parse_rating(row[4] if len(row) > 4 else "")
            py_val = _parse_rating(row[5] if len(row) > 5 else "")
            java_val = _parse_rating(row[6] if len(row) > 6 else "")
            dsa_val = _parse_rating(row[7] if len(row) > 7 else "")
            other_raw = row[8] if len(row) > 8 else ""
            minors_val = None
            future_raw = ""
            if is_sec1:
                minors_val = (row[9] or "").strip() or None if len(row) > 9 else None
                future_raw = (row[10] or "").strip() if len(row) > 10 else ""
            else:
                future_raw = (row[9] or "").strip() if len(row) > 9 else ""

            other_clean = _clean_other_langs(other_raw)
            future_clean = future_raw if future_raw and future_raw not in {"-", "_"} else None

            skills_by_roll[reg_no] = {
                "section": sec,
                "roll_no": reg_no,
                "full_name": name,
                "cgpa": cgpa,
                "c_score": c_val,
                "python_score": py_val,
                "java_score": java_val,
                "dsa_rating": dsa_val,
                "other_languages": other_clean,
                "minors": minors_val,
                "future_scope": future_clean,
            }
            extra_records.append(skills_by_roll[reg_no])

    return skills_by_roll, extra_records


def load_roster_csv(csv_path: str) -> List[Dict[str, object]]:
    deduped: Dict[str, Dict[str, object]] = {}
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for idx, row in enumerate(reader):
            if idx == 0 or len(row) < 4:
                continue
            section = _clean_section(row[0])
            reg_no = _clean_reg_no(row[1])
            name = (row[2] or "").strip()
            cgpa_raw = (row[3] or "").strip()
            if not reg_no or not name or not cgpa_raw:
                continue
            try:
                cgpa = round(float(cgpa_raw), 3)
            except ValueError:
                continue
            if cgpa < 0 or cgpa > 10.0:
                continue

            if reg_no in deduped and deduped[reg_no]["full_name"].lower() != name.lower():
                continue

            deduped[reg_no] = {
                "section": section,
                "roll_no": reg_no,
                "full_name": name,
                "cgpa": cgpa,
            }

    raw_skills_path = os.path.join(os.path.dirname(csv_path), "raw_sections_22_full.csv")
    skills_map, extra_records = _load_full_skills_map(raw_skills_path)
    for rec in extra_records:
        rno = str(rec["roll_no"])
        if rno not in deduped:
            deduped[rno] = {
                "section": rec["section"],
                "roll_no": rno,
                "full_name": rec["full_name"],
                "cgpa": rec["cgpa"],
            }

    for rno, base in deduped.items():
        sk = skills_map.get(rno, {})
        base["c_score"] = sk.get("c_score")
        base["python_score"] = sk.get("python_score")
        base["java_score"] = sk.get("java_score")
        base["dsa_rating"] = sk.get("dsa_rating")
        base["other_languages"] = sk.get("other_languages")
        base["minors"] = sk.get("minors")
        base["future_scope"] = sk.get("future_scope")

    return list(deduped.values())


def seed_cse_placement_ecosystem(conn) -> None:
    """Seeds CSE corporate drives across all statuses, 11-stage applications, and mock interviews."""
    cur = conn.cursor()

    drives = [
        ("Microsoft India", "Software Development Engineer", "Cloud & distributed backend systems on Azure.", 8.5, 0, 7.5, 75.0, "DSA, Python, Java", "Azure, Distributed Systems", "Computer Science & Engineering", "Dec 20, 2026", 42.0, "ACTIVE", "Hyderabad, Bengaluru", 12),
        ("Google India", "SWE University Graduate", "Core search & AI infrastructure roles.", 8.8, 0, 8.0, 80.0, "DSA, C++, Python", "Kubernetes, ML Systems", "Computer Science & Engineering", "Jan 10, 2027", 45.0, "UPCOMING", "Bengaluru, Hyderabad", 8),
        ("Amazon India", "SDE-1 Campus Hire", "Scalable microservices and high-throughput retail engines.", 8.0, 0, 7.0, 70.0, "DSA, Java, Python", "AWS, System Design", "Computer Science & Engineering", "Dec 12, 2026", 28.0, "IN_PROGRESS", "Hyderabad, Chennai", 18),
        ("Adobe Systems", "Member of Technical Staff", "Creative Cloud core performance and frontend architecture.", 8.2, 0, 7.5, 75.0, "C, DSA, Java", "WebGL, React", "Computer Science & Engineering", "Nov 15, 2026", 32.0, "COMPLETED", "Noida, Bengaluru", 6),
        ("Oracle India", "Server Technology Engineer", "Database internals, SQL optimizers, and OCI services.", 7.8, 0, 7.0, 70.0, "Java, C, SQL, DSA", "OCI, Distributed DB", "Computer Science & Engineering", "Dec 22, 2026", 22.0, "ACTIVE", "Hyderabad, Bengaluru", 15),
        ("Texas Instruments", "Embedded & Systems Engineer", "Firmware, real-time OS, and low-level C engineering.", 8.0, 0, 6.5, 72.0, "C, Data Structures", "RTOS, Microcontrollers", "Computer Science & Engineering", "Jan 05, 2027", 20.0, "UPCOMING", "Bengaluru", 10),
        ("Cisco Systems", "Software Consulting Engineer", "Networking automation and enterprise security suites.", 7.5, 0, 6.5, 68.0, "Python, C, DSA", "Networking, Linux", "Computer Science & Engineering", "Dec 18, 2026", 18.5, "IN_PROGRESS", "Bengaluru", 14),
        ("KPMG Digital", "Technology Risk & Cloud Analyst", "Enterprise cloud analytics, Python automation & GenAI.", 7.2, 0, 6.0, 65.0, "Python, SQL, Aptitude", "Data Analytics, Cloud", "Computer Science & Engineering", "Jan 18, 2027", 12.0, "UPCOMING", "Gurugram, Bengaluru", 22),
        ("Deloitte USI", "Advisory & Engineering Analyst", "Full-stack enterprise modernization and data pipelines.", 7.0, 0, 6.0, 65.0, "Java, Python, SQL", "React, Spring Boot", "Computer Science & Engineering", "Dec 28, 2026", 11.5, "ACTIVE", "Hyderabad, Mumbai", 28),
        ("Infosys Specialist", "Specialist Programmer (L2)", "Algorithmic engineering & full-stack digital platforms.", 7.0, 0, 6.0, 62.0, "Java, Python, DSA", "MERN, SQL", "Computer Science & Engineering", "Dec 30, 2026", 9.5, "ACTIVE", "Bengaluru, Mysuru", 35),
        ("IBM India", "Associate Systems Engineer", "Enterprise middleware, cloud migration & QA automation.", 7.0, 0, 5.5, 60.0, "Java, C, Aptitude", "Linux, SQL", "Computer Science & Engineering", "Nov 10, 2026", 8.5, "COMPLETED", "Hyderabad, Pune", 24),
        ("TCS Digital", "Digital Systems Engineer", "Full-stack web and AI-assisted enterprise delivery.", 7.0, 0, 5.0, 60.0, "Python, Java, SQL", "React, Node.js", "Computer Science & Engineering", "Dec 24, 2026", 7.2, "ACTIVE", "Chennai, Hyderabad", 45),
        ("Accenture India", "Advanced App Engineering Analyst", "Enterprise web apps, SQL & cloud integration.", 6.0, 2, 4.0, 55.0, "C, Python, Aptitude", "HTML, CSS, SQL", "Computer Science & Engineering", "Dec 19, 2026", 6.5, "IN_PROGRESS", "Hyderabad, Bengaluru", 55),
        ("Legacy Systems Drive", "Trainee Support Engineer (Archived)", "Drive withdrawn and deferred for next cycle.", 6.0, 2, 4.0, 50.0, "C, Basic SQL", "Support Scripting", "Computer Science & Engineering", "Nov 05, 2026", 4.5, "CANCELLED", "Vijayawada", 15),
    ]

    # Reset jobs/apps/history cleanly so CSE drives & pipeline stay consistent with imported roster
    cur.execute("SELECT COUNT(*) AS cnt FROM placement_jobs")
    existing_jobs = cur.fetchone()["cnt"]
    cur.execute("SELECT COUNT(*) AS cnt FROM placement_jobs WHERE department_eligibility = 'Computer Science & Engineering'")
    cse_jobs = cur.fetchone()["cnt"]

    if existing_jobs == 0 or cse_jobs < 10:
        cur.execute("DELETE FROM pipeline_stage_history")
        cur.execute("DELETE FROM placement_applications")
        cur.execute("DELETE FROM placement_jobs")
        for d in drives:
            cur.execute(
                """
                INSERT INTO placement_jobs (
                    company_name, job_title, description, min_cgpa, max_backlogs,
                    min_dsa_score, min_aptitude_score, dsa_mandatory, aptitude_mandatory,
                    mandatory_skills, preferred_skills, required_skills, department_eligibility,
                    deadline, package_lpa, recruitment_stage, drive_status, location,
                    job_type, open_date, close_date, interview_schedule, total_vacancies
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, 1, 1,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    'Full Time', 'Oct 15, 2026', %s, 'Dec 2026', %s
                ) RETURNING id
                """,
                (d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[7], d[9], d[10], d[11], d[12], d[12], d[13], d[10], d[14]),
            )
        conn.commit()
        print(f"Seeded {len(drives)} CSE corporate recruitment drives across all statuses.", flush=True)

    cur.execute("SELECT id, company_name, package_lpa, min_cgpa, max_backlogs, drive_status FROM placement_jobs ORDER BY package_lpa DESC")
    job_rows = [dict(r) for r in cur.fetchall()]

    cur.execute("SELECT COUNT(*) AS cnt FROM placement_applications")
    if cur.fetchone()["cnt"] == 0 and job_rows:
        cur.execute("""
        SELECT roll_no, full_name, department, section, cgpa, COALESCE(backlogs, 0) AS backlogs,
               COALESCE(dsa_score, 6.0) AS dsa_score, COALESCE(aptitude_score, 70.0) AS aptitude_score
        FROM students
        ORDER BY cgpa DESC, dsa_score DESC
        LIMIT 260
        """)
        top_students = [dict(r) for r in cur.fetchall()]

        stage_cycle = [
            "REGISTERED",
            "APPLIED",
            "RESUME_SHORTLISTED",
            "APTITUDE_TEST",
            "TECHNICAL_ASSESSMENT",
            "TECHNICAL_INTERVIEW",
            "HR_INTERVIEW",
            "SELECTED",
            "OFFERED",
            "JOINED",
            "REJECTED",
        ]
        app_tuples = []
        for idx, st in enumerate(top_students):
            cgpa = float(st["cgpa"] or 0.0)
            bkl = int(st["backlogs"] or 0)
            eligible_jobs = [j for j in job_rows if j["drive_status"] != "CANCELLED" and cgpa >= float(j["min_cgpa"] or 0) and bkl <= int(j["max_backlogs"] or 0)]
            if not eligible_jobs:
                job = job_rows[-2]  # Accenture / Tier-4 fallback
                stage = "REJECTED" if bkl > 0 and idx % 2 == 0 else "REGISTERED"
                elig_status = "NEEDS_REVIEW"
            else:
                job = eligible_jobs[idx % len(eligible_jobs)]
                if job["drive_status"] == "COMPLETED":
                    stage = ("JOINED", "OFFERED", "SELECTED", "REJECTED")[idx % 4]
                elif job["drive_status"] == "IN_PROGRESS":
                    stage = ("TECHNICAL_INTERVIEW", "HR_INTERVIEW", "TECHNICAL_ASSESSMENT", "APTITUDE_TEST")[idx % 4]
                elif job["drive_status"] == "UPCOMING":
                    stage = ("REGISTERED", "APPLIED", "RESUME_SHORTLISTED")[idx % 3]
                else:
                    stage = stage_cycle[idx % len(stage_cycle)]
                elig_status = "ELIGIBLE"

            match_sc = round(min(99.0, max(45.0, cgpa * 7.5 + float(st["dsa_score"]) * 2.5)), 1)
            app_tuples.append((
                job["id"],
                st["roll_no"],
                st["full_name"],
                st["department"],
                stage,
                match_sc,
                elig_status,
                f"Section {st['section']} CSE candidate pipeline entry ({stage})",
                "Vikram Malhotra (TPO)",
            ))

        # Insert applications in batches and create stage history entries
        cur.executemany(
            """
            INSERT INTO placement_applications (
                job_id, student_roll_no, student_name, department, stage,
                match_score, eligibility_status, notes, updated_by
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            app_tuples,
        )
        conn.commit()

        cur.execute("SELECT id, stage FROM placement_applications ORDER BY id ASC")
        hist_tuples = [
            (r["id"], "REGISTERED", r["stage"], f"Initial CSE cohort pipeline placement ({r['stage']})", "System Sync")
            for r in cur.fetchall()
        ]
        cur.executemany(
            """
            INSERT INTO pipeline_stage_history (application_id, from_stage, to_stage, notes, changed_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            hist_tuples,
        )
        conn.commit()
        print(f"Seeded {len(app_tuples)} CSE pipeline applications across all 11 stages.", flush=True)

    # Seed realistic mock interviews using real CSE students
    cur.execute("SELECT COUNT(*) AS cnt FROM mock_interviews WHERE student_roll_no NOT LIKE 'STU-%'")
    if cur.fetchone()["cnt"] == 0:
        cur.execute("DELETE FROM mock_interviews")
        cur.execute("SELECT roll_no, full_name, department, cgpa FROM students ORDER BY cgpa DESC LIMIT 6")
        interview_students = [dict(r) for r in cur.fetchall()]
        sample_meta = [
            ("Dr. Sarah Jenkins", "Technical", "2026-12-10", "10:30 AM", "Completed", "Present", 88.5, "Strong DSA & C/Python logic", "Improve system design depth"),
            ("Prof. Rajesh Kumar", "Technical", "2026-12-11", "02:00 PM", "Completed", "Present", 84.0, "Clean Java OOP & SQL queries", "Practice concurrency edge cases"),
            ("Vikram Malhotra", "HR", "2026-12-12", "11:15 AM", "Scheduled", "Pending", None, None, None),
            ("Dr. Sunita Sharma", "Coding", "2026-12-13", "03:30 PM", "Scheduled", "Pending", None, None, None),
            ("Ananya Iyer", "Aptitude", "2026-12-14", "10:00 AM", "Completed", "Present", 81.5, "Fast quantitative problem solving", "Double-check probability cases"),
            ("Prof. K. Murthy", "Technical", "2026-12-15", "04:00 PM", "In Progress", "Present", None, None, None),
        ]
        iv_rows = []
        for idx, st in enumerate(interview_students):
            m = sample_meta[idx % len(sample_meta)]
            iv_rows.append((
                st["roll_no"], st["full_name"], st["department"], m[0], "tpo@codebuffet.edu",
                m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8],
                "Mock rubric aligned with CSE placement tier evaluation."
            ))
        if iv_rows:
            cur.executemany(
                """
                INSERT INTO mock_interviews (
                    student_roll_no, student_name, department, interviewer_name, interviewer_email,
                    interview_type, scheduled_date, scheduled_time, status, attendance_status,
                    score, strengths, weaknesses, feedback
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                iv_rows,
            )
            conn.commit()
            print(f"Seeded {len(iv_rows)} CSE mock interview sessions.", flush=True)


def import_sections_roster(csv_path: str | None = None) -> Dict[str, int]:
    csv_path = csv_path or os.path.join(BASE_DIR, "backend", "data", "sections_22_roster.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Roster CSV not found: {csv_path}")

    init_db()
    records = load_roster_csv(csv_path)
    print(f"Loaded {len(records)} unique student records across 22 sections.")

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        # 1. Fetch existing user roll_nos and emails to avoid unnecessary PBKDF2 hashing
        cur.execute("SELECT id, LOWER(email) AS email_l, UPPER(COALESCE(roll_no, '')) AS roll_u FROM users")
        existing_users_by_roll: Dict[str, int] = {}
        existing_emails = set()
        for u in cur.fetchall():
            if u["roll_u"]:
                existing_users_by_roll[u["roll_u"]] = u["id"]
            if u["email_l"]:
                existing_emails.add(u["email_l"])
    finally:
        conn.close()

    # Compute PBKDF2 hashes in parallel (releases GIL) with no open DB connection idle timeout
    from concurrent.futures import ThreadPoolExecutor

    to_hash = []
    for rec in records:
        roll = str(rec["roll_no"])
        email = f"{roll.lower()}@gmail.com"
        if roll not in existing_users_by_roll and email not in existing_emails:
            to_hash.append((rec, roll, email))

    def _build_user_tuple(item):
        rec, roll, email = item
        full_name = str(rec["full_name"])
        parts = full_name.split(None, 1)
        first_name = parts[0] if parts else full_name
        last_name = parts[1] if len(parts) > 1 else None
        avatar = get_deterministic_avatar_url(roll)
        pw_hash = hash_password(roll)
        return (
            email,
            roll,
            pw_hash,
            full_name,
            first_name,
            last_name,
            "student",
            f"Student (Section {rec['section']})",
            "Computer Science & Engineering",
            avatar,
            "ACTIVE",
        )

    new_users = []
    if to_hash:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for idx, tup in enumerate(pool.map(_build_user_tuple, to_hash), 1):
                new_users.append(tup)
                if idx % 250 == 0 or idx == len(to_hash):
                    print(f"Prepared auth hashes for {idx}/{len(to_hash)} new records...", flush=True)

    # Re-open a fresh Neon connection after hashing completes
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        if new_users:
            batch_size = 200
            for start in range(0, len(new_users), batch_size):
                chunk = new_users[start:start + batch_size]
                placeholders = ", ".join(["(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"] * len(chunk))
                flat_params = [val for row in chunk for val in row]
                cur.execute(
                    f"""
                    INSERT INTO users (
                        email, roll_no, password_hash, full_name, first_name, last_name,
                        role, role_label, department, avatar_url, status
                    ) VALUES {placeholders}
                    ON CONFLICT (email) DO NOTHING
                    """,
                    flat_params,
                )
                conn.commit()
            print(f"Inserted {len(new_users)} user accounts into Neon.", flush=True)

        # Reload roll -> user_id mapping
        cur.execute("SELECT id, UPPER(COALESCE(roll_no, '')) AS roll_u FROM users WHERE roll_no IS NOT NULL")
        roll_to_uid = {r["roll_u"]: r["id"] for r in cur.fetchall() if r["roll_u"]}

        # 2. Upsert student records with C, Python, Java, DSA, Aptitude & Backlog rules
        student_rows = []
        for rec in records:
            roll = str(rec["roll_no"])
            sec = str(rec["section"])
            cgpa = float(rec["cgpa"])
            c_val = rec.get("c_score")
            py_val = rec.get("python_score")
            java_val = rec.get("java_score")
            dsa_rat = rec.get("dsa_rating")

            langs = [x for x in (c_val, py_val, java_val) if x is not None]
            if langs:
                coding_skills = round((sum(langs) / len(langs)) * 2.0, 1)
            else:
                coding_skills = None

            if dsa_rat is not None:
                dsa_10 = round(float(dsa_rat) * 2.0, 1)
                apt_score = round(min(98.0, max(35.0, (float(dsa_rat) / 5.0) * 60.0 + (cgpa / 10.0) * 25.0 + 12.0)), 1)
            else:
                dsa_10 = None
                apt_score = round(min(92.0, max(40.0, (cgpa / 10.0) * 80.0)), 1) if langs else None

            backlogs, score, acad_p, acad_b, plac_p, plac_b = _compute_cgpa_metrics(
                cgpa,
                dsa_rating=dsa_rat,
                coding_skills=coding_skills,
                aptitude_score=apt_score,
            )
            mentor = _mentor_for_section(sec)
            avatar = get_deterministic_avatar_url(roll)
            uid = roll_to_uid.get(roll)
            completeness = 85.0 if dsa_rat is not None or langs else 40.0

            student_rows.append((
                roll,
                uid,
                str(rec["full_name"]),
                sec,
                "Computer Science & Engineering",
                "3rd Year",
                5,
                cgpa,
                backlogs,
                None,
                coding_skills,
                dsa_10,
                c_val,
                py_val,
                java_val,
                dsa_rat,
                rec.get("other_languages"),
                rec.get("future_scope"),
                rec.get("minors"),
                apt_score,
                None,
                None,
                score,
                acad_p,
                acad_b,
                plac_p,
                plac_b,
                avatar,
                mentor,
                "verified_profile",
                "Official 22-Section CSE Cohort Roster",
                completeness,
                f"Section {sec} CSE student; CGPA + programming skill ratings imported.",
            ))

        batch_size = 200
        row_ph = "(" + ", ".join(["%s"] * 33) + ")"
        for start in range(0, len(student_rows), batch_size):
            chunk = student_rows[start:start + batch_size]
            placeholders = ", ".join([row_ph] * len(chunk))
            flat_params = [val for row in chunk for val in row]
            cur.execute(
                f"""
                INSERT INTO students (
                    roll_no, user_id, full_name, section, department, year, semester, cgpa,
                    backlogs, overall_attendance_pct, coding_skills, dsa_score,
                    c_score, python_score, java_score, dsa_rating,
                    other_languages, future_scope, minors,
                    aptitude_score, communication_skills, lms_assignment_completion_pct, success_score,
                    academic_risk_prob, academic_risk_band, placement_risk_prob, placement_risk_band,
                    avatar_url, assigned_mentor, record_type, source_provenance, data_completeness, notes
                ) VALUES {placeholders}
                ON CONFLICT (roll_no) DO UPDATE SET
                    user_id = COALESCE(EXCLUDED.user_id, students.user_id),
                    full_name = EXCLUDED.full_name,
                    section = EXCLUDED.section,
                    department = EXCLUDED.department,
                    year = EXCLUDED.year,
                    semester = EXCLUDED.semester,
                    cgpa = EXCLUDED.cgpa,
                    backlogs = EXCLUDED.backlogs,
                    coding_skills = EXCLUDED.coding_skills,
                    dsa_score = EXCLUDED.dsa_score,
                    c_score = EXCLUDED.c_score,
                    python_score = EXCLUDED.python_score,
                    java_score = EXCLUDED.java_score,
                    dsa_rating = EXCLUDED.dsa_rating,
                    other_languages = COALESCE(EXCLUDED.other_languages, students.other_languages),
                    future_scope = COALESCE(EXCLUDED.future_scope, students.future_scope),
                    minors = COALESCE(EXCLUDED.minors, students.minors),
                    aptitude_score = EXCLUDED.aptitude_score,
                    success_score = EXCLUDED.success_score,
                    academic_risk_prob = EXCLUDED.academic_risk_prob,
                    academic_risk_band = EXCLUDED.academic_risk_band,
                    placement_risk_prob = EXCLUDED.placement_risk_prob,
                    placement_risk_band = EXCLUDED.placement_risk_band,
                    assigned_mentor = EXCLUDED.assigned_mentor,
                    source_provenance = EXCLUDED.source_provenance,
                    data_completeness = EXCLUDED.data_completeness,
                    notes = EXCLUDED.notes
                """,
                flat_params,
            )
            conn.commit()
        print(f"Upserted {len(student_rows)} student records into Neon.", flush=True)

        # Clean up any leftover synthetic STU-* demo rows so cohort reflects CSE roster
        cur.execute("DELETE FROM students WHERE roll_no LIKE 'STU-%'")
        conn.commit()

        # 3. Seed Recruitment Drives, 11-Stage Candidate Pipeline, and Mock Interviews for CSE cohort
        seed_cse_placement_ecosystem(conn)

        cur.execute("SELECT COUNT(*) AS cnt FROM students")
        total_students = cur.fetchone()["cnt"]
        cur.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'student'")
        total_student_users = cur.fetchone()["cnt"]

        return {
            "csv_unique_records": len(records),
            "new_user_accounts_created": len(new_users),
            "total_students_in_neon": total_students,
            "total_student_users_in_neon": total_student_users,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    summary = import_sections_roster()
    print("Import completed:", summary)
