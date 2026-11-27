"""
Modèle SQLAlchemy : Profil utilisateur
Stocke toutes les préférences de recherche de stage.
"""
from sqlalchemy import Column, Integer, String, Boolean, JSON, DateTime, Text
from sqlalchemy.sql import func
from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, default="")
    email = Column(String(150), nullable=True)

    # Formation
    education = Column(String(200), nullable=False, default="Master 2 Ingénierie Logicielle")
    school = Column(String(200), nullable=True)

    # Critères de stage
    stage_type = Column(String(50), nullable=False, default="Stage PFE")
    duration_min = Column(Integer, nullable=False, default=4)
    duration_max = Column(Integer, nullable=False, default=6)
    start_date = Column(String(10), nullable=True)  # format: YYYY-MM

    # Localisation
    countries = Column(JSON, nullable=False, default=list)      # ["France", "Maroc"]
    cities = Column(JSON, nullable=True, default=list)           # ["Paris", "Lyon"]
    mobility = Column(JSON, nullable=False, default=list)        # ["remote", "hybrid", "onsite"]

    # Compétences
    skills = Column(JSON, nullable=False, default=list)          # ["React", "Laravel", ...]
    job_titles = Column(JSON, nullable=False, default=list)      # ["Full Stack", "Backend", ...]
    level = Column(String(100), nullable=True, default="Stage, Junior compatible")

    # Convention
    convention_available = Column(Boolean, nullable=False, default=True)
    convention_country = Column(String(100), nullable=True, default="Maroc")

    # Mots-clés à exclure
    exclude_keywords = Column(JSON, nullable=False, default=list)  # ["Senior", "CDI", ...]

    # Score minimum pour afficher l'offre
    min_score = Column(Integer, nullable=False, default=60)

    # Informations complémentaires pour les emails
    bio = Column(Text, nullable=True)
    portfolio_url = Column(String(255), nullable=True)
    linkedin_url = Column(String(255), nullable=True)
    github_url = Column(String(255), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Un seul profil actif à la fois
    is_active = Column(Boolean, nullable=False, default=True)
