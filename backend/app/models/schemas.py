from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, EmailStr


# ---------- Auth ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str = ""  # v2.0, additive
    user: "UserOut"


class RefreshRequest(BaseModel):
    refresh_token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    company: str
    avatar_color: str
    theme: str
    notifications_email: bool
    notifications_app: bool
    is_admin: bool = False
    active: bool = True
    department: str = ""

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    theme: Optional[str] = None
    notifications_email: Optional[bool] = None
    notifications_app: Optional[bool] = None
    openai_api_key: Optional[str] = None


# ---------- Jobs ----------
class JobBase(BaseModel):
    title: str
    department: str = "Engineering"
    location: str = "Remote"
    work_mode: str = "Remote"
    employment_type: str = "Full-time"
    seniority: str = "Mid"
    status: str = "Open"
    salary_min: int = 0
    salary_max: int = 0
    currency: str = "USD"
    hiring_manager: str = ""
    deadline: Optional[datetime] = None
    summary: str = ""
    responsibilities: list[str] = []
    required_skills: list[str] = []
    preferred_skills: list[str] = []
    soft_skills: list[str] = []
    keywords: list[str] = []
    interview_questions: list[str] = []
    salary_suggestion: str = ""
    description: str = ""


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    work_mode: Optional[str] = None
    employment_type: Optional[str] = None
    seniority: Optional[str] = None
    status: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    currency: Optional[str] = None
    hiring_manager: Optional[str] = None
    deadline: Optional[datetime] = None
    summary: Optional[str] = None
    responsibilities: Optional[list[str]] = None
    required_skills: Optional[list[str]] = None
    preferred_skills: Optional[list[str]] = None
    soft_skills: Optional[list[str]] = None
    keywords: Optional[list[str]] = None
    interview_questions: Optional[list[str]] = None
    salary_suggestion: Optional[str] = None
    description: Optional[str] = None


class JobOut(JobBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    applicant_count: int = 0

    class Config:
        from_attributes = True


class JDGenerateRequest(BaseModel):
    prompt: str


# ---------- Candidates ----------
class ExperienceItem(BaseModel):
    title: str = ""
    company: str = ""
    start: str = ""
    end: str = ""
    description: str = ""


class EducationItem(BaseModel):
    degree: str = ""
    school: str = ""
    year: str = ""


class CandidateOut(BaseModel):
    tags: list[str] = []
    id: int
    name: str
    email: str
    phone: str
    location: str
    current_title: str
    current_employer: str
    years_experience: float
    skills: list[str] = []
    experience: list[dict] = []
    education: list[dict] = []
    projects: list[dict] = []
    certificates: list[str] = []
    languages: list[str] = []
    github: str
    linkedin: str
    portfolio: str
    visa_status: str
    resume_filename: str
    resume_text: str = ""
    ai_summary: str
    strengths: list[str] = []
    weaknesses: list[str] = []
    recommended_interview: str
    risk_analysis: str
    source: str
    created_at: datetime


class CandidateUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_title: Optional[str] = None
    current_employer: Optional[str] = None
    years_experience: Optional[float] = None
    skills: Optional[list[str]] = None
    github: Optional[str] = None
    linkedin: Optional[str] = None
    portfolio: Optional[str] = None
    visa_status: Optional[str] = None
    tags: Optional[list[str]] = None


# ---------- V1.1: Comparison / Insights / Search / Bulk / Notifications ----------
class CompareRequest(BaseModel):
    candidate_ids: list[int]
    job_id: Optional[int] = None


class NLSearchRequest(BaseModel):
    query: str


class BulkActionRequest(BaseModel):
    candidate_ids: list[int]
    action: str  # reject | move | delete | email
    stage: Optional[str] = None  # for action=move
    email_kind: Optional[str] = None  # rejection | invitation | offer (for action=email)


class NotificationOut(BaseModel):
    id: int
    kind: str
    title: str
    body: str
    link: str
    read: bool
    priority: str = "normal"  # v2.0
    created_at: datetime

    class Config:
        from_attributes = True


class TimelineEvent(BaseModel):
    kind: str
    title: str
    detail: str = ""
    timestamp: Optional[datetime] = None


# ---------- Applications / Pipeline ----------
class ApplicationOut(BaseModel):
    id: int
    job_id: int
    candidate_id: int
    stage: str
    match_score: float
    skills_match: float
    experience_match: float
    education_match: float
    match_explanation: str
    created_at: datetime
    candidate_name: str = ""
    candidate_title: str = ""
    job_title: str = ""


class ApplicationCreate(BaseModel):
    job_id: int
    candidate_id: int
    stage: str = "Applied"


class StageUpdate(BaseModel):
    stage: str


# ---------- Interviews ----------
class InterviewCreate(BaseModel):
    application_id: int
    title: str = "Interview"
    interviewer: str = ""
    scheduled_at: Optional[datetime] = None
    duration_minutes: int = 60
    kind: str = "Technical"


class InterviewUpdate(BaseModel):
    title: Optional[str] = None
    interviewer: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    kind: Optional[str] = None
    notes: Optional[str] = None
    score: Optional[float] = None
    decision: Optional[str] = None
    status: Optional[str] = None


class InterviewOut(BaseModel):
    id: int
    application_id: int
    title: str
    interviewer: str
    scheduled_at: Optional[datetime]
    duration_minutes: int
    kind: str
    technical_questions: list[str] = []
    behavioural_questions: list[str] = []
    scenario_questions: list[str] = []
    rubric: list[dict] = []
    notes: str
    score: Optional[float]
    decision: str
    status: str
    candidate_name: str = ""
    job_title: str = ""


# ---------- Chat ----------
class ChatRequest(BaseModel):
    message: str


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Tasks ----------
class TaskCreate(BaseModel):
    title: str
    due_date: Optional[datetime] = None
    priority: str = "Medium"


class TaskOut(BaseModel):
    id: int
    title: str
    done: bool
    due_date: Optional[datetime]
    priority: str

    class Config:
        from_attributes = True


class ActivityOut(BaseModel):
    id: int
    kind: str
    message: str
    created_at: datetime

    class Config:
        from_attributes = True
