"""
Modèle SQLAlchemy : Analyse IA d'une offre
Résultat du scoring et de l'analyse par Ollama/Gemini.
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class JobAnalysis(Base):
    __tablename__ = "job_analyses"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, unique=True, index=True)

    # Scoring déterministe (calculé par matching.py)
    deterministic_score = Column(Integer, nullable=False, default=0)

    # Scoring IA
    ai_score = Column(Integer, nullable=True)
    final_score = Column(Integer, nullable=False, default=0)   # Score affiché à l'utilisateur

    # Résultat IA structuré
    recommendation = Column(String(50), nullable=True)         # "apply" | "maybe" | "skip"
    summary = Column(Text, nullable=True)
    matched_skills = Column(JSON, nullable=True, default=list)
    missing_skills = Column(JSON, nullable=True, default=list)
    eligibility_notes = Column(JSON, nullable=True, default=dict)
    confidence = Column(Float, nullable=True)

    # Email pré-généré par l'IA
    suggested_email_subject = Column(String(300), nullable=True)
    suggested_email_body = Column(Text, nullable=True)

    # Moteur IA utilisé
    ai_engine = Column(String(50), nullable=True)   # "ollama" | "gemini" | "deterministic"
    ai_model = Column(String(100), nullable=True)   # "gemma4:26b" | "gemini-2.0-flash"
    analysis_duration_ms = Column(Integer, nullable=True)

    # Données brutes
    raw_ai_response = Column(JSON, nullable=True)

    # Timestamps
    analyzed_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    job = relationship("Job", back_populates="analysis")
