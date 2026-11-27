"""
Modèle SQLAlchemy : Candidature envoyée ou en attente
Représente une candidature complète (offre + email).
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    email_draft_id = Column(Integer, ForeignKey("email_drafts.id"), nullable=True)

    # Statut de la candidature
    # pending | sent | viewed | replied | interview | rejected | accepted | archived
    status = Column(String(50), nullable=False, default="pending")

    # Notes de suivi
    notes = Column(Text, nullable=True)
    next_action = Column(String(300), nullable=True)
    next_action_date = Column(DateTime(timezone=True), nullable=True)

    # Envoi
    sent_at = Column(DateTime(timezone=True), nullable=True)
    gmail_thread_id = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    job = relationship("Job", back_populates="applications")
    email_draft = relationship("EmailDraft", back_populates="applications")
