"""
Router pour la gestion et la connexion du compte email depuis l'interface utilisateur.
Permet de configurer SMTP (Gmail, Outlook, etc.) ou OAuth avec test de connexion immédiat.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.database import get_db
from app.models.setting import Setting
from app.services.email_service import EmailService

router = APIRouter(prefix="/api/email-settings", tags=["email-settings"])

class EmailConfigRequest(BaseModel):
    provider: str = "smtp"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    smtp_use_tls: bool = True
    sender_name: Optional[str] = "Anass El Rhattas"
    sender_email: Optional[str] = None

class TestEmailRequest(BaseModel):
    test_recipient: Optional[str] = None

def _save_or_update_setting(db: Session, key: str, value: str, desc: str = ""):
    item = db.query(Setting).filter(Setting.key == key).first()
    if not item:
        item = Setting(key=key, value=value, description=desc)
        db.add(item)
    else:
        item.value = value
    db.commit()

@router.get("")
def get_email_settings(db: Session = Depends(get_db)):
    """Récupère l'état actuel de la configuration email (sans exposer le mot de passe en clair)."""
    cfg = EmailService.get_email_config(db)
    has_pwd = bool(cfg["smtp_password"])
    return {
        "provider": cfg["provider"],
        "smtp_host": cfg["smtp_host"],
        "smtp_port": cfg["smtp_port"],
        "smtp_user": cfg["smtp_user"],
        "smtp_use_tls": cfg["smtp_use_tls"],
        "sender_name": cfg["sender_name"],
        "sender_email": cfg["sender_email"],
        "connected": cfg["connected"],
        "has_password": has_pwd
    }

@router.post("/connect")
def connect_email(data: EmailConfigRequest, db: Session = Depends(get_db)):
    """
    Connecte le compte email après avoir vérifié la validité de la connexion.
    Enregistre les paramètres en base sécurisée.
    """
    # 1. Tester la connexion
    res = EmailService.test_smtp_connection(
        host=data.smtp_host,
        port=data.smtp_port,
        user=data.smtp_user,
        password=data.smtp_password,
        use_tls=data.smtp_use_tls
    )

    if not res["success"]:
        raise HTTPException(status_code=400, detail=res["message"])

    # 2. Enregistrer les paramètres
    _save_or_update_setting(db, "EMAIL_PROVIDER", data.provider)
    _save_or_update_setting(db, "SMTP_HOST", data.smtp_host)
    _save_or_update_setting(db, "SMTP_PORT", str(data.smtp_port))
    _save_or_update_setting(db, "SMTP_USER", data.smtp_user)
    _save_or_update_setting(db, "SMTP_PASSWORD", data.smtp_password)
    _save_or_update_setting(db, "SMTP_USE_TLS", str(data.smtp_use_tls).lower())
    _save_or_update_setting(db, "SENDER_NAME", data.sender_name or "")
    _save_or_update_setting(db, "SENDER_EMAIL", data.sender_email or data.smtp_user)

    return {
        "success": True,
        "message": "Connexion email établie et validée avec succès !"
    }

@router.post("/disconnect")
def disconnect_email(db: Session = Depends(get_db)):
    """Déconnecte le compte email et supprime les identifiants stockés."""
    for k in ["SMTP_USER", "SMTP_PASSWORD", "SENDER_EMAIL"]:
        item = db.query(Setting).filter(Setting.key == k).first()
        if item:
            item.value = ""
    db.commit()
    return {"success": True, "message": "Compte email déconnecté."}

@router.post("/send-test")
def send_test_email(data: TestEmailRequest, db: Session = Depends(get_db)):
    """Envoie un email de test à l'adresse spécifiée ou à l'expéditeur."""
    cfg = EmailService.get_email_config(db)
    if not cfg["connected"]:
        raise HTTPException(status_code=400, detail="Aucun compte email n'est connecté.")

    target = data.test_recipient or cfg["sender_email"]
    res = EmailService.send_email_smtp(
        db=db,
        to_email=target,
        subject="[JobPilot AI] Test de connexion réussi",
        body=f"Bonjour {cfg['sender_name']},\n\nVotre compte email est correctement configuré et connecté à JobPilot AI !\nVous pouvez désormais valider et envoyer vos candidatures de stage en toute sécurité.\n\nCordialement,\nJobPilot AI"
    )

    if not res["success"]:
        raise HTTPException(status_code=500, detail=res["message"])

    return res
