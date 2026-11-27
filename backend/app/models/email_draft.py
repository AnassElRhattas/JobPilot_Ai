"""
Modèle SQLAlchemy : Brouillon d'email de candidature
L'email ne peut être envoyé qu'après validation humaine explicite.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)

    # Contenu de l'email
    recipient = Column(String(200), nullable=True)
    cc = Column(String(500), nullable=True)
    subject = Column(String(300), nullable=False)
    body = Column(Text, nullable=False)

    # Statut du brouillon
    # draft | reviewed | validated | sent | rejected
    status = Column(String(50), nullable=False, default="draft")

    # Validation humaine — OBLIGATOIRE avant envoi
    validated_by_human = Column(Boolean, nullable=False, default=False)
    validated_at = Column(DateTime(timezone=True), nullable=True)

    # Envoi
    sent_at = Column(DateTime(timezone=True), nullable=True)
    gmail_message_id = Column(String(255), nullable=True)
    send_error = Column(Text, nullable=True)

    # Génération
    generated_by = Column(String(50), nullable=True)   # "ollama" | "gemini" | "manual"

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relations
    job = relationship("Job", back_populates="email_drafts")
    applications = relationship("Application", back_populates="email_draft")
