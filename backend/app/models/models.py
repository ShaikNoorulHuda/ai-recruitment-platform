from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, default="Recruiter")  # Recruiter | HR Manager | Hiring Manager
    company = Column(String, default="TalentOS Demo Inc.")
    avatar_color = Column(String, default="#6366f1")
    theme = Column(String, default="system")
    notifications_email = Column(Boolean, default=True)
    notifications_app = Column(Boolean, default=True)
    openai_api_key = Column(String, default="")
    # v2.0
    is_admin = Column(Boolean, default=False)
    active = Column(Boolean, default=True)
    department = Column(String, default="")
    created_at = Column(DateTime, default=utcnow)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    department = Column(String, default="Engineering")
    location = Column(String, default="Remote")
    work_mode = Column(String, default="Remote")  # Remote | Hybrid | Onsite
    employment_type = Column(String, default="Full-time")
    seniority = Column(String, default="Mid")
    status = Column(String, default="Open")  # Open | Draft | Archived | Closed
    salary_min = Column(Integer, default=0)
    salary_max = Column(Integer, default=0)
    currency = Column(String, default="USD")
    hiring_manager = Column(String, default="")
    deadline = Column(DateTime, nullable=True)
    summary = Column(Text, default="")
    responsibilities = Column(Text, default="[]")  # JSON list
    required_skills = Column(Text, default="[]")
    preferred_skills = Column(Text, default="[]")
    soft_skills = Column(Text, default="[]")
    keywords = Column(Text, default="[]")
    interview_questions = Column(Text, default="[]")
    salary_suggestion = Column(String, default="")
    description = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    applications = relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    email = Column(String, default="")
    phone = Column(String, default="")
    location = Column(String, default="")
    current_title = Column(String, default="")
    current_employer = Column(String, default="")
    years_experience = Column(Float, default=0)
    skills = Column(Text, default="[]")  # JSON list
    experience = Column(Text, default="[]")  # JSON list of {title, company, start, end, description}
    education = Column(Text, default="[]")  # JSON list of {degree, school, year}
    projects = Column(Text, default="[]")
    certificates = Column(Text, default="[]")
    languages = Column(Text, default="[]")
    github = Column(String, default="")
    linkedin = Column(String, default="")
    portfolio = Column(String, default="")
    visa_status = Column(String, default="")
    resume_filename = Column(String, default="")
    resume_text = Column(Text, default="")
    ai_summary = Column(Text, default="")
    strengths = Column(Text, default="[]")
    weaknesses = Column(Text, default="[]")
    recommended_interview = Column(Text, default="")
    risk_analysis = Column(Text, default="")
    source = Column(String, default="Upload")
    tags = Column(Text, default="[]")  # JSON list of custom tags (v1.1)
    created_at = Column(DateTime, default=utcnow)

    applications = relationship(
        "Application", back_populates="candidate", cascade="all, delete-orphan"
    )


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    stage = Column(String, default="Applied")  # Applied | Screening | Interview | Final | Offer | Rejected
    match_score = Column(Float, default=0)
    skills_match = Column(Float, default=0)
    experience_match = Column(Float, default=0)
    education_match = Column(Float, default=0)
    match_explanation = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    job = relationship("Job", back_populates="applications")
    candidate = relationship("Candidate", back_populates="applications")
    interviews = relationship(
        "Interview", back_populates="application", cascade="all, delete-orphan"
    )


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    title = Column(String, default="Interview")
    interviewer = Column(String, default="")
    scheduled_at = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=60)
    kind = Column(String, default="Technical")  # Technical | Behavioural | Scenario | Screening
    technical_questions = Column(Text, default="[]")
    behavioural_questions = Column(Text, default="[]")
    scenario_questions = Column(Text, default="[]")
    rubric = Column(Text, default="[]")
    notes = Column(Text, default="")
    score = Column(Float, nullable=True)
    decision = Column(String, default="Pending")  # Pending | Advance | Hold | Reject | Hire
    status = Column(String, default="Scheduled")  # Scheduled | Completed | Cancelled
    created_at = Column(DateTime, default=utcnow)

    application = relationship("Application", back_populates="interviews")


