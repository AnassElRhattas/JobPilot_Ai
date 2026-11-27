"""
Service Gmail OAuth 2.0 pour JobPilot AI.
Gère l'autorisation, le stockage des tokens, le refresh automatique et l'envoi via l'API Gmail.
"""
import base64
import json
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from app.models.setting import Setting
from app.config import settings as app_settings

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request as GoogleRequest
    from google_auth_oauthlib.flow import Flow
    from googleapiclient.discovery import build as google_build
    GOOGLE_LIBS_AVAILABLE = True
except ImportError:
    GOOGLE_LIBS_AVAILABLE = False

# Scopes nécessaires
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]

# Clés utilisées dans la table settings
KEY_GMAIL_ACCESS_TOKEN   = "GMAIL_ACCESS_TOKEN"
KEY_GMAIL_REFRESH_TOKEN  = "GMAIL_REFRESH_TOKEN"
KEY_GMAIL_TOKEN_EXPIRY   = "GMAIL_TOKEN_EXPIRY"
KEY_GMAIL_CONNECTED_EMAIL = "GMAIL_CONNECTED_EMAIL"
KEY_GMAIL_CONNECTED      = "GMAIL_CONNECTED"


def _upsert_setting(db: Session, key: str, value: str, description: str = "") -> None:
    """Crée ou met à jour une entrée dans la table settings."""
    item = db.query(Setting).filter(Setting.key == key).first()
    if not item:
        item = Setting(key=key, value=value, description=description)
        db.add(item)
    else:
        item.value = value
    db.commit()


def _get_setting(db: Session, key: str, default: str = "") -> str:
    item = db.query(Setting).filter(Setting.key == key).first()
    return item.value if item else default


def _delete_setting(db: Session, key: str) -> None:
    item = db.query(Setting).filter(Setting.key == key).first()
    if item:
        db.delete(item)
        db.commit()


# Cache mémoire de secours pour le code_verifier PKCE
_PKCE_CACHE: Dict[str, str] = {}


