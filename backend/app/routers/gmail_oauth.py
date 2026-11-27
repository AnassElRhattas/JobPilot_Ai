"""
Router Gmail OAuth 2.0 pour JobPilot AI.
Endpoints :
  GET  /api/gmail/auth-url     → URL d'autorisation Google
  GET  /api/gmail/callback     → callback OAuth (échange du code)
  GET  /api/gmail/status       → statut de connexion
  POST /api/gmail/disconnect   → déconnexion
  POST /api/gmail/send-test    → email de test
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.services.gmail_oauth_service import GmailOAuthService

router = APIRouter(prefix="/api/gmail", tags=["gmail-oauth"])


class TestRecipientRequest(BaseModel):
    test_recipient: Optional[str] = None


@router.get("/auth-url")
def get_auth_url(db: Session = Depends(get_db)):
    """
    Génère l'URL d'autorisation Google OAuth 2.0.
    Le frontend ouvre cette URL dans une nouvelle fenêtre/onglet.
    """
    result = GmailOAuthService.get_authorization_url(db=db)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/callback")
def oauth_callback(code: str = None, state: str = None, error: str = None,
                   db: Session = Depends(get_db)):
    """
    Point de callback OAuth 2.0 — Google redirige ici après autorisation.
    Échange le code contre les tokens, puis redirige vers le frontend.
    """
    if error:
        # Autorisation refusée par l'utilisateur
        html = f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>JobPilot AI — Connexion Gmail</title></head>
        <body style="font-family:sans-serif;text-align:center;padding:60px;background:#fef2f2;">
          <div style="max-width:400px;margin:auto;background:white;border-radius:16px;padding:40px;box-shadow:0 4px 24px rgba(0,0,0,.1);">
            <div style="font-size:48px;">❌</div>
            <h2 style="color:#dc2626;">Connexion annulée</h2>
            <p style="color:#6b7280;">L'autorisation Gmail a été refusée ou annulée.</p>
            <p style="color:#9ca3af;font-size:0.85em;">Erreur : {error}</p>
            <button onclick="window.close()" style="margin-top:16px;padding:10px 24px;background:#6b7280;color:white;border:none;border-radius:8px;cursor:pointer;">Fermer</button>
          </div>
        </body>
        </html>
        """
        return HTMLResponse(content=html, status_code=200)

    if not code:
        raise HTTPException(status_code=400, detail="Code d'autorisation manquant.")

    result = GmailOAuthService.exchange_code_for_tokens(code=code, state=state or "", db=db)

    if result["success"]:
        email = result.get("email", "")
        html = f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>JobPilot AI — Gmail connecté !</title></head>
        <body style="font-family:sans-serif;text-align:center;padding:60px;background:#f0fdf4;">
          <div style="max-width:400px;margin:auto;background:white;border-radius:16px;padding:40px;box-shadow:0 4px 24px rgba(0,0,0,.1);">
            <div style="font-size:48px;">✅</div>
            <h2 style="color:#16a34a;">Gmail connecté !</h2>
            <p style="color:#374151;">Votre compte <strong>{email}</strong> est maintenant connecté à JobPilot AI.</p>
            <p style="color:#6b7280;font-size:0.9em;">Vous pouvez fermer cette fenêtre et retourner dans l'application.</p>
            <button onclick="window.close()" style="margin-top:16px;padding:10px 24px;background:#16a34a;color:white;border:none;border-radius:8px;cursor:pointer;font-size:1em;">Fermer cette fenêtre</button>
          </div>
          <script>
            // Notifier la fenêtre parente que la connexion a réussi
            if (window.opener) {{
              window.opener.postMessage({{ type: 'GMAIL_OAUTH_SUCCESS', email: '{email}' }}, '*');
            }}
            // Fermeture auto après 3 secondes
            setTimeout(() => window.close(), 3000);
          </script>
        </body>
        </html>
        """
        return HTMLResponse(content=html, status_code=200)
    else:
        html = f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>JobPilot AI — Erreur</title></head>
        <body style="font-family:sans-serif;text-align:center;padding:60px;background:#fef2f2;">
          <div style="max-width:400px;margin:auto;background:white;border-radius:16px;padding:40px;box-shadow:0 4px 24px rgba(0,0,0,.1);">
            <div style="font-size:48px;">❌</div>
            <h2 style="color:#dc2626;">Erreur de connexion</h2>
            <p style="color:#6b7280;">{result.get('message', 'Erreur inconnue')}</p>
            <button onclick="window.close()" style="margin-top:16px;padding:10px 24px;background:#dc2626;color:white;border:none;border-radius:8px;cursor:pointer;">Fermer</button>
          </div>
        </body>
        </html>
        """
        return HTMLResponse(content=html, status_code=200)


@router.get("/status")
def get_gmail_status(db: Session = Depends(get_db)):
    """Retourne le statut de connexion Gmail OAuth."""
    return GmailOAuthService.get_status(db)


@router.post("/disconnect")
def disconnect_gmail(db: Session = Depends(get_db)):
    """Déconnecte le compte Gmail OAuth."""
    return GmailOAuthService.disconnect(db)


@router.post("/send-test")
def send_test(data: TestRecipientRequest, db: Session = Depends(get_db)):
    """Envoie un email de test via Gmail OAuth pour vérifier la connexion."""
    result = GmailOAuthService.send_test_email(db, test_recipient=data.test_recipient)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result
