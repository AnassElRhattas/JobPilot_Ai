"""
Service d'envoi et de connexion email :
1. Support SMTP direct (Gmail App Password, Outlook, OVH, etc.)
2. Support OAuth 2.0 Gmail
3. Test de connexion en direct
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from app.config import settings
from app.models.setting import Setting
from sqlalchemy.orm import Session

class EmailService:
    @staticmethod
    def get_email_config(db: Session) -> Dict[str, Any]:
        """Récupère la configuration email stockée en base (prioritaire) ou dans .env."""
        settings_db = db.query(Setting).all()
        config_map = {s.key: s.value for s in settings_db}
        
        provider = config_map.get("EMAIL_PROVIDER", "smtp")
        smtp_host = config_map.get("SMTP_HOST", "smtp.gmail.com")
        smtp_port = int(config_map.get("SMTP_PORT", 587))
        smtp_user = config_map.get("SMTP_USER", "")
        smtp_password = config_map.get("SMTP_PASSWORD", "")
        smtp_use_tls = config_map.get("SMTP_USE_TLS", "true").lower() == "true"
        sender_email = config_map.get("SENDER_EMAIL", smtp_user)
        sender_name = config_map.get("SENDER_NAME", "Anass El Rhattas")

        return {
            "provider": provider,
            "smtp_host": smtp_host,
            "smtp_port": smtp_port,
            "smtp_user": smtp_user,
            "smtp_password": smtp_password,
            "smtp_use_tls": smtp_use_tls,
            "sender_email": sender_email,
            "sender_name": sender_name,
            "connected": bool(smtp_user and smtp_password)
        }

    @staticmethod
    def test_smtp_connection(host: str, port: int, user: str, password: str, use_tls: bool = True) -> Dict[str, Any]:
        """Teste la connexion SMTP avec les identifiants fournis."""
        try:
            if not host or not user or not password:
                return {"success": False, "message": "Hôte, email ou mot de passe manquant"}

            server = smtplib.SMTP(host, port, timeout=10)
            if use_tls:
                server.starttls()
            server.login(user, password)
            server.quit()
            return {"success": True, "message": "Connexion SMTP réussie avec succès !"}
        except smtplib.SMTPAuthenticationError:
            return {"success": False, "message": "Échec de l'authentification : mot de passe ou identifiant incorrect. Pour Gmail, utilisez un 'Mot de passe d'application' dédié."}
        except Exception as e:
            return {"success": False, "message": f"Erreur de connexion SMTP: {str(e)}"}

    @classmethod
    def send_email_smtp(cls, db: Session, to_email: str, subject: str, body: str) -> Dict[str, Any]:
        """Envoie un email via la configuration SMTP active."""
        config = cls.get_email_config(db)
        if not config["connected"]:
            return {"success": False, "message": "Le service email n'est pas encore configuré."}

        try:
            msg = MIMEMultipart()
            sender_display = f"{config['sender_name']} <{config['sender_email']}>" if config['sender_name'] else config['sender_email']
            msg["From"] = sender_display
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain", "utf-8"))

            server = smtplib.SMTP(config["smtp_host"], config["smtp_port"], timeout=15)
            if config["smtp_use_tls"]:
                server.starttls()
            server.login(config["smtp_user"], config["smtp_password"])
            server.sendmail(config["sender_email"], [to_email], msg.as_string())
            server.quit()

            return {"success": True, "message": f"Email envoyé avec succès à {to_email} !"}
        except Exception as e:
            return {"success": False, "message": f"Erreur lors de l'envoi de l'email: {str(e)}"}
