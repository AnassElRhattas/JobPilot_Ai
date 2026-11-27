"""
Classe de base abstraite pour tous les connecteurs d'offres d'emploi.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime

class BaseJobSource(ABC):
    def __init__(self, name: str, source_id: Optional[int] = None):
        self.name = name
        self.source_id = source_id

    @abstractmethod
    async def fetch_jobs(self, keywords: List[str], locations: List[str], limit: int = 20) -> List[Dict[str, Any]]:
        """
        Récupère les offres depuis la source et retourne une liste de dictionnaires standardisés :
        {
            "external_id": str,
            "title": str,
            "company": str,
            "location": str,
            "country": str,
            "contract_type": str,
            "duration": str,
            "description": str,
            "salary": str,
            "source_url": str,
            "posted_at": datetime or None,
            "raw_data": dict
        }
        """
        raise NotImplementedError
