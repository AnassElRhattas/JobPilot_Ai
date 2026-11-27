"""
Modèle SQLAlchemy : Historique des recherches automatiques
"""
from sqlalchemy import Column, Integer, String, DateTime, JSON, Text
from sqlalchemy.sql import func
from app.database import Base


class SearchRun(Base):
    __tablename__ = "search_runs"

    id = Column(Integer, primary_key=True, index=True)

    # Déclencheur
    trigger = Column(String(50), nullable=False, default="manual")   # "manual" | "scheduler"

    # Résultats
    status = Column(String(50), nullable=False, default="running")   # "running" | "success" | "error"
    sources_used = Column(JSON, nullable=True, default=list)         # ["france_travail", "adzuna"]
    jobs_fetched = Column(Integer, nullable=False, default=0)
    jobs_new = Column(Integer, nullable=False, default=0)
    jobs_duplicates = Column(Integer, nullable=False, default=0)
    jobs_filtered_out = Column(Integer, nullable=False, default=0)
    jobs_analyzed = Column(Integer, nullable=False, default=0)

    # Erreurs
    error_message = Column(Text, nullable=True)

    # Timing
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
