"""
Route : Offres d'emploi
Lister, filtrer, archiver et déclencher la recherche.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import Optional, List

from app.database import get_db
from app.models.job import Job
from app.models.job_analysis import JobAnalysis
from app.models.search_run import SearchRun
from app.schemas import JobResponse, JobListResponse, SearchRunResponse, MessageResponse, EmailDraftResponse

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=JobListResponse)
def list_jobs(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    min_score: Optional[int] = None,
    source_id: Optional[int] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Liste toutes les offres avec filtres et pagination."""
    query = (
        db.query(Job)
        .options(joinedload(Job.analysis), joinedload(Job.email_drafts))
        .filter(Job.is_duplicate == False, Job.is_hidden == False)
    )

    if status:
        query = query.filter(Job.status == status)
    if source_id:
        query = query.filter(Job.source_id == source_id)
    if search:
        query = query.filter(
            (Job.title.ilike(f"%{search}%")) | (Job.company.ilike(f"%{search}%"))
        )
    if min_score is not None:
        query = query.join(JobAnalysis).filter(JobAnalysis.final_score >= min_score)

    total = query.count()
    items = query.order_by(Job.fetched_at.desc()).offset((page - 1) * per_page).limit(per_page).all()

    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, (total + per_page - 1) // per_page),
    }


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Récupère le détail d'une offre."""
    job = (
        db.query(Job)
        .options(joinedload(Job.analysis), joinedload(Job.email_drafts))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=404, detail="Offre introuvable")
    return job


@router.patch("/{job_id}/archive", response_model=MessageResponse)
def archive_job(job_id: int, db: Session = Depends(get_db)):
    """Archive une offre (ne plus l'afficher)."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Offre introuvable")

    job.is_hidden = True
    job.status = "archived"
    db.commit()
    return {"message": "Offre archivée", "success": True}


@router.post("/{job_id}/generate-email", response_model=EmailDraftResponse)
def generate_email_for_job(job_id: int, db: Session = Depends(get_db)):
    """Génère ou met à jour le brouillon d'email personnalisé pour une offre."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Offre introuvable")

    from app.services.email_generator import EmailGeneratorService
    draft = EmailGeneratorService.create_draft_for_job(db=db, job=job)
    return draft


@router.post("/generate-all-drafts")
def generate_all_drafts(min_score: Optional[int] = None, db: Session = Depends(get_db)):
    """Génère des brouillons d'emails pour toutes les offres qualifiées existantes."""
    from app.models.profile import UserProfile
    from app.services.email_generator import EmailGeneratorService

    profile = db.query(UserProfile).filter(UserProfile.is_active == True).first()
    threshold = min_score if min_score is not None else (profile.min_score if profile else 60)

    # Récupérer les offres qui atteignent le score minimum
    jobs = (
        db.query(Job)
        .join(JobAnalysis)
        .options(joinedload(Job.email_drafts))
        .filter(
            Job.is_duplicate == False,
            Job.is_hidden == False,
            JobAnalysis.final_score >= threshold
        )
        .all()
    )

    created_count = 0
    for j in jobs:
        if not j.email_drafts:
            EmailGeneratorService.create_draft_for_job(db=db, job=j, profile=profile)
            created_count += 1

    return {
        "success": True,
        "created_count": created_count,
        "total_eligible": len(jobs),
        "message": f"{created_count} brouillon(s) d'email généré(s) sur {len(jobs)} offre(s) qualifiée(s) (score >= {threshold}%)."
    }


async def _run_search_task(run_id: int):
    """Tâche de recherche exécutée en arrière-plan avec les connecteurs réels."""
    from app.database import SessionLocal
    from app.services.job_collector import JobCollectorService

    db = SessionLocal()
    try:
        await JobCollectorService.run_search(db=db, run_id=run_id)
    except Exception as e:
        print(f"[SearchTask] Erreur globale: {e}")
    finally:
        db.close()


@router.post("/search/trigger", response_model=SearchRunResponse, status_code=202)
def trigger_search(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Déclenche manuellement une recherche d'offres via les connecteurs réels.
    La recherche s'exécute en arrière-plan.
    """
    run = SearchRun(trigger="manual", status="running")
    db.add(run)
    db.commit()
    db.refresh(run)

    # Lancer la recherche en tâche d'arrière-plan async
    background_tasks.add_task(_run_search_task, run.id)

    return run


@router.get("/search/history", response_model=List[SearchRunResponse])
def search_history(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Historique des recherches."""
    runs = db.query(SearchRun).order_by(SearchRun.started_at.desc()).limit(limit).all()
    return runs
