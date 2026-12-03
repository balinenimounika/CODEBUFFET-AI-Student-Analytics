"""
CODEBUFFET — SQLAlchemy 2.x ORM Models for Neon Serverless PostgreSQL
Defines all 10 relational tables, constraints, foreign keys, and indexes.
"""

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Declarative base for all CODEBUFFET PostgreSQL models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    roll_no: Mapped[str | None] = mapped_column(Text, unique=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    first_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    role_label: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(Text, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(Text, server_default="ACTIVE", nullable=True)
    created_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )
    updated_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        Index("idx_students_record_type", "record_type"),
        Index("idx_students_dept", "department"),
        Index("idx_students_acad_risk", "academic_risk_band"),
        Index("idx_students_place_risk", "placement_risk_band"),
        Index("idx_students_mentor", "assigned_mentor"),
        Index("idx_students_score", "success_score"),
        Index("idx_students_cgpa", "cgpa"),
        Index("idx_students_dsa", "dsa_score"),
        Index("idx_students_aptitude", "aptitude_score"),
        Index("idx_students_roll_no", "roll_no"),
        Index("idx_students_name", "full_name"),
        Index("idx_students_backlogs", "backlogs"),
        Index("idx_students_section", "section"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    roll_no: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    section: Mapped[str | None] = mapped_column(Text, nullable=True)
    department: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[str] = mapped_column(Text, nullable=False)
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    cgpa: Mapped[float] = mapped_column(Float, nullable=False)
    backlogs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_attendance_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    coding_skills: Mapped[float | None] = mapped_column(Float, nullable=True)
    dsa_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    c_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    python_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    java_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    dsa_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    other_languages: Mapped[str | None] = mapped_column(Text, nullable=True)
    future_scope: Mapped[str | None] = mapped_column(Text, nullable=True)
    minors: Mapped[str | None] = mapped_column(Text, nullable=True)
    aptitude_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    communication_skills: Mapped[float | None] = mapped_column(Float, nullable=True)
    lms_assignment_completion_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    success_score: Mapped[float] = mapped_column(Float, nullable=False)
    academic_risk_prob: Mapped[float] = mapped_column(Float, nullable=False)
    academic_risk_band: Mapped[str] = mapped_column(Text, nullable=False)
    placement_risk_prob: Mapped[float] = mapped_column(Float, nullable=False)
    placement_risk_band: Mapped[str] = mapped_column(Text, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_mentor: Mapped[str | None] = mapped_column(Text, nullable=True)
    record_type: Mapped[str | None] = mapped_column(
        Text, server_default="verified_profile", nullable=True
    )
    source_provenance: Mapped[str | None] = mapped_column(
        Text, server_default="Official University Registrar", nullable=True
    )
    placement_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_completeness: Mapped[float | None] = mapped_column(
        Float, server_default="100.0", nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Intervention(Base):
    __tablename__ = "interventions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_roll_no: Mapped[str] = mapped_column(Text, nullable=False)
    student_name: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_mentor: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, server_default="OPEN", nullable=False)
    approval_status: Mapped[str | None] = mapped_column(
        Text, server_default="APPROVED", nullable=True
    )
    due_date: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str | None] = mapped_column(Text, server_default="MEDIUM", nullable=True)
    owner_role: Mapped[str | None] = mapped_column(Text, server_default="mentor", nullable=True)
    completion_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[object | None] = mapped_column(DateTime(timezone=False), nullable=True)
    created_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class StudentHistory(Base):
    __tablename__ = "student_history"
    __table_args__ = (
        Index("idx_history_roll", "student_roll_no"),
        Index("idx_history_metric", "metric_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_roll_no: Mapped[str] = mapped_column(
        Text, ForeignKey("students.roll_no", ondelete="CASCADE"), nullable=False
    )
    metric_type: Mapped[str] = mapped_column(Text, nullable=False)
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)
    period_label: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class PlacementJob(Base):
    __tablename__ = "placement_jobs"
    __table_args__ = (Index("idx_placement_jobs_company", "company_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_name: Mapped[str] = mapped_column(Text, nullable=False)
    job_title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    min_cgpa: Mapped[float | None] = mapped_column(Float, server_default="7.0", nullable=True)
    max_backlogs: Mapped[int | None] = mapped_column(Integer, server_default="0", nullable=True)
    min_dsa_score: Mapped[float | None] = mapped_column(Float, server_default="6.0", nullable=True)
    min_aptitude_score: Mapped[float | None] = mapped_column(
        Float, server_default="60.0", nullable=True
    )
    dsa_mandatory: Mapped[int | None] = mapped_column(Integer, server_default="1", nullable=True)
    aptitude_mandatory: Mapped[int | None] = mapped_column(
        Integer, server_default="0", nullable=True
    )
    mandatory_skills: Mapped[str | None] = mapped_column(Text, server_default="DSA", nullable=True)
    preferred_skills: Mapped[str | None] = mapped_column(
        Text, server_default="System Design", nullable=True
    )
    required_skills: Mapped[str | None] = mapped_column(Text, nullable=True)
    department_eligibility: Mapped[str | None] = mapped_column(
        Text, server_default="ALL", nullable=True
    )
    deadline: Mapped[str | None] = mapped_column(Text, nullable=True)
    package_lpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    recruitment_stage: Mapped[str | None] = mapped_column(
        Text, server_default="ACTIVE", nullable=True
    )
    created_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )
    location: Mapped[str | None] = mapped_column(
        Text, server_default="Bengaluru, Hyderabad", nullable=True
    )
    job_type: Mapped[str | None] = mapped_column(Text, server_default="Full Time", nullable=True)
    open_date: Mapped[str | None] = mapped_column(Text, server_default="Oct 15, 2026", nullable=True)
    close_date: Mapped[str | None] = mapped_column(Text, server_default="Nov 30, 2026", nullable=True)
    interview_schedule: Mapped[str | None] = mapped_column(
        Text, server_default="Dec 05 - Dec 10, 2026", nullable=True
    )
    drive_status: Mapped[str | None] = mapped_column(Text, server_default="ACTIVE", nullable=True)
    logo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_vacancies: Mapped[int | None] = mapped_column(Integer, server_default="15", nullable=True)


class PlacementApplication(Base):
    __tablename__ = "placement_applications"
    __table_args__ = (
        Index("idx_applications_job", "job_id"),
        Index("idx_applications_student", "student_roll_no"),
        Index("idx_applications_stage", "stage"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("placement_jobs.id", ondelete="CASCADE"), nullable=False
    )
    student_roll_no: Mapped[str] = mapped_column(
        Text, ForeignKey("students.roll_no", ondelete="CASCADE"), nullable=False
    )
    student_name: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(Text, nullable=False)
    stage: Mapped[str] = mapped_column(Text, server_default="REGISTERED", nullable=False)
    match_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    eligibility_status: Mapped[str | None] = mapped_column(
        Text, server_default="ELIGIBLE", nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    applied_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )
    updated_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class PipelineStageHistory(Base):
    __tablename__ = "pipeline_stage_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("placement_applications.id", ondelete="CASCADE"), nullable=False
    )
    from_stage: Mapped[str | None] = mapped_column(Text, nullable=True)
    to_stage: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[str | None] = mapped_column(Text, server_default="TPO Officer", nullable=True)
    created_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class MockInterview(Base):
    __tablename__ = "mock_interviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_roll_no: Mapped[str] = mapped_column(Text, nullable=False)
    student_name: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(Text, nullable=False)
    interviewer_name: Mapped[str] = mapped_column(Text, nullable=False)
    interviewer_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    interview_type: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_date: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_time: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str | None] = mapped_column(Text, server_default="Scheduled", nullable=True)
    attendance_status: Mapped[str | None] = mapped_column(
        Text, server_default="Pending", nullable=True
    )
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)
    weaknesses: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )
    updated_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class PlacementSetting(Base):
    __tablename__ = "placement_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    officer_email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    officer_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    designation: Mapped[str | None] = mapped_column(
        Text, server_default="Senior Head of Training & Placement", nullable=True
    )
    department: Mapped[str | None] = mapped_column(
        Text, server_default="Training & Placement Cell", nullable=True
    )
    phone: Mapped[str | None] = mapped_column(Text, nullable=True)
    academic_year: Mapped[str | None] = mapped_column(Text, server_default="2025-2026", nullable=True)
    placement_season: Mapped[str | None] = mapped_column(
        Text, server_default="Phase-1 (Autumn / Winter 2026)", nullable=True
    )
    email_notifications: Mapped[int | None] = mapped_column(
        Integer, server_default="1", nullable=True
    )
    sms_notifications: Mapped[int | None] = mapped_column(
        Integer, server_default="0", nullable=True
    )
    auto_shortlist_threshold: Mapped[float | None] = mapped_column(
        Float, server_default="75.0", nullable=True
    )
    allow_multi_offers: Mapped[int | None] = mapped_column(
        Integer, server_default="0", nullable=True
    )
    max_offers_per_student: Mapped[int | None] = mapped_column(
        Integer, server_default="2", nullable=True
    )
    updated_at: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_action", "action"),
        Index("idx_audit_time", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_role: Mapped[str | None] = mapped_column(Text, nullable=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    resource_type: Mapped[str] = mapped_column(Text, nullable=False)
    resource_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[object | None] = mapped_column(
        DateTime(timezone=False), server_default=func.current_timestamp(), nullable=True
    )
