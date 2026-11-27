"""
Configuration centralisée via pydantic-settings.
Charge automatiquement les variables depuis .env
"""
from pydantic_settings import BaseSettings
from typing import Literal
from pathlib import Path

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # Base de données
    database_url: str = "mysql+pymysql://root:password@localhost:3306/jobpilot_ai"

    # Sécurité
    secret_key: str = "CHANGEME"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080

    # France Travail
    france_travail_client_id: str = ""
    france_travail_client_secret: str = ""

    # Adzuna
    adzuna_app_id: str = ""
    adzuna_api_key: str = ""

    # Gemini
    gemini_api_key: str = ""

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma4:26b"

    # AI Provider
    ai_provider: Literal["ollama", "gemini", "auto"] = "auto"

    # Gmail OAuth
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_redirect_uri: str = "http://localhost:8000/api/gmail/callback"

    # Scheduler
    search_interval_hours: int = 12
    scheduler_enabled: bool = False

    # CORS
    frontend_url: str = "http://localhost:5173"

    class Config:
        env_file = str(_ENV_FILE)
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
