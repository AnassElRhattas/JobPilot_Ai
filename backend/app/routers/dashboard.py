"""
Route : Dashboard
Statistiques globales pour l'interface principale.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.job import Job
from app.models.job_analysis import JobAnalysis
from app.models.email_draft import EmailDraft
from app.models.application import Application
from app.models.search_run import SearchRun
from app.schemas import DashboardStats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    """Statistiques globales pour le dashboard."""
    total_jobs = db.query(Job).filter(
        Job.is_duplicate == False,
        Job.is_hidden == False
    ).count()

    # Emails en attente de validation
    emails_to_validate = db.query(EmailDraft).filter(
        EmailDraft.status.in_(["draft", "reviewed"])
    ).count()

    # Candidatures envoyées
    applications_sent = db.query(Application).filter(
        Application.status.in_(["sent", "viewed", "replied", "interview", "accepted"])
    ).count()

    # Offres pertinentes (score >= 60)
    relevant_jobs = (
        db.query(Job)
        .join(JobAnalysis)
        .filter(
            Job.is_duplicate == False,
            Job.is_hidden == False,
            JobAnalysis.final_score >= 60,
        )
        .count()
    )

    # Dernière recherche
    last_run = db.query(SearchRun).order_by(SearchRun.started_at.desc()).first()
    last_search_at = last_run.started_at if last_run else None

    return DashboardStats(
        total_jobs=total_jobs,
        jobs_to_validate=emails_to_validate,
        applications_sent=applications_sent,
        relevant_jobs=relevant_jobs,
        last_search_at=last_search_at,
        agent_active=True,
    )
