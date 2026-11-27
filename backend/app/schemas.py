"""
Schémas Pydantic pour la validation des données API.
Séparation claire entre les schémas de création, de mise à jour et de réponse.
"""
from __future__ import annotations
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Any
from datetime import datetime


# ───────────────────────────────────────────────
# UserProfile
# ───────────────────────────────────────────────

class UserProfileBase(BaseModel):
    name: str
    email: Optional[str] = None
    education: str = "Master 2 Ingénierie Logicielle"
    school: Optional[str] = None
    stage_type: str = "Stage PFE"
    duration_min: int = 4
    duration_max: int = 6
    start_date: Optional[str] = None
    countries: List[str] = []
    cities: List[str] = []
    mobility: List[str] = ["remote", "hybrid", "onsite"]
    skills: List[str] = []
    job_titles: List[str] = []
    level: Optional[str] = None
    convention_available: bool = True
    convention_country: Optional[str] = "Maroc"
    exclude_keywords: List[str] = []
    min_score: int = 60
    bio: Optional[str] = None
    portfolio_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None


class UserProfileCreate(UserProfileBase):
    pass


class UserProfileUpdate(UserProfileBase):
    name: Optional[str] = None
    education: Optional[str] = None
    stage_type: Optional[str] = None
    duration_min: Optional[int] = None
    duration_max: Optional[int] = None
    mobility: Optional[List[str]] = None
    skills: Optional[List[str]] = None


class UserProfileResponse(UserProfileBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────────────────────────────
# JobSource
# ───────────────────────────────────────────────

class JobSourceBase(BaseModel):
    name: str
    api_type: str
    description: Optional[str] = None
    is_active: bool = True
    config: Optional[dict] = {}


class JobSourceCreate(JobSourceBase):
    pass


class JobSourceUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    config: Optional[dict] = None


class JobSourceResponse(JobSourceBase):
    id: int
    last_run_at: Optional[datetime] = None
    last_run_status: Optional[str] = None
    total_jobs_fetched: int
    last_jobs_count: int
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────────────────────────────
# Job
# ───────────────────────────────────────────────

class JobBase(BaseModel):
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    contract_type: Optional[str] = None
    duration: Optional[str] = None
    description: Optional[str] = None
    source_url: Optional[str] = None


class JobResponse(JobBase):
    id: int
    source_id: int
    external_id: str
    status: str
    is_duplicate: bool
    is_hidden: bool
    fetched_at: datetime
    analysis: Optional["JobAnalysisResponse"] = None
    email_draft_id: Optional[int] = None

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    items: List[JobResponse]
    total: int
    page: int
    per_page: int
    pages: int


# ───────────────────────────────────────────────
# JobAnalysis
# ───────────────────────────────────────────────

class JobAnalysisResponse(BaseModel):
    id: int
    job_id: int
    deterministic_score: int
    ai_score: Optional[int] = None
    final_score: int
    recommendation: Optional[str] = None
    summary: Optional[str] = None
    matched_skills: Optional[List[str]] = []
    missing_skills: Optional[List[str]] = []
    eligibility_notes: Optional[dict] = {}
    ai_engine: Optional[str] = None
    ai_model: Optional[str] = None
    analyzed_at: datetime

    class Config:
        from_attributes = True


# ───────────────────────────────────────────────
# EmailDraft
# ───────────────────────────────────────────────

class EmailDraftBase(BaseModel):
    recipient: Optional[str] = None
    cc: Optional[str] = None
    subject: str
    body: str


class EmailDraftCreate(EmailDraftBase):
    job_id: int


class EmailDraftUpdate(BaseModel):
    recipient: Optional[str] = None
    cc: Optional[str] = None
    subject: Optional[str] = None
    body: Optional[str] = None


class EmailDraftResponse(EmailDraftBase):
    id: int
    job_id: int
    status: str
    validated_by_human: bool
    validated_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    generated_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    job: Optional[JobResponse] = None

    class Config:
        from_attributes = True


class EmailValidateRequest(BaseModel):
    """Corps de la requête pour valider et envoyer un email."""
    confirmed: bool  # Doit être True explicitement


# ───────────────────────────────────────────────
# Application
# ───────────────────────────────────────────────

class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    email_draft_id: Optional[int] = None
    status: str
    notes: Optional[str] = None
    next_action: Optional[str] = None
    next_action_date: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime
    job: Optional[JobResponse] = None

    class Config:
        from_attributes = True


class ApplicationUpdateStatus(BaseModel):
    status: str
    notes: Optional[str] = None
    next_action: Optional[str] = None


# ───────────────────────────────────────────────
# SearchRun
# ───────────────────────────────────────────────

class SearchRunResponse(BaseModel):
    id: int
    trigger: str
    status: str
    sources_used: Optional[List[str]] = []
    jobs_fetched: int
    jobs_new: int
    jobs_duplicates: int
    jobs_filtered_out: int
    jobs_analyzed: int
    error_message: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None

    class Config:
        from_attributes = True


# ───────────────────────────────────────────────
# Dashboard Stats
# ───────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_jobs: int
    jobs_to_validate: int
    applications_sent: int
    relevant_jobs: int
    last_search_at: Optional[datetime] = None
    agent_active: bool


# ───────────────────────────────────────────────
# Generic responses
# ───────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str
    success: bool = True


# Forward references
JobResponse.model_rebuild()
EmailDraftResponse.model_rebuild()