class GmailOAuthService:

    @staticmethod
    def _get_client_config() -> Dict:
        """Construit la configuration client OAuth2 depuis le .env."""
        return {
            "web": {
                "client_id": app_settings.gmail_client_id,
                "client_secret": app_settings.gmail_client_secret,
                "redirect_uris": [app_settings.gmail_redirect_uri],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        }

    @staticmethod
    def get_authorization_url(db: Optional[Session] = None) -> Dict[str, str]:
        """
        Génère l'URL d'autorisation Google OAuth 2.0.
        Sauvegarde le code_verifier PKCE pour l'échange de token.
        Retourne {'url': '...', 'state': '...'}.
        """
        if not GOOGLE_LIBS_AVAILABLE:
            return {"error": "Bibliothèques Google OAuth non installées."}
        if not app_settings.gmail_client_id or not app_settings.gmail_client_secret:
            return {"error": "GMAIL_CLIENT_ID ou GMAIL_CLIENT_SECRET non configuré dans .env"}

        flow = Flow.from_client_config(
            GmailOAuthService._get_client_config(),
            scopes=SCOPES,
            redirect_uri=app_settings.gmail_redirect_uri,
        )
        auth_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true",
        )

        # Sauvegarder le code_verifier (PKCE) pour l'étape du callback
        verifier = getattr(flow, "code_verifier", None)
        if verifier and state:
            _PKCE_CACHE[state] = verifier
            if db:
                try:
                    _upsert_setting(db, f"GMAIL_PKCE_{state}", verifier, "PKCE code verifier")
                except Exception:
                    pass

        return {"url": auth_url, "state": state}

    @staticmethod
    def exchange_code_for_tokens(code: str, state: str, db: Session) -> Dict[str, Any]:
        """
        Échange le code d'autorisation contre les access/refresh tokens.
        Récupère le code_verifier PKCE correspondant au state.
        Stocke les tokens et l'email connecté en base.
        """
        if not GOOGLE_LIBS_AVAILABLE:
            return {"success": False, "message": "Bibliothèques Google OAuth non installées."}

        try:
            flow = Flow.from_client_config(
                GmailOAuthService._get_client_config(),
                scopes=SCOPES,
                redirect_uri=app_settings.gmail_redirect_uri,
                state=state,
            )

            # Récupérer le code_verifier depuis le cache mémoire ou la base
            code_verifier = _PKCE_CACHE.pop(state, None)
            if not code_verifier and db and state:
                try:
                    code_verifier = _get_setting(db, f"GMAIL_PKCE_{state}")
                    if code_verifier:
                        _delete_setting(db, f"GMAIL_PKCE_{state}")
                except Exception:
                    pass

            fetch_kwargs = {"code": code}
            if code_verifier:
                fetch_kwargs["code_verifier"] = code_verifier

            flow.fetch_token(**fetch_kwargs)
            credentials = flow.credentials

            # Récupérer l'email de l'utilisateur
            service = google_build("oauth2", "v2", credentials=credentials)
            user_info = service.userinfo().get().execute()
            email = user_info.get("email", "")

            # Calculer l'expiry en ISO
            expiry_str = credentials.expiry.isoformat() if credentials.expiry else ""

            # Persister en base
            _upsert_setting(db, KEY_GMAIL_ACCESS_TOKEN, credentials.token or "", "Gmail OAuth access token")
            _upsert_setting(db, KEY_GMAIL_REFRESH_TOKEN, credentials.refresh_token or "", "Gmail OAuth refresh token")
            _upsert_setting(db, KEY_GMAIL_TOKEN_EXPIRY, expiry_str, "Gmail OAuth token expiry (ISO)")
            _upsert_setting(db, KEY_GMAIL_CONNECTED_EMAIL, email, "Email Gmail connecté")
            _upsert_setting(db, KEY_GMAIL_CONNECTED, "true", "Gmail OAuth connecté")

            return {
                "success": True,
                "email": email,
                "message": f"Compte Gmail {email} connecté avec succès !"
            }

        except Exception as e:
            return {"success": False, "message": f"Erreur lors de l'échange du code: {str(e)}"}

    @staticmethod
    def get_status(db: Session) -> Dict[str, Any]:
        """Retourne le statut de connexion Gmail OAuth."""
        connected = _get_setting(db, KEY_GMAIL_CONNECTED, "false").lower() == "true"
        email = _get_setting(db, KEY_GMAIL_CONNECTED_EMAIL, "")
        return {"connected": connected, "email": email, "provider": "gmail_oauth"}

    @staticmethod
    def disconnect(db: Session) -> Dict[str, Any]:
        """Déconnecte le compte Gmail OAuth et supprime les tokens de la base."""
        for key in [KEY_GMAIL_ACCESS_TOKEN, KEY_GMAIL_REFRESH_TOKEN,
                    KEY_GMAIL_TOKEN_EXPIRY, KEY_GMAIL_CONNECTED_EMAIL, KEY_GMAIL_CONNECTED]:
            _delete_setting(db, key)
        return {"success": True, "message": "Compte Gmail déconnecté."}

    @staticmethod
    def _get_credentials(db: Session) -> Optional[Credentials]:
        """
        Reconstruit l'objet Credentials depuis la base de données.
        Rafraîchit automatiquement le token si expiré.
        """
        if not GOOGLE_LIBS_AVAILABLE:
            return None

        access_token   = _get_setting(db, KEY_GMAIL_ACCESS_TOKEN)
        refresh_token  = _get_setting(db, KEY_GMAIL_REFRESH_TOKEN)
        expiry_str     = _get_setting(db, KEY_GMAIL_TOKEN_EXPIRY)

        if not access_token or not refresh_token:
            return None

        # Parser la date d'expiry
        expiry = None
        if expiry_str:
            try:
                expiry = datetime.fromisoformat(expiry_str.replace("Z", "+00:00"))
            except Exception:
                pass

        creds = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=app_settings.gmail_client_id,
            client_secret=app_settings.gmail_client_secret,
            scopes=SCOPES,
        )
        if expiry:
            creds.expiry = expiry

        # Rafraîchir si expiré ou sur le point d'expirer
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(GoogleRequest())
                # Mettre à jour les tokens en base
                _upsert_setting(db, KEY_GMAIL_ACCESS_TOKEN, creds.token or "")
                new_expiry = creds.expiry.isoformat() if creds.expiry else ""
                _upsert_setting(db, KEY_GMAIL_TOKEN_EXPIRY, new_expiry)
                db.commit()
            except Exception:
                return None

        return creds

    @staticmethod
    def send_email(db: Session, to_email: str, subject: str, body: str,
                   sender_name: str = "") -> Dict[str, Any]:
        """
        Envoie un email via l'API Gmail (users.messages.send).
        JAMAIS appelé sans validated_by_human = True dans le router emails.
        """
        if not GOOGLE_LIBS_AVAILABLE:
            return {"success": False, "message": "Bibliothèques Google OAuth non disponibles."}

        creds = GmailOAuthService._get_credentials(db)
        if not creds:
            return {"success": False, "message": "Compte Gmail non connecté ou token invalide."}

        try:
            connected_email = _get_setting(db, KEY_GMAIL_CONNECTED_EMAIL)
            service = google_build("gmail", "v1", credentials=creds)

            msg = MIMEMultipart()
            if sender_name:
                msg["From"] = f"{sender_name} <{connected_email}>"
            else:
                msg["From"] = connected_email
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain", "utf-8"))

            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            result = service.users().messages().send(
                userId="me",
                body={"raw": raw}
            ).execute()

            return {
                "success": True,
                "message": f"Email envoyé via Gmail API à {to_email} !",
                "gmail_message_id": result.get("id", "")
            }

        except Exception as e:
            return {"success": False, "message": f"Erreur Gmail API: {str(e)}"}

    @staticmethod
    def send_test_email(db: Session, test_recipient: Optional[str] = None) -> Dict[str, Any]:
        """Envoie un email de test pour vérifier la connexion Gmail OAuth."""
        status = GmailOAuthService.get_status(db)
        if not status["connected"]:
            return {"success": False, "message": "Aucun compte Gmail connecté."}
        to = test_recipient or status["email"]
        return GmailOAuthService.send_email(
            db=db,
            to_email=to,
            subject="[JobPilot AI] Test connexion Gmail OAuth ✅",
            body=(
                f"Bonjour,\n\n"
                f"Votre compte Gmail ({status['email']}) est correctement connecté à JobPilot AI via OAuth 2.0 !\n\n"
                "Vous pouvez désormais valider et envoyer vos candidatures de stage en toute sécurité.\n\n"
                "Cordialement,\nJobPilot AI"
            ),
        )