class Activity(Base):
    __tablename__ = "activities"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, default="info")  # candidate | job | interview | pipeline | ai | info
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)


class TodoTask(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    done = Column(Boolean, default=False)
    due_date = Column(DateTime, nullable=True)
    priority = Column(String, default="Medium")
    created_at = Column(DateTime, default=utcnow)


class Notification(Base):
    """Smart notification center entries (v1.1)."""

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, default="info")  # candidate | interview | feedback | offer | reminder | info
    title = Column(String, nullable=False)
    body = Column(Text, default="")
    link = Column(String, default="")  # in-app route, e.g. /candidates/3
    read = Column(Boolean, default=False)
    priority = Column(String, default="normal")  # normal | high (v2.0)
    created_at = Column(DateTime, default=utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String, nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)


# ====================== v2.0 models ======================


class Comment(Base):
    """Collaboration: comments with @mentions on candidates/jobs/applications."""

    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String, nullable=False, index=True)  # candidate | job | application
    entity_id = Column(Integer, nullable=False, index=True)
    author_name = Column(String, default="")
    author_role = Column(String, default="")
    body = Column(Text, nullable=False)
    mentions = Column(Text, default="[]")  # JSON list of mentioned names
    created_at = Column(DateTime, default=utcnow)


class Approval(Base):
    """Approval workflow: candidate advance / offer approvals."""

    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, index=True)
    kind = Column(String, default="candidate")  # candidate | offer
    status = Column(String, default="Pending")  # Pending | Approved | Rejected
    requested_by = Column(String, default="")
    decided_by = Column(String, default="")
    note = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)
    decided_at = Column(DateTime, nullable=True)


class EmailTemplate(Base):
    __tablename__ = "email_templates"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String, unique=True, index=True)  # invitation | follow_up | offer | rejection | reminder | document_request | thank_you
    name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)  # {candidate}, {job}, {company}, {sender} placeholders


class EmailMessage(Base):
    __tablename__ = "email_messages"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=True, index=True)
    to_email = Column(String, default="")
    template_kind = Column(String, default="")
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    status = Column(String, default="Draft")  # Draft | Sent | Opened
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)


class TalentPool(Base):
    __tablename__ = "talent_pools"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, default="")
    skills = Column(Text, default="[]")  # JSON list used for AI recommendations
    created_at = Column(DateTime, default=utcnow)

    members = relationship("PoolMember", back_populates="pool", cascade="all, delete-orphan")


class PoolMember(Base):
    __tablename__ = "pool_members"

    id = Column(Integer, primary_key=True, index=True)
    pool_id = Column(Integer, ForeignKey("talent_pools.id"), nullable=False, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False, index=True)
    added_at = Column(DateTime, default=utcnow)

    pool = relationship("TalentPool", back_populates="members")


class Document(Base):
    """Document center: CVs, JDs, offer letters, notes, contracts, certificates."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    kind = Column(String, default="CV")  # CV | Job Description | Offer Letter | Interview Notes | Contract | Certificate
    entity_type = Column(String, default="")  # candidate | job | application
    entity_id = Column(Integer, nullable=True, index=True)
    content = Column(Text, default="")
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_email = Column(String, default="", index=True)
    action = Column(String, nullable=False)
    detail = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow, index=True)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token = Column(String, unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)


# ---------------------------------------------------------------------------
# Platform (v3): multi-tenancy
# ---------------------------------------------------------------------------
class Tenant(Base):
    """A company workspace. Single-tenant deployments run entirely inside the
    default tenant (id=1); every core table carries a tenant_id (added by the
    in-place startup migration, defaulted to 1) so data is already partitioned
    when multi-tenant routing lands. Tier + branding live here per company."""

    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    tier = Column(String, default="enterprise")  # lite | pro | enterprise
    branding = Column(Text, default="{}")  # JSON: logo_url, primary_color, product_name
    settings = Column(Text, default="{}")  # JSON: tenant-scoped configuration
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)


DEFAULT_TENANT_ID = 1
