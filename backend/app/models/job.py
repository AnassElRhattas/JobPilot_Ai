"""
Modèle SQLAlchemy : Offre d'emploi normalisée
Toutes les sources sont converties dans ce format commun.
"""
from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)

    # Clé de déduplication : source + identifiant externe
    source_id = Column(Integer, ForeignKey("job_sources.id"), nullable=False, index=True)
    external_id = Column(String(255), nullable=False)   # ID original dans la source
    source_url = Column(String(500), nullable=True)     # URL originale de l'offre

    # Données de l'offre
    title = Column(String(300), nullable=False)
    company = Column(String(200), nullable=True)
    location = Column(String(200), nullable=True)
    country = Column(String(100), nullable=True)
    contract_type = Column(String(100), nullable=True)  # "Stage", "CDD", etc.
    duration = Column(String(100), nullable=True)        # "6 mois"
    description = Column(Text, nullable=True)
    salary = Column(String(100), nullable=True)
    contact_email = Column(String(150), nullable=True)
    posted_at = Column(DateTime(timezone=True), nullable=True)

    # Données brutes normalisées (JSON)
    raw_data = Column(JSON, nullable=True)

    # Statut de traitement
    status = Column(String(50), nullable=False, default="new")
    # new | analyzed | email_generated | sent | archived | rejected

    # Flags
    is_duplicate = Column(Boolean, nullable=False, default=False)
    is_hidden = Column(Boolean, nullable=False, default=False)

    # Timestamps
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    source = relationship("JobSource", back_populates="jobs")
    analysis = relationship("JobAnalysis", back_populates="job", uselist=False)
    email_drafts = relationship("EmailDraft", back_populates="job")
    applications = relationship("Application", back_populates="job")

    @property
    def email_draft_id(self):
        return self.email_drafts[0].id if self.email_drafts else None
