"""
Modèle SQLAlchemy : Sources d'offres (France Travail, Adzuna, etc.)
"""
from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class JobSource(Base):
    __tablename__ = "job_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)        # "France Travail"
    api_type = Column(String(50), nullable=False)     # "france_travail" | "adzuna" | "jooble"
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    # Configuration spécifique à la source (stockée en JSON)
    config = Column(JSON, nullable=True, default=dict)

    # Statistiques
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_run_status = Column(String(50), nullable=True)   # "success" | "error" | "partial"
    total_jobs_fetched = Column(Integer, nullable=False, default=0)
    last_jobs_count = Column(Integer, nullable=False, default=0)
    error_message = Column(String(500), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    jobs = relationship("Job", back_populates="source")
