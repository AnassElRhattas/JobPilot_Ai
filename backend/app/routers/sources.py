"""
Route : Sources d'offres
Gestion des connecteurs API (France Travail, Adzuna, etc.)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.job_source import JobSource
from app.schemas import JobSourceCreate, JobSourceUpdate, JobSourceResponse, MessageResponse

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.get("", response_model=List[JobSourceResponse])
def list_sources(db: Session = Depends(get_db)):
    """Liste toutes les sources configurées."""
    return db.query(JobSource).order_by(JobSource.name).all()


@router.post("", response_model=JobSourceResponse, status_code=201)
def create_source(data: JobSourceCreate, db: Session = Depends(get_db)):
    """Crée une nouvelle source."""
    source = JobSource(**data.model_dump())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.put("/{source_id}", response_model=JobSourceResponse)
def update_source(source_id: int, data: JobSourceUpdate, db: Session = Depends(get_db)):
    """Met à jour une source (activer/désactiver, changer la config)."""
    source = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source introuvable")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(source, key, value)

    db.commit()
    db.refresh(source)
    return source


@router.delete("/{source_id}", response_model=MessageResponse)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    """Supprime une source."""
    source = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not source:
        raise HTTPException(status_code=404, detail="Source introuvable")

    db.delete(source)
    db.commit()
    return {"message": "Source supprimée", "success": True}
