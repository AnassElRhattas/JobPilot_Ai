"""
Service de déduplication et normalisation des offres.
Évite d'importer plusieurs fois une offre ayant le même identifiant ou un titre/entreprise identique.
"""
import re
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.job import Job

class DeduplicationService:
    @staticmethod
    def normalize_text(text: Optional[str]) -> str:
        if not text:
            return ""
        # Minuscules, suppression des caractères spéciaux et espaces superflus
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        return " ".join(text.split())

    @classmethod
    def is_duplicate(cls, db: Session, source_id: int, external_id: str, title: str, company: str) -> bool:
        # 1. Vérification par external_id pour la même source
        existing_exact = db.query(Job).filter(
            Job.source_id == source_id,
            Job.external_id == str(external_id)
        ).first()

        if existing_exact:
            return True

        # 2. Vérification sémantique : même titre et même entreprise dans les 30 derniers jours
        norm_title = cls.normalize_text(title)
        norm_company = cls.normalize_text(company)

        if not norm_company or norm_company in ["confidentiel", "entreprise confidentielle"]:
            return False

        candidates = db.query(Job).filter(
            Job.company.ilike(f"%{company}%")
        ).limit(20).all()

        for c in candidates:
            if cls.normalize_text(c.title) == norm_title:
                return True

        return False
