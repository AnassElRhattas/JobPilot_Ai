"""
Route : Candidatures
Suivi des candidatures envoyées.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional

from app.database import get_db
from app.models.application import Application
from app.schemas import ApplicationResponse, ApplicationUpdateStatus

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=List[ApplicationResponse])
def list_applications(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Liste toutes les candidatures avec filtres."""
    query = db.query(Application).options(joinedload(Application.job))

    if status:
        query = query.filter(Application.status == status)

    return query.order_by(Application.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()


@router.get("/{app_id}", response_model=ApplicationResponse)
def get_application(app_id: int, db: Session = Depends(get_db)):
    """Récupère une candidature par son ID."""
    app = (
        db.query(Application)
        .options(joinedload(Application.job))
        .filter(Application.id == app_id)
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail="Candidature introuvable")
    return app


@router.patch("/{app_id}/status", response_model=ApplicationResponse)
def update_status(app_id: int, data: ApplicationUpdateStatus, db: Session = Depends(get_db)):
    """Met à jour le statut d'une candidature (ex: interview, rejected, accepted)."""
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Candidature introuvable")

    allowed = {"pending", "sent", "viewed", "replied", "interview", "rejected", "accepted", "archived"}
    if data.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Statut invalide. Valeurs autorisées : {allowed}")

    app.status = data.status
    if data.notes:
        app.notes = data.notes
    if data.next_action:
        app.next_action = data.next_action

    db.commit()
    db.refresh(app)
    return app
