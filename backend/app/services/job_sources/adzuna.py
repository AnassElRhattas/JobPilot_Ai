"""
Connecteur d'offres d'emploi pour l'API Adzuna.
Récupère les offres de stage en France et à l'international.
"""
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.services.job_sources.base import BaseJobSource
from app.config import settings

class AdzunaJobSource(BaseJobSource):
    def __init__(self, source_id: Optional[int] = None):
        super().__init__(name="Adzuna", source_id=source_id)
        self.app_id = settings.adzuna_app_id
        self.app_key = settings.adzuna_api_key

    async def fetch_jobs(self, keywords: List[str], locations: List[str], limit: int = 20) -> List[Dict[str, Any]]:
        if not self.app_id or not self.app_key:
            print("[Adzuna] Identifiants app_id ou app_key manquants.")
            return []

        # Construire une requête propre pour Adzuna
        # Prendre les mots les plus représentatifs pour ne pas sur-contraindre la recherche
        if keywords and len(keywords) > 0:
            # Ex: 'developpeur stage' ou 'stage full stack'
            primary_keyword = keywords[0]
            search_query = f"stage {primary_keyword}"
        else:
            search_query = "stage developpeur"

        country_code = "fr"
        url = f"https://api.adzuna.com/v1/api/jobs/{country_code}/search/1"

        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": min(limit, 50),
            "what": search_query,
            "content-type": "application/json"
        }

        if locations and len(locations) > 0:
            # Premier lieu si spécifié (ex: Paris, Lyon, France)
            params["where"] = locations[0]

        normalized_jobs = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, params=params)
                if response.status_code != 200:
                    print(f"[Adzuna] Erreur HTTP {response.status_code}: {response.text}")
                    return []

                data = response.json()
                results = data.get("results", [])

                for item in results:
                    ext_id = str(item.get("id"))
                    title = item.get("title", "").replace("<strong>", "").replace("</strong>", "")
                    company = item.get("company", {}).get("display_name", "Entreprise confidentielle")
                    loc_display = item.get("location", {}).get("display_name", "France")
                    description = item.get("description", "").replace("<strong>", "").replace("</strong>", "")
                    source_url = item.get("redirect_url", "")
                    created_str = item.get("created")
                    
                    posted_at = None
                    if created_str:
                        try:
                            # format ex: 2026-11-20T10:15:30Z
                            posted_at = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                        except Exception:
                            pass

                    salary_min = item.get("salary_min")
                    salary_max = item.get("salary_max")
                    salary = None
                    if salary_min or salary_max:
                        salary = f"{salary_min or ''} - {salary_max or ''} €/an".strip()

                    normalized_jobs.append({
                        "external_id": ext_id,
                        "title": title,
                        "company": company,
                        "location": loc_display,
                        "country": "France",
                        "contract_type": "Stage",
                        "duration": "4 à 6 mois",
                        "description": description,
                        "salary": salary,
                        "source_url": source_url,
                        "posted_at": posted_at,
                        "raw_data": item
                    })

        except Exception as e:
            print(f"[Adzuna] Exception lors de la récupération des offres: {e}")

        return normalized_jobs
