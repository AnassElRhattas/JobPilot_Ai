"""
Route : Emails de candidature
Afficher, modifier, valider et envoyer les brouillons.
La validation humaine est OBLIGATOIRE avant tout envoi.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from fastapi import Query
from datetime import datetime, timezone

from app.database import get_db
from app.models.email_draft import EmailDraft
from app.models.application import Application
from app.schemas import (
    EmailDraftCreate, EmailDraftUpdate, EmailDraftResponse,
    EmailValidateRequest, ApplicationResponse, MessageResponse
)

router = APIRouter(prefix="/api/emails", tags=["emails"])


@router.get("", response_model=List[EmailDraftResponse])
def list_drafts(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Liste tous les brouillons d'email."""
    query = db.query(EmailDraft).options(joinedload(EmailDraft.job))

    if status:
        query = query.filter(EmailDraft.status == status)

    return query.order_by(EmailDraft.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()


@router.get("/{draft_id}", response_model=EmailDraftResponse)
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    """Récupère un brouillon par son ID."""
    draft = (
        db.query(EmailDraft)
        .options(joinedload(EmailDraft.job))
        .filter(EmailDraft.id == draft_id)
        .first()
    )
    if not draft:
        raise HTTPException(status_code=404, detail="Brouillon introuvable")
    return draft


@router.put("/{draft_id}", response_model=EmailDraftResponse)
def update_draft(draft_id: int, data: EmailDraftUpdate, db: Session = Depends(get_db)):
    """
    Modifie un brouillon (destinataire, objet, corps).
    Seul un brouillon non encore envoyé peut être modifié.
    """
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Brouillon introuvable")

    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="Impossible de modifier un email déjà envoyé")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(draft, key, value)

    # Repasser en statut "draft" si modifié après validation
    if draft.status == "validated":
        draft.status = "draft"
        draft.validated_by_human = False
        draft.validated_at = None

    db.commit()
    db.refresh(draft)
    return draft


@router.post("/{draft_id}/validate", response_model=EmailDraftResponse)
def validate_draft(draft_id: int, body: EmailValidateRequest, db: Session = Depends(get_db)):
    """
    Valide un brouillon SANS l'envoyer.
    La validation humaine est enregistrée séparément de l'envoi.
    """
    if not body.confirmed:
        raise HTTPException(status_code=400, detail="La confirmation explicite est requise (confirmed: true)")

    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Brouillon introuvable")

    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="L'email a déjà été envoyé")

    if not draft.recipient:
        raise HTTPException(status_code=400, detail="Le destinataire est obligatoire avant validation")

    draft.validated_by_human = True
    draft.validated_at = datetime.now(timezone.utc)
    draft.status = "validated"

    db.commit()
    db.refresh(draft)
    return draft


@router.post("/{draft_id}/send", response_model=ApplicationResponse)
def send_email(draft_id: int, db: Session = Depends(get_db)):
    """
    Envoie l'email via Gmail API.
    REQUIERT que validated_by_human soit True.
    Cette route vérifie la validation avant tout envoi.
    """
    draft = (
        db.query(EmailDraft)
        .options(joinedload(EmailDraft.job))
        .filter(EmailDraft.id == draft_id)
        .first()
    )
    if not draft:
        raise HTTPException(status_code=404, detail="Brouillon introuvable")

    # ⚠️ GARDE DE SÉCURITÉ — Ne jamais contourner
    if not draft.validated_by_human:
        raise HTTPException(
            status_code=403,
            detail="Envoi refusé : la validation humaine est obligatoire. "
                   "Appelez d'abord POST /emails/{id}/validate."
        )

    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="L'email a déjà été envoyé")

    if not draft.recipient:
        raise HTTPException(status_code=400, detail="Le destinataire est manquant")

    # ─── Envoi sécurisé : Gmail OAuth en priorité, puis fallback SMTP ───
    from app.services.gmail_oauth_service import GmailOAuthService
    from app.services.email_service import EmailService

    gmail_status = GmailOAuthService.get_status(db)
    smtp_config = EmailService.get_email_config(db)

    if gmail_status["connected"]:
        # Récupérer le nom de l'expéditeur depuis SMTP ou settings
        sender_name = smtp_config.get("sender_name", "")
        send_result = GmailOAuthService.send_email(
            db=db,
            to_email=draft.recipient,
            subject=draft.subject,
            body=draft.body,
            sender_name=sender_name,
        )
    elif smtp_config["connected"]:
        send_result = EmailService.send_email_smtp(
            db=db,
            to_email=draft.recipient,
            subject=draft.subject,
            body=draft.body,
        )
    else:
        raise HTTPException(
            status_code=400,
            detail="Aucun service d'envoi configuré. Connectez Gmail OAuth ou SMTP dans les Paramètres."
        )

    if not send_result["success"]:
        draft.send_error = send_result["message"]
        db.commit()
        raise HTTPException(status_code=400, detail=send_result["message"])

    now = datetime.now(timezone.utc)
    draft.status = "sent"
    draft.sent_at = now

    # Créer ou mettre à jour la candidature
    application = Application(
        job_id=draft.job_id,
        email_draft_id=draft.id,
        status="sent",
        sent_at=now,
    )
    db.add(application)

    # Mettre à jour le statut de l'offre
    if draft.job:
        draft.job.status = "sent"

    db.commit()
    db.refresh(application)
    return application


@router.delete("/{draft_id}", response_model=MessageResponse)
def delete_draft(draft_id: int, db: Session = Depends(get_db)):
    """Supprime un brouillon non envoyé."""
    draft = db.query(EmailDraft).filter(EmailDraft.id == draft_id).first()
    if not draft:
        raise HTTPException(status_code=404, detail="Brouillon introuvable")

    if draft.status == "sent":
        raise HTTPException(status_code=400, detail="Impossible de supprimer un email déjà envoyé")

    db.delete(draft)
    db.commit()
    return {"message": "Brouillon supprimé", "success": True}
